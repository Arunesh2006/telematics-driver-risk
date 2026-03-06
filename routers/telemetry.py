from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models.telemetry import TelemetryData

router = APIRouter(prefix="/api/telematics", tags=["telematics"])


class TelemetryPoint(BaseModel):
    timestamp: datetime
    latitude: float
    longitude: float
    speed: float
    accel_x: float
    accel_y: float
    accel_z: float


class TelemetryBatchRequest(BaseModel):
    trip_id: int
    points: List[TelemetryPoint]


class TelemetryBatchResponse(BaseModel):
    trip_id: int
    inserted: int
    message: str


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
