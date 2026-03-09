"""
Devices Router — Device management.
"""

from typing import Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import Device
from ..schemas import DeviceCreate, DeviceResponse, DeviceListResponse
from ..auth import get_current_user

router = APIRouter(prefix="/devices", tags=["Devices"])


@router.get("", response_model=DeviceListResponse)
async def list_devices(
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
):
    """List all registered devices."""
    query = select(Device)
    count_query = select(func.count(Device.id))

    if is_active is not None:
        query = query.where(Device.is_active == is_active)
        count_query = count_query.where(Device.is_active == is_active)

    total_result = await db.execute(count_query)
    total = total_result.scalar()

    result = await db.execute(query.order_by(Device.last_seen.desc().nullslast()))
    items = result.scalars().all()

    return DeviceListResponse(
        items=[DeviceResponse.model_validate(d) for d in items],
        total=total,
    )


@router.post("", response_model=DeviceResponse, status_code=201)
async def create_device(
    data: DeviceCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_user),
):
    """Register a new edge device."""
    # Check duplicate
    existing = await db.execute(
        select(Device).where(Device.device_id == data.device_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Device already exists")

    device = Device(
        device_id=data.device_id,
        name=data.name,
        model_version=data.model_version,
        firmware_version=data.firmware_version,
        api_key=str(uuid4()),  # Auto-generate API key
    )
    db.add(device)
    await db.commit()
    await db.refresh(device)
    return DeviceResponse.model_validate(device)


@router.get("/{device_id}", response_model=DeviceResponse)
async def get_device(device_id: str, db: AsyncSession = Depends(get_db)):
    """Get device details."""
    result = await db.execute(select(Device).where(Device.device_id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return DeviceResponse.model_validate(device)


@router.delete("/{device_id}", status_code=204)
async def deactivate_device(
    device_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_user),
):
    """Deactivate a device (soft delete)."""
    result = await db.execute(select(Device).where(Device.device_id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    device.is_active = False
    await db.commit()
