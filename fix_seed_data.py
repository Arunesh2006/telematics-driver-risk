from database import SessionLocal
from models.trip import Trip


LOW_RISK_MESSAGE = "Great driving! Maintain your safe habits."
MEDIUM_RISK_MESSAGE = "Good driving, but a few moderate braking events detected."
HIGH_RISK_MESSAGE = "Action required: Frequent harsh braking and rapid acceleration."


def classify_risk(score: float) -> tuple[str, list[str]]:
    if score >= 90:
        return "LOW RISK", [LOW_RISK_MESSAGE]
    if score >= 70:
        return "MEDIUM RISK", [MEDIUM_RISK_MESSAGE]
    return "HIGH RISK", [HIGH_RISK_MESSAGE]


def main() -> None:
    session = SessionLocal()
    updated = 0
    try:
        trips = session.query(Trip).all()
        for trip in trips:
            if trip.risk_score is None:
                continue
            risk_level, insights = classify_risk(trip.risk_score)
            trip.risk_level = risk_level
            trip.insights = insights
            updated += 1
        session.commit()
        print(f"Updated {updated} trips.")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
