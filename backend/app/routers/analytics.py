"""
Analytics Router — Dashboard statistics and aggregations.
"""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, and_, cast, Date
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import Detection, Device
from ..schemas import (
    AnalyticsResponse,
    ClassDistribution,
    SeverityDistribution,
    DailyStats,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("", response_model=AnalyticsResponse)
async def get_analytics(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
):
    """Get dashboard analytics data."""
    now = datetime.now(timezone.utc)
    since = now - timedelta(days=days)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # Total detections
    total_result = await db.execute(select(func.count(Detection.id)))
    total_detections = total_result.scalar() or 0

    # Total devices
    device_result = await db.execute(select(func.count(Device.id)))
    total_devices = device_result.scalar() or 0

    # Active devices (seen in last 24h)
    active_result = await db.execute(
        select(func.count(Device.id)).where(
            Device.last_seen >= now - timedelta(hours=24)
        )
    )
    active_devices = active_result.scalar() or 0

    # Today's detections
    today_result = await db.execute(
        select(func.count(Detection.id)).where(Detection.timestamp >= today_start)
    )
    detections_today = today_result.scalar() or 0

    # Class distribution
    class_result = await db.execute(
        select(Detection.class_name, func.count(Detection.id).label("cnt"))
        .where(Detection.timestamp >= since)
        .group_by(Detection.class_name)
        .order_by(func.count(Detection.id).desc())
    )
    class_rows = class_result.all()
    class_total = sum(r.cnt for r in class_rows) or 1
    class_distribution = [
        ClassDistribution(
            class_name=r.class_name,
            count=r.cnt,
            percentage=round(r.cnt / class_total * 100, 1),
        )
        for r in class_rows
    ]

    # Severity distribution
    severity_result = await db.execute(
        select(Detection.severity, func.count(Detection.id).label("cnt"))
        .where(Detection.timestamp >= since)
        .group_by(Detection.severity)
        .order_by(func.count(Detection.id).desc())
    )
    severity_distribution = [
        SeverityDistribution(severity=r.severity or "unknown", count=r.cnt)
        for r in severity_result.all()
    ]

    # Daily trend (last N days)
    daily_result = await db.execute(
        select(
            cast(Detection.timestamp, Date).label("day"),
            func.count(Detection.id).label("cnt"),
        )
        .where(Detection.timestamp >= since)
        .group_by("day")
        .order_by("day")
    )
    daily_trend = [
        DailyStats(date=str(r.day), count=r.cnt)
        for r in daily_result.all()
    ]

    return AnalyticsResponse(
        total_detections=total_detections,
        total_devices=total_devices,
        active_devices=active_devices,
        detections_today=detections_today,
        class_distribution=class_distribution,
        severity_distribution=severity_distribution,
        daily_trend=daily_trend,
    )
