from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models.telemetry import TelemetryData
from models.trip import Trip

router = APIRouter(prefix="/api/telematics", tags=["telematics"])


class TelemetryPoint(BaseModel):
    timestamp: datetime
    latitude: float
    longitude: float
    speed: float
    accel_x: float
    accel_y: float
    accel_z: float


class TelemetryIngestRequest(BaseModel):
    trip_id: int
    timestamp: datetime
    latitude: float
    longitude: float
    speed: float
    accel_x: float = 0.0
    accel_y: float = 0.0
    accel_z: float = 0.0


class TelemetryIngestResponse(BaseModel):
    record_id: int
    trip_id: int
    message: str



class TelemetryBatchRequest(BaseModel):
    trip_id: int
    points: List[TelemetryPoint]


class TelemetryBatchResponse(BaseModel):
    trip_id: int
    inserted: int
    message: str


@router.post("", response_model=TelemetryIngestResponse)
async def ingest_telemetry_point(
    payload: TelemetryIngestRequest, db: Session = Depends(get_db)
) -> TelemetryIngestResponse:
    trip = db.query(Trip).filter(Trip.trip_id == payload.trip_id).one_or_none()
    if trip is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found"
        )

    telemetry = TelemetryData(
        trip_id=payload.trip_id,
        timestamp=payload.timestamp,
        latitude=payload.latitude,
        longitude=payload.longitude,
        speed=payload.speed,
        accel_x=payload.accel_x,
        accel_y=payload.accel_y,
        accel_z=payload.accel_z,
    )
    db.add(telemetry)
    db.commit()
    db.refresh(telemetry)

    return TelemetryIngestResponse(
        record_id=telemetry.record_id,
        trip_id=telemetry.trip_id,
        message="telemetry point ingested",
    )



@router.post("/batch", response_model=TelemetryBatchResponse)
async def ingest_telemetry_batch(
    payload: TelemetryBatchRequest, db: Session = Depends(get_db)
) -> TelemetryBatchResponse:
    if not payload.points:
        return TelemetryBatchResponse(
            trip_id=payload.trip_id,
            inserted=0,
            message="no telemetry points provided",
        )

    rows = [
        {
            "trip_id": payload.trip_id,
            "timestamp": point.timestamp,
            "latitude": point.latitude,
            "longitude": point.longitude,
            "speed": point.speed,
            "accel_x": point.accel_x,
            "accel_y": point.accel_y,
            "accel_z": point.accel_z,
        }
        for point in payload.points
    ]
    db.bulk_insert_mappings(TelemetryData, rows)
    db.commit()

    return TelemetryBatchResponse(
        trip_id=payload.trip_id,
        inserted=len(rows),
        message="telemetry batch ingested",
    )
