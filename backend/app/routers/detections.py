"""
Detections Router — CRUD + batch upload + geo queries.
"""

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from geoalchemy2.functions import ST_MakePoint, ST_DWithin, ST_X, ST_Y

from ..database import get_db
from ..models import Detection, Device
from ..schemas import (
    DetectionCreate,
    DetectionResponse,
    DetectionUpdate,
    DetectionBatchRequest,
    DetectionListResponse,
    GeoResponse,
    GeoPoint,
    HeatmapResponse,
    HeatmapPoint,
)
from ..auth import get_current_user, verify_api_key

router = APIRouter(prefix="/detections", tags=["Detections"])


@router.get("", response_model=DetectionListResponse)
async def list_detections(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    class_name: Optional[str] = None,
    severity: Optional[str] = None,
    device_id: Optional[str] = None,
    verified: Optional[bool] = None,
    fixed: Optional[bool] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """List detections with filters and pagination."""
    query = select(Detection)
    count_query = select(func.count(Detection.id))

    # Filters
    filters = []
    if class_name:
        filters.append(Detection.class_name == class_name)
    if severity:
        filters.append(Detection.severity == severity)
    if device_id:
        filters.append(Detection.device_id == device_id)
    if verified is not None:
        filters.append(Detection.verified == verified)
    if fixed is not None:
        filters.append(Detection.fixed == fixed)
    if date_from:
        filters.append(Detection.timestamp >= date_from)
    if date_to:
        filters.append(Detection.timestamp <= date_to)

    if filters:
        query = query.where(and_(*filters))
        count_query = count_query.where(and_(*filters))

    # Count
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Fetch page
    offset = (page - 1) * page_size
    query = query.order_by(Detection.timestamp.desc()).offset(offset).limit(page_size)
    result = await db.execute(query)
    items = result.scalars().all()

    return DetectionListResponse(
        items=[DetectionResponse.model_validate(d) for d in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{detection_id}", response_model=DetectionResponse)
async def get_detection(detection_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a single detection by ID."""
    result = await db.execute(select(Detection).where(Detection.id == detection_id))
    det = result.scalar_one_or_none()
    if not det:
        raise HTTPException(status_code=404, detail="Detection not found")
    return DetectionResponse.model_validate(det)


@router.patch("/{detection_id}", response_model=DetectionResponse)
async def update_detection(
    detection_id: UUID,
    data: DetectionUpdate,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_user),
):
    """Update detection (verify, mark fixed, etc.)."""
    result = await db.execute(select(Detection).where(Detection.id == detection_id))
    det = result.scalar_one_or_none()
    if not det:
        raise HTTPException(status_code=404, detail="Detection not found")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(det, field, value)

    await db.commit()
    await db.refresh(det)
    return DetectionResponse.model_validate(det)


@router.post("/batch", status_code=201)
async def batch_upload(
    data: DetectionBatchRequest,
    db: AsyncSession = Depends(get_db),
):
    """Batch upload detections from edge device."""
    # Get or create device
    result = await db.execute(
        select(Device).where(Device.device_id == data.device_id)
    )
    device = result.scalar_one_or_none()

    if not device:
        device = Device(device_id=data.device_id, name=f"Auto-registered {data.device_id}")
        db.add(device)
        await db.flush()

    created = []
    for item in data.detections:
        det = Detection(
            device_id=data.device_id,
            timestamp=datetime.fromtimestamp(item.timestamp, tz=timezone.utc),
            class_id=item.class_id,
            class_name=item.class_name,
            confidence=item.confidence,
            bbox=item.bbox,
            area_ratio=item.area_ratio,
            lat=item.lat,
            lon=item.lon,
            speed_kmh=item.speed_kmh,
            heading=item.heading,
            severity=_classify_severity(item.class_name, item.confidence, item.area_ratio),
        )

        # Set PostGIS point
        if item.lat and item.lon:
            det.location = f"SRID=4326;POINT({item.lon} {item.lat})"

        db.add(det)
        created.append(det)

    # Update device stats
    device.last_seen = datetime.now(timezone.utc)
    if data.detections:
        last = data.detections[-1]
        if last.lat:
            device.last_lat = last.lat
        if last.lon:
            device.last_lon = last.lon
    device.total_detections = (device.total_detections or 0) + len(created)

    await db.commit()
    return {"status": "ok", "created": len(created)}


@router.get("/geo/points", response_model=GeoResponse)
async def geo_points(
    lat: float = Query(...),
    lon: float = Query(...),
    radius_m: float = Query(1000, ge=10, le=50000),
    class_name: Optional[str] = None,
    limit: int = Query(500, ge=1, le=5000),
    db: AsyncSession = Depends(get_db),
):
    """Get detections near a geographic point."""
    point = func.ST_SetSRID(ST_MakePoint(lon, lat), 4326)
    point_geog = func.ST_GeogFromWKB(func.ST_AsBinary(point))

    query = select(Detection).where(
        Detection.location.isnot(None),
        func.ST_DWithin(
            func.ST_GeogFromWKB(func.ST_AsBinary(Detection.location)),
            point_geog,
            radius_m,
        ),
    )

    if class_name:
        query = query.where(Detection.class_name == class_name)

    query = query.order_by(Detection.timestamp.desc()).limit(limit)
    result = await db.execute(query)
    items = result.scalars().all()

    points = [
        GeoPoint(
            lat=d.lat, lon=d.lon,
            class_name=d.class_name,
            severity=d.severity or "medium",
            confidence=d.confidence,
            id=d.id,
        )
        for d in items if d.lat and d.lon
    ]

    return GeoResponse(points=points, total=len(points))


def _classify_severity(class_name: str, confidence: float, area_ratio: float) -> str:
    """Auto-classify severity based on class + confidence + area."""
    high_severity = {"pothole", "crack_alligator"}
    if class_name in high_severity and confidence > 0.7:
        return "critical" if area_ratio > 0.05 else "high"
    elif confidence > 0.6:
        return "medium"
    return "low"
