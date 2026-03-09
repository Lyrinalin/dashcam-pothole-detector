"""
SQLAlchemy models for Road Damage Monitor.
"""

import uuid
from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    Float,
    String,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    func,
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB
from sqlalchemy.orm import relationship
from geoalchemy2 import Geometry

from .database import Base


class Detection(Base):
    __tablename__ = "detections"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    device_id = Column(String(64), ForeignKey("devices.device_id"), nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False)

    # Class info
    class_id = Column(Integer, nullable=False)
    class_name = Column(String(50), nullable=False)
    confidence = Column(Float, nullable=False)
    severity = Column(String(20), default="medium")

    # Bounding box
    bbox = Column(JSONB, nullable=False)
    area_ratio = Column(Float, default=0)

    # Location (PostGIS)
    location = Column(Geometry("POINT", srid=4326), nullable=True)
    lat = Column(Float, nullable=True)
    lon = Column(Float, nullable=True)
    speed_kmh = Column(Float, default=0)
    heading = Column(Float, default=0)

    # Media
    snapshot_url = Column(Text, nullable=True)

    # Deduplication
    observation_count = Column(Integer, default=1)
    cluster_id = Column(UUID(as_uuid=True), nullable=True)

    # Status
    verified = Column(Boolean, default=False)
    fixed = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    device = relationship("Device", back_populates="detections")

    __table_args__ = (
        Index("idx_detection_class", "class_name"),
        Index("idx_detection_severity", "severity"),
        Index("idx_detection_device", "device_id"),
        Index("idx_detection_timestamp", "timestamp"),
        Index("idx_detection_location", "location", postgresql_using="gist"),
    )

    def __repr__(self):
        return f"<Detection {self.class_name} conf={self.confidence:.2f}>"


class Device(Base):
    __tablename__ = "devices"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    device_id = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(128), nullable=True)
    api_key = Column(String(256), nullable=True)
    model_version = Column(String(64), nullable=True)
    firmware_version = Column(String(64), nullable=True)
    hardware_info = Column(JSONB, nullable=True)

    # Status
    is_active = Column(Boolean, default=True)
    last_seen = Column(DateTime(timezone=True), nullable=True)
    last_lat = Column(Float, nullable=True)
    last_lon = Column(Float, nullable=True)

    # Stats
    total_detections = Column(Integer, default=0)
    total_distance_km = Column(Float, default=0)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    detections = relationship("Detection", back_populates="device")

    def __repr__(self):
        return f"<Device {self.device_id}>"


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(256), unique=True, nullable=False, index=True)
    username = Column(String(128), unique=True, nullable=False)
    hashed_password = Column(String(256), nullable=False)
    full_name = Column(String(256), nullable=True)
    role = Column(String(20), default="viewer")  # admin, operator, viewer
    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<User {self.username}>"
