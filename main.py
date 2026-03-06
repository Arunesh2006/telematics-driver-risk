from fastapi import FastAPI

from database import engine
from models.base import Base
from routers import auth, drivers, leaderboard, telemetry, trips, vehicles

app = FastAPI(title="Telematics Driver-Risk API")

app.include_router(auth.router)
app.include_router(drivers.router)
app.include_router(leaderboard.router)
app.include_router(trips.router)
app.include_router(telemetry.router)
app.include_router(vehicles.router)


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)



@app.get("/health")
async def health_check() -> dict:
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
