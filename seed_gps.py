from __future__ import annotations

from datetime import datetime, timedelta
import random

from database import SessionLocal, engine
from models.base import Base
from models.telemetry import TelemetryData
from models.trip import Trip

CITY_COORDS = [
    (28.6139, 77.2090),  # New Delhi
    (19.0760, 72.8777),  # Mumbai
    (12.9716, 77.5946),  # Bengaluru
    (17.3850, 78.4867),  # Hyderabad
    (13.0827, 80.2707),  # Chennai
    (22.5726, 88.3639),  # Kolkata
    (18.5204, 73.8567),  # Pune
    (26.9124, 75.7873),  # Jaipur
    (23.0225, 72.5714),  # Ahmedabad
    (21.1702, 72.8311),  # Surat
]


def clamp(value: float, min_value: float, max_value: float) -> float:
    return max(min_value, min(max_value, value))


def generate_route(
    base_lat: float, base_lon: float, points: int, max_offset: float = 0.05
) -> list[tuple[float, float]]:
    start_lat = base_lat + random.uniform(-0.02, 0.02)
    start_lon = base_lon + random.uniform(-0.02, 0.02)
    route = [(start_lat, start_lon)]
    current_lat, current_lon = start_lat, start_lon

    for _ in range(points - 1):
        current_lat += random.uniform(-0.0035, 0.0035)
        current_lon += random.uniform(-0.0035, 0.0035)
        current_lat = clamp(current_lat, base_lat - max_offset, base_lat + max_offset)
        current_lon = clamp(current_lon, base_lon - max_offset, base_lon + max_offset)
        route.append((current_lat, current_lon))

    return route


def build_timestamps(start_time: datetime, end_time: datetime, count: int) -> list[datetime]:
    if count <= 1:
        return [start_time]
    if end_time <= start_time:
        end_time = start_time + timedelta(minutes=30)
    total_seconds = (end_time - start_time).total_seconds()
    step_seconds = total_seconds / (count - 1)
    return [start_time + timedelta(seconds=step_seconds * index) for index in range(count)]


def seed_gps() -> None:
    random.seed(30)
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        trips = session.query(Trip).order_by(Trip.trip_id).all()
        if not trips:
            print("No trips found. Run seed_db.py first.")
            return

        trip_ids = [trip.trip_id for trip in trips]
        session.query(TelemetryData).filter(TelemetryData.trip_id.in_(trip_ids)).delete(
            synchronize_session=False
        )

        for index, trip in enumerate(trips):
            base_lat, base_lon = CITY_COORDS[index % len(CITY_COORDS)]
            point_count = random.randint(35, 60)
            route = generate_route(base_lat, base_lon, point_count)

            start_time = trip.start_time or datetime.utcnow() - timedelta(hours=1)
            end_time = trip.end_time or start_time + timedelta(
                minutes=random.uniform(25, 95)
            )
            if end_time <= start_time:
                end_time = start_time + timedelta(minutes=random.uniform(25, 95))

            timestamps = build_timestamps(start_time, end_time, len(route))
            for (lat, lon), timestamp in zip(route, timestamps):
                session.add(
                    TelemetryData(
                        trip_id=trip.trip_id,
                        timestamp=timestamp,
                        latitude=lat,
                        longitude=lon,
                        speed=random.uniform(18, 90),
                        accel_x=random.uniform(-2.5, 2.5),
                        accel_y=random.uniform(-1.8, 1.8),
                        accel_z=random.uniform(-0.5, 0.5),
                    )
                )

            trip.start_lat, trip.start_lon = route[0]
            trip.end_lat, trip.end_lon = route[-1]
            if trip.end_time is None:
                trip.end_time = end_time

        session.commit()
        print(f"Seeded GPS telemetry for {len(trips)} trips.")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def main() -> None:
    seed_gps()


if __name__ == "__main__":
    main()
