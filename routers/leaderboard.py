from typing import List

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import get_db
from models.driver import Driver
from models.trip import Trip

router = APIRouter(prefix="/api", tags=["leaderboard"])


class LeaderboardEntry(BaseModel):
    driver_id: int
    name: str
    email: str
    average_risk_score: float
    trip_count: int


@router.get("/leaderboard", response_model=List[LeaderboardEntry])
async def get_leaderboard(db: Session = Depends(get_db)) -> List[LeaderboardEntry]:
    results = (
        db.query(
            Driver.driver_id,
            Driver.name,
            Driver.email,
            func.avg(Trip.risk_score).label("avg_risk_score"),
            func.count(Trip.trip_id).label("trip_count"),
        )
        .join(Trip, Trip.driver_id == Driver.driver_id)
        .filter(Trip.risk_score.isnot(None))
        .group_by(Driver.driver_id, Driver.name, Driver.email)
        .order_by(func.avg(Trip.risk_score).desc())
        .all()
    )

    return [
        LeaderboardEntry(
            driver_id=row.driver_id,
            name=row.name,
            email=row.email,
            average_risk_score=float(row.avg_risk_score),
            trip_count=row.trip_count,
        )
        for row in results
    ]
