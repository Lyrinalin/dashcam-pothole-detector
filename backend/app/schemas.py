"""
Pydantic schemas for API request/response validation.
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field, EmailStr


# ─── Detection Schemas ───────────────────────────────────────────

class DetectionBase(BaseModel):
    class_id: int
    class_name: str
    confidence: float = Field(..., ge=0, le=1)
    severity: Optional[str] = "medium"
    bbox: list
    area_ratio: Optional[float] = 0
    lat: Optional[float] = None
    lon: Optional[float] = None
    speed_kmh: Optional[float] = 0
    heading: Optional[float] = 0
    snapshot_url: Optional[str] = None


class DetectionCreate(DetectionBase):
    timestamp: float  # Unix timestamp from edge device


class DetectionBatchItem(BaseModel):
    timestamp: float
    lat: Optional[float] = None
    lon: Optional[float] = None
    speed_kmh: Optional[float] = 0
    heading: Optional[float] = 0
    class_id: int
    class_name: str
    confidence: float = Field(..., ge=0, le=1)
    bbox: list
    area_ratio: Optional[float] = 0


class DetectionBatchRequest(BaseModel):
    device_id: str
    detections: List[DetectionBatchItem]


class DetectionResponse(DetectionBase):
    id: UUID
    device_id: str
    timestamp: datetime
    observation_count: int = 1
    verified: bool = False
    fixed: bool = False
    created_at: datetime

    class Config:
        from_attributes = True


class DetectionUpdate(BaseModel):
    severity: Optional[str] = None
    verified: Optional[bool] = None
    fixed: Optional[bool] = None
    notes: Optional[str] = None


class DetectionListResponse(BaseModel):
    items: List[DetectionResponse]
    total: int
    page: int
    page_size: int


# ─── Device Schemas ──────────────────────────────────────────────

class DeviceCreate(BaseModel):
    device_id: str = Field(..., min_length=1, max_length=64)
    name: Optional[str] = None
    model_version: Optional[str] = None
    firmware_version: Optional[str] = None


class DeviceResponse(BaseModel):
    id: UUID
    device_id: str
    name: Optional[str]
    is_active: bool
    last_seen: Optional[datetime]
    last_lat: Optional[float]
    last_lon: Optional[float]
    total_detections: int
    total_distance_km: float
    model_version: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class DeviceListResponse(BaseModel):
    items: List[DeviceResponse]
    total: int


# ─── User / Auth Schemas ────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=128)
    password: str = Field(..., min_length=6)
    full_name: Optional[str] = None


class UserResponse(BaseModel):
    id: UUID
    email: str
    username: str
    full_name: Optional[str]
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


# ─── Analytics Schemas ───────────────────────────────────────────

class ClassDistribution(BaseModel):
    class_name: str
    count: int
    percentage: float


class SeverityDistribution(BaseModel):
    severity: str
    count: int


class DailyStats(BaseModel):
    date: str
    count: int


class AnalyticsResponse(BaseModel):
    total_detections: int
    total_devices: int
    active_devices: int
    detections_today: int
    class_distribution: List[ClassDistribution]
    severity_distribution: List[SeverityDistribution]
    daily_trend: List[DailyStats]


# ─── Geo / Heatmap ──────────────────────────────────────────────

class GeoPoint(BaseModel):
    lat: float
    lon: float
    class_name: str
    severity: str
    confidence: float
    id: UUID


class HeatmapPoint(BaseModel):
    lat: float
    lon: float
    intensity: float


class GeoResponse(BaseModel):
    points: List[GeoPoint]
    total: int


class HeatmapResponse(BaseModel):
    points: List[HeatmapPoint]


# ─── Health ──────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    version: str
    uptime: float
