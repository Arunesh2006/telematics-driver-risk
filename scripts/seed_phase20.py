from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import random
import sys

ROOT_PATH = Path(__file__).resolve().parents[1]
if str(ROOT_PATH) not in sys.path:
    sys.path.insert(0, str(ROOT_PATH))

from database import SessionLocal, engine
from models.base import Base
from models.driver import Driver
from models.trip import Trip
from models.vehicle import Vehicle
from security import get_password_hash

DRIVER_SEED = [
    {"name": "Ava Thompson", "email": "ava.thompson@example.com"},
    {"name": "Mateo Garcia", "email": "mateo.garcia@example.com"},
    {"name": "Priya Patel", "email": "priya.patel@example.com"},
    {"name": "Noah Kim", "email": "noah.kim@example.com"},
    {"name": "Elena Rossi", "email": "elena.rossi@example.com"},
    {"name": "Jordan Lee", "email": "jordan.lee@example.com"},
    {"name": "Hannah Brooks", "email": "hannah.brooks@example.com"},
    {"name": "Omar Hassan", "email": "omar.hassan@example.com"},
    {"name": "Sofia Alvarez", "email": "sofia.alvarez@example.com"},
    {"name": "Caleb Wright", "email": "caleb.wright@example.com"},
]

VEHICLE_SEED = [
    {"make": "Toyota", "model": "Camry", "year": 2020},
    {"make": "Honda", "model": "Civic", "year": 2021},
    {"make": "Ford", "model": "Escape", "year": 2019},
    {"make": "Hyundai", "model": "Tucson", "year": 2022},
    {"make": "Chevrolet", "model": "Equinox", "year": 2018},
    {"make": "Nissan", "model": "Altima", "year": 2020},
    {"make": "Kia", "model": "Sorento", "year": 2021},
    {"make": "Subaru", "model": "Outback", "year": 2019},
    {"make": "Volkswagen", "model": "Jetta", "year": 2022},
    {"make": "Mazda", "model": "CX-5", "year": 2020},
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

INSIGHT_TEMPLATES = [
    "Harsh braking events added +{value} risk",
    "Rapid acceleration spikes contributed +{value} risk",
    "Sharp cornering raised risk by +{value}",
    "Night driving exposure added +{value} risk",
    "Speeding above limit added +{value} risk",
    "Stop-and-go traffic added +{value} risk",
    "High max speed increased risk by +{value}",
]


def risk_level_from_score(score: float) -> str:
    if score < 35:
        return "Low"
    if score < 70:
        return "Medium"
    return "High"


def build_insights() -> list[str]:
    insights = random.sample(INSIGHT_TEMPLATES, k=3)
    return [template.format(value=random.randint(4, 22)) for template in insights]


def clear_seed_data(session: SessionLocal, emails: list[str]) -> None:
    drivers = session.query(Driver).filter(Driver.email.in_(emails)).all()
    for driver in drivers:
        session.delete(driver)
    session.commit()


def seed_phase20() -> None:
    random.seed(20)
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        seed_emails = [driver["email"] for driver in DRIVER_SEED]
        clear_seed_data(session, seed_emails)

        for index, driver_seed in enumerate(DRIVER_SEED):
            driver = Driver(
                name=driver_seed["name"],
                email=driver_seed["email"],
                hashed_password=get_password_hash("demo-pass-2025"),
                consent_given=True,
            )
            session.add(driver)
            session.flush()

            vehicle_seed = VEHICLE_SEED[index % len(VEHICLE_SEED)]
            vehicle = Vehicle(
                driver_id=driver.driver_id,
                make=vehicle_seed["make"],
                model=vehicle_seed["model"],
                year=vehicle_seed["year"],
                vin_plate=f"SEED-{driver.driver_id:04d}",
            )
            session.add(vehicle)
            session.flush()

            base_lat, base_lon = CITY_COORDS[index % len(CITY_COORDS)]
            driver_start = datetime.utcnow() - timedelta(days=random.randint(2, 20))

            for trip_index in range(10):
                start_time = driver_start + timedelta(hours=trip_index * random.uniform(4, 10))
                duration_minutes = round(random.uniform(12, 140), 2)
                end_time = start_time + timedelta(minutes=duration_minutes)

                start_lat = base_lat + random.uniform(-0.05, 0.05)
                start_lon = base_lon + random.uniform(-0.05, 0.05)
                end_lat = start_lat + random.uniform(0.02, 0.18)
                end_lon = start_lon + random.uniform(0.02, 0.18)

                avg_speed_kph = random.uniform(25, 90)
                max_speed_kph = min(avg_speed_kph + random.uniform(10, 45), 140)
                distance_km = round(avg_speed_kph * duration_minutes / 60, 2)

                harsh_braking = random.randint(0, 6)
                rapid_accel = random.randint(0, 6)
                sharp_turns = random.randint(0, 5)
                night_ratio = round(random.uniform(0.0, 0.6), 2)

                base_score = random.uniform(10, 95)
                risk_score = min(100.0, round(base_score + harsh_braking * 1.5 + rapid_accel * 1.2, 2))

                trip = Trip(
                    driver_id=driver.driver_id,
                    vehicle_id=vehicle.vehicle_id,
                    start_time=start_time,
                    end_time=end_time,
                    start_lat=start_lat,
                    start_lon=start_lon,
                    end_lat=end_lat,
                    end_lon=end_lon,
                    distance=distance_km,
                    duration=duration_minutes,
                    harsh_braking_count=harsh_braking,
                    rapid_accel_count=rapid_accel,
                    sharp_turn_count=sharp_turns,
                    avg_speed_kph=round(avg_speed_kph, 2),
                    max_speed_kph=round(max_speed_kph, 2),
                    night_driving_ratio=night_ratio,
                    risk_score=risk_score,
                    risk_level=risk_level_from_score(risk_score),
                    insights=build_insights(),
                )
                session.add(trip)

        session.commit()
        print("Seeded 10 drivers and 100 trips for Phase 20.")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed_phase20()
