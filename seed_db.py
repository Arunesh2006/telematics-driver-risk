from __future__ import annotations

from datetime import datetime, timedelta
import random

from database import SessionLocal, engine
from models.base import Base
from models.driver import Driver
from models.trip import Trip
from models.vehicle import Vehicle
from security import get_password_hash

DRIVER_EMAILS = [f"driver{index}@test.com" for index in range(2, 12)]
VEHICLE_SEED = [
    {"make": "Toyota", "model": "Corolla", "year": 2020},
    {"make": "Honda", "model": "Civic", "year": 2021},
    {"make": "Ford", "model": "Escape", "year": 2019},
    {"make": "Hyundai", "model": "Elantra", "year": 2022},
    {"make": "Chevrolet", "model": "Malibu", "year": 2018},
    {"make": "Nissan", "model": "Altima", "year": 2020},
    {"make": "Kia", "model": "Soul", "year": 2021},
    {"make": "Subaru", "model": "Impreza", "year": 2019},
    {"make": "Volkswagen", "model": "Jetta", "year": 2022},
    {"make": "Mazda", "model": "CX-30", "year": 2020},
]
CITY_COORDS = [
    (37.7749, -122.4194),
    (34.0522, -118.2437),
    (40.7128, -74.0060),
    (41.8781, -87.6298),
    (29.7604, -95.3698),
    (39.7392, -104.9903),
    (25.7617, -80.1918),
    (33.4484, -112.0740),
    (47.6062, -122.3321),
    (38.9072, -77.0369),
]


def risk_level_from_score(score: int) -> str:
    if score < 35:
        return "Low"
    if score < 70:
        return "Medium"
    return "High"


def random_start_time(now: datetime) -> datetime:
    latest_start = now - timedelta(hours=3)
    earliest_start = now - timedelta(days=14)
    window_seconds = (latest_start - earliest_start).total_seconds()
    return earliest_start + timedelta(seconds=random.uniform(0, window_seconds))


def clear_seed_data(session: SessionLocal) -> None:
    drivers = session.query(Driver).filter(Driver.email.in_(DRIVER_EMAILS)).all()
    for driver in drivers:
        session.delete(driver)
    session.commit()


def seed_db() -> None:
    random.seed(27)
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        clear_seed_data(session)
        now = datetime.utcnow()

        for idx, email in enumerate(DRIVER_EMAILS, start=2):
            driver = Driver(
                name=f"Driver {idx}",
                email=email,
                hashed_password=get_password_hash("password123"),
                consent_given=True,
            )
            session.add(driver)
            session.flush()

            vehicle_seed = VEHICLE_SEED[(idx - 2) % len(VEHICLE_SEED)]
            vehicle = Vehicle(
                driver_id=driver.driver_id,
                make=vehicle_seed["make"],
                model=vehicle_seed["model"],
                year=vehicle_seed["year"],
                vin_plate=f"TEST-{driver.driver_id:04d}",
            )
            session.add(vehicle)
            session.flush()

            base_lat, base_lon = CITY_COORDS[(idx - 2) % len(CITY_COORDS)]

            for _trip_index in range(10):
                start_time = random_start_time(now)
                duration_minutes = round(random.uniform(8, 120), 2)
                end_time = start_time + timedelta(minutes=duration_minutes)

                start_lat = base_lat + random.uniform(-0.04, 0.04)
                start_lon = base_lon + random.uniform(-0.04, 0.04)
                end_lat = start_lat + random.uniform(0.01, 0.12)
                end_lon = start_lon + random.uniform(0.01, 0.12)

                avg_speed_kph = random.uniform(25, 95)
                max_speed_kph = min(avg_speed_kph + random.uniform(5, 45), 140)
                distance_km = round(avg_speed_kph * duration_minutes / 60, 2)

                risk_score = random.randint(60, 100)

                trip_kwargs = {
                    "driver_id": driver.driver_id,
                    "vehicle_id": vehicle.vehicle_id,
                    "start_time": start_time,
                    "end_time": end_time,
                    "start_lat": start_lat,
                    "start_lon": start_lon,
                    "end_lat": end_lat,
                    "end_lon": end_lon,
                    "distance": distance_km,
                    "duration": duration_minutes,
                    "avg_speed_kph": round(avg_speed_kph, 2),
                    "max_speed_kph": round(max_speed_kph, 2),
                    "risk_score": risk_score,
                    "risk_level": risk_level_from_score(risk_score),
                }
                if hasattr(Trip, "status"):
                    trip_kwargs["status"] = "completed"

                session.add(Trip(**trip_kwargs))

        session.commit()
        print("Seeded 10 drivers, 10 vehicles, and 100 trips.")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed_db()
