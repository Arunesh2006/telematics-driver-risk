from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import sys

import pandas as pd

ROOT_PATH = Path(__file__).resolve().parents[1]
if str(ROOT_PATH) not in sys.path:
    sys.path.insert(0, str(ROOT_PATH))

from database import SessionLocal, engine
from models.base import Base
from models.driver import Driver
from models.trip import Trip
from models.vehicle import Vehicle

CSV_PATH = ROOT_PATH / "data" / "synthetic_trips.csv"
DUMMY_DRIVER_EMAIL = "synthetic.driver@example.com"
DUMMY_DRIVER_NAME = "Synthetic Driver"
DUMMY_VEHICLE_VIN = "SYNTH-VEHICLE-0001"


def get_or_create_dummy_driver(session: SessionLocal) -> Driver:
    driver = session.query(Driver).filter_by(email=DUMMY_DRIVER_EMAIL).one_or_none()
    if driver is None:
        driver = Driver(name=DUMMY_DRIVER_NAME, email=DUMMY_DRIVER_EMAIL)
        session.add(driver)
        session.commit()
        session.refresh(driver)
    return driver


def get_or_create_dummy_vehicle(session: SessionLocal, driver_id: int) -> Vehicle:
    vehicle = (
        session.query(Vehicle)
        .filter_by(driver_id=driver_id, vin_plate=DUMMY_VEHICLE_VIN)
        .one_or_none()
    )
    if vehicle is None:
        vehicle = Vehicle(
            driver_id=driver_id,
            make="Synthetic",
            model="Simulator",
            year=2024,
            vin_plate=DUMMY_VEHICLE_VIN,
        )
        session.add(vehicle)
        session.commit()
        session.refresh(vehicle)
    return vehicle


def risk_level_from_score(score: float | None) -> str | None:
    if score is None:
        return None
    if score < 33:
        return "Low"
    if score < 66:
        return "Medium"
    return "High"


def seed_database() -> None:
    Base.metadata.create_all(bind=engine)
    dataframe = pd.read_csv(CSV_PATH)

    session = SessionLocal()
    try:
        driver = get_or_create_dummy_driver(session)
        vehicle = get_or_create_dummy_vehicle(session, driver.driver_id)

        start_time_base = datetime.utcnow() - timedelta(days=1)
        trips: list[Trip] = []

        for index, row in dataframe.iterrows():
            start_time = start_time_base + timedelta(minutes=index * 5)
            duration_minutes = float(row["duration_minutes"])
            end_time = start_time + timedelta(minutes=duration_minutes)
            start_lat = 37.7749 + (index % 10) * 0.001
            start_lon = -122.4194 - (index % 10) * 0.001
            end_lat = start_lat + 0.01
            end_lon = start_lon + 0.01
            risk_score = float(row["risk_score"])

            trips.append(
                Trip(
                    driver_id=driver.driver_id,
                    vehicle_id=vehicle.vehicle_id,
                    start_time=start_time,
                    end_time=end_time,
                    start_lat=start_lat,
                    start_lon=start_lon,
                    end_lat=end_lat,
                    end_lon=end_lon,
                    distance=float(row["distance_km"]),
                    duration=duration_minutes,
                    risk_score=risk_score,
                    risk_level=risk_level_from_score(risk_score),
                )
            )

        session.bulk_save_objects(trips)
        session.commit()
        print(f"Seeded {len(trips)} trips for driver {driver.driver_id}.")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed_database()
