# AGENTS Memory

- Project initialized with FastAPI entrypoint at `main.py`.
- SQLAlchemy models live in `models/` for drivers, vehicles, trips.
- API routers in `routers/` include dummy `/api/auth/register` and `/api/trips/start`.
- Dependencies listed in `requirements.txt` (FastAPI, Uvicorn, SQLAlchemy, psycopg2).
- Added `database.py` with SQLAlchemy engine/session placeholders.
- Updated `ml/scoring.py` to train an XGBoost regressor on synthetic data.
- Added `/api/trips/end` endpoint returning scored risk outputs.
- Added `scripts/generate_data.py` to create `data/synthetic_trips.csv`.

- Added docker-compose.yml to run PostgreSQL 15 with telematics credentials.
- Updated database.py with real connection string and get_db session helper.
- main.py now creates tables on startup via Base.metadata.create_all.
- /api/auth/register now persists Driver records using SQLAlchemy.

- Added scripts/seed_database.py to load synthetic trips into PostgreSQL.

- Added scripts/visualize_data.py to load trips from PostgreSQL and generate PNG analytics in output/.

- Updated /api/trips/end to persist scored trips and added /api/trips/{driver_id} listing.


- Added mobile_app/ Expo scaffold with App.js and sensor/OBD/API services.
- Added TelemetryData model and /api/telematics/batch bulk ingest endpoint.
- Added mobile ApiService telemetry batch upload helper.


- Refactored trip start/end to persist trips, compute telemetry features, and score risk.
- Added ml/feature_calc.py to derive distance, speed, events, and night ratio from telemetry.
- Extended Trip model with feature metric columns (braking, accel, turn, speed, night).

- Implemented JWT auth with security.py helpers, hashed driver passwords, login endpoint, and protected trip start/end.

- Added Driver consent flag, leaderboard endpoint, and driver update/delete APIs with cascade cleanup.

- Added vehicles router with authenticated create/list endpoints and schemas.

- Enhanced mobile OBDService with PID polling/parsing and mockable transport.
- Added TelemetryQueue offline buffer and wired ApiService batch retries.
- Added Dockerfile for FastAPI container and docker-compose web service.
- Added pytest API tests and updated requirements with pytest/requests.


- Added SHAP explainability to ml/scoring.py and trip end responses.

- Built React Native UI with navigation, login, trip, and history screens.
- Mobile app now integrates JWT login, trip start/end, telemetry streaming, and queue status.
- Added dark-mode design system, trip summary modal, and coaching messages display.


- Added services/ml_service.py for SHAP-based trip analysis and insights.
- Extended Trip model with insights JSON and trip end responses return insights.

