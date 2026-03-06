from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models.driver import Driver
from models.telemetry import TelemetryData
from models.trip import Trip
from models.vehicle import Vehicle
from security import get_current_driver

router = APIRouter(prefix="/api/drivers", tags=["drivers"])


class DriverUpdateRequest(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    consent_given: Optional[bool] = None


class DriverUpdateResponse(BaseModel):
    driver_id: int
    name: str
    email: str
    consent_given: bool
    message: str


class DriverDeleteResponse(BaseModel):
    driver_id: int
    message: str


@router.put("/{driver_id}", response_model=DriverUpdateResponse)
async def update_driver_profile(
    driver_id: int,
    payload: DriverUpdateRequest,
    db: Session = Depends(get_db),
    current_driver: Driver = Depends(get_current_driver),
) -> DriverUpdateResponse:
    if current_driver.driver_id != driver_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this driver",
        )

    if payload.email and payload.email != current_driver.email:
        existing_driver = (
            db.query(Driver)
            .filter(Driver.email == payload.email, Driver.driver_id != driver_id)
            .one_or_none()
        )
        if existing_driver:
            raise HTTPException(status_code=400, detail="Email already registered")
        current_driver.email = payload.email

    if payload.name is not None:
        current_driver.name = payload.name
    if payload.consent_given is not None:
        current_driver.consent_given = payload.consent_given

    db.commit()
    db.refresh(current_driver)

    return DriverUpdateResponse(
        driver_id=current_driver.driver_id,
        name=current_driver.name,
        email=current_driver.email,
        consent_given=current_driver.consent_given,
        message="driver updated",
    )


@router.delete("/{driver_id}", response_model=DriverDeleteResponse)
async def delete_driver_account(
    driver_id: int,
    db: Session = Depends(get_db),
    current_driver: Driver = Depends(get_current_driver),
) -> DriverDeleteResponse:
    if current_driver.driver_id != driver_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this driver",
        )

    trip_ids = [
        trip_id
        for (trip_id,) in (
            db.query(Trip.trip_id)
            .filter(Trip.driver_id == driver_id)
            .all()
        )
    ]
    if trip_ids:
        db.query(TelemetryData).filter(TelemetryData.trip_id.in_(trip_ids)).delete(
            synchronize_session=False
        )

    db.query(Trip).filter(Trip.driver_id == driver_id).delete(synchronize_session=False)
    db.query(Vehicle).filter(Vehicle.driver_id == driver_id).delete(
        synchronize_session=False
    )
    db.delete(current_driver)
    db.commit()

    return DriverDeleteResponse(driver_id=driver_id, message="driver deleted")
