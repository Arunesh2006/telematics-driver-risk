from sqlalchemy import JSON, Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from .base import Base


class Trip(Base):
    __tablename__ = "trips"

    trip_id = Column(Integer, primary_key=True, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.driver_id"), nullable=False, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.vehicle_id"), nullable=False, index=True)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime)
    start_lat = Column(Float)
    start_lon = Column(Float)
    end_lat = Column(Float)
    end_lon = Column(Float)
    distance = Column(Float)
    duration = Column(Float)
    harsh_braking_count = Column(Integer)
    rapid_accel_count = Column(Integer)
    sharp_turn_count = Column(Integer)
    avg_speed_kph = Column(Float)
    max_speed_kph = Column(Float)
    night_driving_ratio = Column(Float)
    risk_score = Column(Float)
    risk_level = Column(String(50))
    insights = Column(JSON)

    driver = relationship("Driver", back_populates="trips")
    vehicle = relationship("Vehicle", back_populates="trips")
    telemetry = relationship("TelemetryData", back_populates="trip", cascade="all, delete-orphan")
