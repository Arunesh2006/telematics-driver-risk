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
- Improved mobile telemetry resilience with AsyncStorage-backed queue, exponential backoff sync, and API health polling with connection status updates.

- Added Dockerfile for FastAPI container and docker-compose web service.
- Added pytest API tests and updated requirements with pytest/requests.


- Added SHAP explainability to ml/scoring.py and trip end responses.

- Built React Native UI with navigation, login, trip, and history screens.
- Mobile app now integrates JWT login, trip start/end, telemetry streaming, and queue status.
- Added dark-mode design system, trip summary modal, and coaching messages display.


- Added services/ml_service.py for SHAP-based trip analysis and insights.
- Extended Trip model with insights JSON and trip end responses return insights.


- Added scripts/seed_phase20.py to seed 10 drivers and 100 trips with insights.
- Updated dashboard.py with search, risk chart fix, and trip mapping tab.

- Restructured Streamlit dashboard into multipage app with Home.py.
- Added pages for leaderboard, driver analysis, and trip mapping.
- Added Streamlit Trip Analytics page with telemetry charts and CSV export.
- Added Streamlit Admin Settings page to store global engine rules in session state.



- Added Dockerfile.backend/Dockerfile.frontend and updated docker-compose for backend+frontend with API_URL.
- Mobile ApiService now reads EXPO_PUBLIC_API_URL from env with .env.example template.
- Added pydantic to requirements.txt for explicit dependency coverage.

- Updated database.py to use postgres host and added postgres healthcheck/depends_on in docker-compose.

- Added seed_db.py at repo root to seed 10 drivers/vehicles and 100 trips for Phase 27.

- Updated /api/leaderboard to return driver email and rank by highest average risk score.
- Reworked Home.py Streamlit dashboard to call the leaderboard API and plot scores.
- Added plotly to requirements for frontend visualization.

- Upgraded Streamlit UI with high-tech dark theme, glassmorphism CSS, KPI metrics, Plotly gauges/radar charts, and pydeck trip mapping.
- Added pydeck to requirements and frontend/.streamlit config for updated theme.

- Added seed_gps.py to generate India-based GPS telemetry and update trip coordinates.
- Trip Mapping page now queries TelemetryData for pydeck hex maps centered on telemetry.

- Added single-point /api/telematics POST endpoint for live GPS ingestion.
- Added create_live_trip.py script to fetch first driver and create live trip.

- Updated create_live_trip.py to use REST API auth/vehicles/trips instead of direct DB.

