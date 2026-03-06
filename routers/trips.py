from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import get_db
from models.driver import Driver
from services.ml_service import analyze_trip_and_explain
from models.trip import Trip
from security import get_current_driver

router = APIRouter(prefix="/api/trips", tags=["trips"])


class TripStartRequest(BaseModel):
    driver_id: int
    vehicle_id: int
    start_time: datetime
    start_lat: float
    start_lon: float


class TripStartResponse(BaseModel):
    trip_id: int
    message: str


class TripEndRequest(BaseModel):
    trip_id: int
    end_time: datetime
    end_lat: float
    end_lon: float


class TripEndResponse(BaseModel):
    trip_id: int
    distance_km: float
    duration_minutes: float
    risk_score: float
    risk_level: str
    insights: List[str] = Field(default_factory=list)
    explanations: List[str] = Field(default_factory=list)
    message: str



class TripSummary(BaseModel):
    trip_id: int
    driver_id: int
    vehicle_id: int
    start_time: datetime
    end_time: Optional[datetime] = None
    start_lat: Optional[float] = None
    start_lon: Optional[float] = None
    end_lat: Optional[float] = None
    end_lon: Optional[float] = None
    distance_km: Optional[float] = None
    duration_minutes: Optional[float] = None
    risk_score: Optional[float] = None
    risk_level: Optional[str] = None


@router.post("/start", response_model=TripStartResponse)
async def start_trip(
    payload: TripStartRequest,
    db: Session = Depends(get_db),
    _current_driver: Driver = Depends(get_current_driver),
) -> TripStartResponse:
    trip = Trip(
        driver_id=payload.driver_id,
        vehicle_id=payload.vehicle_id,
        start_time=payload.start_time,
        start_lat=payload.start_lat,
        start_lon=payload.start_lon,
    )
    db.add(trip)
    db.commit()
    db.refresh(trip)
    return TripStartResponse(trip_id=trip.trip_id, message="trip started")


@router.post("/end", response_model=TripEndResponse)
async def end_trip(
    payload: TripEndRequest,
    db: Session = Depends(get_db),
    _current_driver: Driver = Depends(get_current_driver),
) -> TripEndResponse:
    trip = db.query(Trip).filter(Trip.trip_id == payload.trip_id).one_or_none()
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")

    trip.end_time = payload.end_time
    trip.end_lat = payload.end_lat
    trip.end_lon = payload.end_lon

    features, risk_score, risk_level, insights = analyze_trip_and_explain(payload.trip_id, db)

    trip.distance = features["distance_km"]
    trip.duration = features["duration_minutes"]
    trip.harsh_braking_count = features["harsh_braking_count"]
    trip.rapid_accel_count = features["rapid_accel_count"]
    trip.sharp_turn_count = features["sharp_turn_count"]
    trip.avg_speed_kph = features["avg_speed_kph"]
    trip.max_speed_kph = features["max_speed_kph"]
    trip.night_driving_ratio = features["night_driving_ratio"]
    trip.risk_score = risk_score
    trip.risk_level = risk_level
    trip.insights = insights

    db.commit()
    db.refresh(trip)

    return TripEndResponse(
        trip_id=trip.trip_id,
        distance_km=features["distance_km"],
        duration_minutes=features["duration_minutes"],
        risk_score=risk_score,
        risk_level=risk_level,
        insights=insights,
        explanations=insights,
        message="trip ended (scored)",
    )


@router.get("/{driver_id}", response_model=List[TripSummary])
async def list_trips(
    driver_id: int, db: Session = Depends(get_db)
) -> List[TripSummary]:
    trips = (
        db.query(Trip)
        .filter(Trip.driver_id == driver_id)
        .order_by(Trip.start_time.desc())
        .all()
    )
    return [
        TripSummary(
            trip_id=trip.trip_id,
            driver_id=trip.driver_id,
            vehicle_id=trip.vehicle_id,
            start_time=trip.start_time,
            end_time=trip.end_time,
            start_lat=trip.start_lat,
            start_lon=trip.start_lon,
            end_lat=trip.end_lat,
            end_lon=trip.end_lon,
            distance_km=trip.distance,
            duration_minutes=trip.duration,
            risk_score=trip.risk_score,
            risk_level=trip.risk_level,
        )
        for trip in trips
    ]

