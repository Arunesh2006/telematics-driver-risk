from __future__ import annotations

from math import asin, cos, radians, sin, sqrt
from typing import Iterable, Mapping, Tuple

EARTH_RADIUS_KM = 6371.0
HARSH_BRAKE_THRESHOLD = -3.0
RAPID_ACCEL_THRESHOLD = 3.0


def _get_value(point: object, key: str) -> float:
    if isinstance(point, Mapping):
        value = point.get(key)
    else:
        value = getattr(point, key, None)
    return 0.0 if value is None else float(value)


def _get_timestamp(point: object):
    if isinstance(point, Mapping):
        return point.get("timestamp")
    return getattr(point, "timestamp", None)


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1_rad = radians(lat1)
    lon1_rad = radians(lon1)
    lat2_rad = radians(lat2)
    lon2_rad = radians(lon2)
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad

    a = sin(dlat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * asin(sqrt(a))


def calculate_trip_features(telemetry_data: Iterable[object]) -> dict:
    points = list(telemetry_data)
    if not points:
        return {
            "distance_km": 0.0,
            "duration_minutes": 0.0,
            "avg_speed_kph": 0.0,
            "max_speed_kph": 0.0,
            "harsh_braking_count": 0,
            "rapid_accel_count": 0,
        }

    points.sort(key=_get_timestamp)

    distance_km = 0.0
    for previous, current in zip(points, points[1:]):
        distance_km += _haversine_km(
            _get_value(previous, "latitude"),
            _get_value(previous, "longitude"),
            _get_value(current, "latitude"),
            _get_value(current, "longitude"),
        )

    duration_minutes = 0.0
    if len(points) > 1:
        start_time = _get_timestamp(points[0])
        end_time = _get_timestamp(points[-1])
        if start_time and end_time:
            duration_seconds = (end_time - start_time).total_seconds()
            duration_minutes = max(duration_seconds / 60, 0.0)

    speeds = [_get_value(point, "speed") for point in points]
    avg_speed_kph = sum(speeds) / len(speeds) if speeds else 0.0
    max_speed_kph = max(speeds) if speeds else 0.0

    harsh_braking_count = sum(
        1 for point in points if _get_value(point, "accel_x") < HARSH_BRAKE_THRESHOLD
    )
    rapid_accel_count = sum(
        1 for point in points if _get_value(point, "accel_x") > RAPID_ACCEL_THRESHOLD
    )

    return {
        "distance_km": distance_km,
        "duration_minutes": duration_minutes,
        "avg_speed_kph": avg_speed_kph,
        "max_speed_kph": max_speed_kph,
        "harsh_braking_count": harsh_braking_count,
        "rapid_accel_count": rapid_accel_count,
    }


def generate_risk_score(features: Mapping[str, float]) -> Tuple[float, str]:
    base_score = 100.0
    harsh_braking_count = float(features.get("harsh_braking_count", 0))
    rapid_accel_count = float(features.get("rapid_accel_count", 0))
    max_speed_kph = float(features.get("max_speed_kph", 0.0))

    score = base_score
    score -= harsh_braking_count * 5.0
    score -= rapid_accel_count * 3.0

    overspeed = max(0.0, max_speed_kph - 120.0)
    score -= overspeed * 0.5

    score = max(0.0, min(100.0, score))
    if score >= 80:
        risk_level = "Low"
    elif score >= 50:
        risk_level = "Medium"
    else:
        risk_level = "High"

    return round(score, 2), risk_level
