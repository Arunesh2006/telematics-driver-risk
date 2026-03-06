from __future__ import annotations

from math import asin, cos, radians, sin, sqrt
from typing import Dict

from sqlalchemy.orm import Session

from models.telemetry import TelemetryData

EARTH_RADIUS_KM = 6371.0
HARSH_BRAKE_THRESHOLD = -3.0
RAPID_ACCEL_THRESHOLD = 3.0
SHARP_TURN_THRESHOLD = 3.0


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1_rad = radians(lat1)
    lon1_rad = radians(lon1)
    lat2_rad = radians(lat2)
    lon2_rad = radians(lon2)
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad

    a = sin(dlat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * asin(sqrt(a))


def _is_night_hour(hour: int) -> bool:
    return hour >= 22 or hour < 5


def calculate_features_from_telemetry(db: Session, trip_id: int) -> Dict[str, float]:
    points = (
        db.query(TelemetryData)
        .filter(TelemetryData.trip_id == trip_id)
        .order_by(TelemetryData.timestamp.asc())
        .all()
    )

    if not points:
        return {
            "distance_km": 0.0,
            "duration_minutes": 0.0,
            "harsh_braking_count": 0,
            "rapid_accel_count": 0,
            "sharp_turn_count": 0,
            "avg_speed_kph": 0.0,
            "max_speed_kph": 0.0,
            "night_driving_ratio": 0.0,
        }

    distance_km = 0.0
    for previous, current in zip(points, points[1:]):
        distance_km += _haversine_km(
            previous.latitude,
            previous.longitude,
            current.latitude,
            current.longitude,
        )

    duration_minutes = 0.0
    if len(points) > 1:
        duration_seconds = (points[-1].timestamp - points[0].timestamp).total_seconds()
        duration_minutes = max(duration_seconds / 60, 0.0)

    harsh_braking_count = sum(
        1 for point in points if point.accel_x <= HARSH_BRAKE_THRESHOLD
    )
    rapid_accel_count = sum(1 for point in points if point.accel_x >= RAPID_ACCEL_THRESHOLD)
    sharp_turn_count = sum(
        1 for point in points if abs(point.accel_y) >= SHARP_TURN_THRESHOLD
    )

    speeds = [point.speed for point in points]
    avg_speed_kph = sum(speeds) / len(speeds) if speeds else 0.0
    max_speed_kph = max(speeds) if speeds else 0.0

    night_points = sum(1 for point in points if _is_night_hour(point.timestamp.hour))
    night_driving_ratio = night_points / len(points) if points else 0.0

    return {
        "distance_km": distance_km,
        "duration_minutes": duration_minutes,
        "harsh_braking_count": harsh_braking_count,
        "rapid_accel_count": rapid_accel_count,
        "sharp_turn_count": sharp_turn_count,
        "avg_speed_kph": avg_speed_kph,
        "max_speed_kph": max_speed_kph,
        "night_driving_ratio": night_driving_ratio,
    }
