from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models.driver import Driver
from models.vehicle import Vehicle
from security import get_current_driver

router = APIRouter(prefix="/api/vehicles", tags=["vehicles"])


class VehicleCreate(BaseModel):
    make: str
    model: str
    year: int
    vin: Optional[str] = None
    plate: Optional[str] = None


class VehicleResponse(BaseModel):
    vehicle_id: int
    driver_id: int
    make: str
    model: str
    year: int
    vin_plate: Optional[str] = None


@router.post("", response_model=VehicleResponse)
async def create_vehicle(
    payload: VehicleCreate,
    db: Session = Depends(get_db),
    current_driver: Driver = Depends(get_current_driver),
) -> VehicleResponse:
    vin_plate = payload.vin or payload.plate
    vehicle = Vehicle(
        driver_id=current_driver.driver_id,
        make=payload.make,
        model=payload.model,
        year=payload.year,
        vin_plate=vin_plate,
    )
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return VehicleResponse(
        vehicle_id=vehicle.vehicle_id,
        driver_id=vehicle.driver_id,
        make=vehicle.make,
        model=vehicle.model,
        year=vehicle.year,
        vin_plate=vehicle.vin_plate,
    )


@router.get("", response_model=List[VehicleResponse])
async def list_vehicles(
    db: Session = Depends(get_db),
    current_driver: Driver = Depends(get_current_driver),
) -> List[VehicleResponse]:
    vehicles = (
        db.query(Vehicle)
        .filter(Vehicle.driver_id == current_driver.driver_id)
        .order_by(Vehicle.vehicle_id.asc())
        .all()
    )
    return [
        VehicleResponse(
            vehicle_id=vehicle.vehicle_id,
            driver_id=vehicle.driver_id,
            make=vehicle.make,
            model=vehicle.model,
            year=vehicle.year,
            vin_plate=vehicle.vin_plate,
        )
        for vehicle in vehicles
    ]
