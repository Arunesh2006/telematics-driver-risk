# TASK: CODE CLEANUP AND PORTFOLIO POLISH (PHASE 43)
The user is finalizing this full-stack telemetry project for their Computer Science and Data Science portfolio. We need to clean up the temporary debugging files and write a highly professional, recruiter-ready README.md.

### STEP 1: CODE CLEANUP
1. Delete the temporary local debugging scripts from the root workspace. Specifically, delete `final_map_fix.py` and `create_live_trip.py`.
2. Do not touch the actual application files inside the `frontend/` or `backend/` directories.

### STEP 2: THE PORTFOLIO POLISH (README.md)
Create a highly professional `README.md` file in the root of the workspace. This will be the front page of the user's GitHub repository. It MUST include the following sections:

* **Project Title:** Something professional like "Real-Time Fleet Telemetry Command Center".
* **Overview:** A strong summary explaining that this is a full-stack IoT/telemetry ingestion, storage, and visualization pipeline.
* **Tech Stack:** Bullet points highlighting Python, FastAPI, PostgreSQL, SQLAlchemy, Streamlit, Folium, Docker, and Docker Compose.
* **System Architecture:** Briefly explain how the FastAPI backend ingests GPS data, stores it in a relational PostgreSQL database, and how the Streamlit frontend connects directly to the DB for real-time analytics and geographic mapping.
* **Key Technical Achievements:** * Built a live dashboard to monitor driver risk scores and vehicle telemetry.
  * Overcame WebGL/Pydeck rendering limitations inside Docker by engineering an HTML-based Folium map integration.
  * Containerized the entire microservice architecture using Docker Compose.
* **Quick Start Guide:** Clear instructions on how someone else can clone this repo and run it using `docker-compose up --build`.

### COMPLETION
Save the `README.md` file. In your final message to the user, confirm that the workspace is clean and the README is ready for their GitHub.
# Software Requirements (Telematics Driver-Risk Platform)

**System Overview:** Design a **usage-based insurance telematics platform** that collects driving data via a smartphone app (and optional OBD-II Bluetooth dongle), computes driving behavior features, and outputs risk scores for each trip and driver. The system must support real-time ingestion of high-frequency sensor data (GPS, accelerometer, gyroscope, OBD metrics), scale to many users (e.g. 100k+ drivers with hundreds of requests/second【6†L33-L40】【26†L1-L4】), and comply with data privacy laws (explicit consent, limited retention)【21†L145-L153】【21†L206-L210】. Key goals include accurate risk scoring, user engagement (leaderboards, rewards), and secure, reliable operation.

## Functional Requirements (Features & Flows)

- **User/Driver Management:** API to **register/login** drivers, manage profile and vehicle details. Drivers must **opt in** explicitly for telematics data collection【21†L169-L177】. Store minimal PII (e.g. name, contact) in a secure `drivers` table. 
- **Vehicle/Device Linking:** Ability to link a **vehicle/OBD device** to a driver profile. Store in a `vehicles` table (make, model, VIN/plate optional). Support multiple vehicles per driver. 
- **Trip Lifecycle:** Endpoints to **start** and **end trips**. On trip start, record `trip_id`, driver, vehicle, start time and GPS location. On trip end, record end time/location and finalize data. Store each trip in a `trips` table with `trip_id, driver_id, vehicle_id, start_time, end_time, start_location, end_location`【6†L33-L40】【26†L1-L4】. 
- **Real-time Telemetry Upload:** The mobile app streams sensor data to the server via APIs (e.g. every 1–5 seconds). Required telemetry includes: **GPS** (latitude, longitude, timestamp, accuracy), **speed** (from GPS/OBD), **acceleration** (x/y/z), **gyroscope/orientation**, and optional **OBD-II metrics** (engine RPM, throttle position, fuel rate, etc.). As Sengün Law notes, telematic data encompasses speed, braking, acceleration patterns, travel distances, and location【21†L145-L153】. The API must ingest each data point linked to a trip. 

- **Data Processing & Features:** After trip completion, compute driving features from raw data. Key features include: 
  - **Distance, Duration:** Compute total distance (Haversine) and time.  
  - **Speed Metrics:** Average and max speed; percent time above speed limits (using map data).  
  - **Harsh Events:** Count of **harsh brakings** (deceleration below threshold) and **rapid accelerations** (accel above threshold)【6†L87-L91】【25†L62-L70】.  
  - **Cornering:** Sharp turns count (e.g. high lateral accel or gyro) and lateral acceleration magnitude.  
  - **Consistency:** Speed variance or adherence to traffic signals.  
  - **Time-of-Day:** Night-driving ratio (night hours vs total).  
  - **External Context:** Optionally enrich with road type, speed limit and weather data to distinguish risk (e.g. speeding on highway vs city)【25†L152-L160】.  
- **Risk Scoring:** Feed features into an ML model (e.g. XGBoost) to produce a **risk score** (0–100) and category (e.g. Low/Medium/High). The model should be trained on historical labeled data. Use cross-validation and monitor performance. Optionally include explainability (e.g. SHAP values) to indicate which features drive the risk score. For example, _“harsh braking: +20 risk”_. The High-Mobility article highlights that driver scoring uses acceleration, braking, cornering, speed, etc.【25†L62-L70】.  
- **Engagement & Reporting:** Provide APIs and a dashboard to retrieve trip summaries, features, and scores. Include a **leaderboard** of safest drivers (lowest risk). Send optional alerts (e.g. “You had 3 harsh brakes this trip”). All data (raw and aggregated) is queryable for analytics.  

## API Specification (Endpoints & Data Contracts)

Use RESTful JSON APIs with HTTPS. Include authentication (e.g. JWT tokens). Validate inputs and use appropriate HTTP status codes【28†L147-L156】. Error responses must have a consistent structure, e.g.:  
```
{ "status":"error", "statusCode":404, "error": { "code":"RESOURCE_NOT_FOUND", "message":"Trip not found", "details":"No active trip with id 'T123'", "timestamp":"2026-03-05T10:23:45Z", "path":"/api/trips/end" }} 
```【28†L232-L240】. Sensitive info must be omitted【28†L147-L156】. Key endpoints include:  
- **POST /api/auth/register:** Create driver account (fields: name, email, password). Returns driver ID.  
- **POST /api/auth/login:** Authenticate and return access token.  
- **GET /api/drivers/{driver_id}:** Retrieve driver profile and aggregated risk.  
- **PUT /api/drivers/{driver_id}:** Update driver or vehicle info.  
- **POST /api/trips/start:** Begin a new trip. Body: `{driver_id, vehicle_id, start_time, start_lat, start_lon}`. Returns `trip_id`.  
- **POST /api/telematics:** Upload single telemetry point. Body includes `{trip_id, timestamp, speed, accel_x, accel_y, accel_z, gyro_x,y,z, latitude, longitude, rpm, throttle, ...}`. Associates record with trip. Alternatively, a **batch** endpoint (e.g. `/api/telematics/batch`) accepts an array of points to reduce overhead.  
- **POST /api/trips/end:** End a trip. Body: `{trip_id, end_time, end_lat, end_lon}`. Triggers feature computation and risk scoring. Returns summary: distance, duration, risk_score, risk_level.  
- **GET /api/trips/{driver_id}:** List recent trips for driver (with summary stats and scores).  
- **GET /api/features/{trip_id}:** (Optional) Return computed features for a trip.  
- **GET /api/risk/{driver_id}:** (Optional) Return cumulative risk (e.g. average over last N trips).  
- **GET /api/leaderboard:** List drivers ranked by safety score.  
- **POST /api/support/log:** (Internal) Receive app debug logs for troubleshooting (with proper user consent).  

All requests must authenticate (except login/register) and use SSL. Use standard status codes (200/201 OK, 400 Bad Request, 401 Unauthorized, 404 Not Found, 500 Server Error)【28†L147-L156】【28†L232-L240】. Implement rate limiting as needed to protect the APIs.

## Database Schema and Storage

Use a relational database (e.g. PostgreSQL) for structured data. Main tables:  
- **drivers:** `(driver_id PK, name, email, signup_date, ... )`. Encrypted password or use identity service.  
- **vehicles:** `(vehicle_id PK, driver_id FK, make, model, year, VIN/plate)`.  
- **trips:** `(trip_id PK, driver_id FK, vehicle_id FK, start_time, end_time, start_lat, start_lon, end_lat, end_lon, distance, duration, risk_score, risk_level)`. Index on `driver_id` and `trip_id` for queries.  
- **telemetry_data:** `(record_id PK, trip_id FK, timestamp, latitude, longitude, speed, accel_x, accel_y, accel_z, gyro_x, gyro_y, gyro_z, rpm, throttle, ...)`. Index on `(trip_id, timestamp)`. Store raw data at fixed intervals (e.g. 1–5s). If volume is very high, consider a time-series DB or compressing old data.  
- **trip_features:** `(trip_id PK, avg_speed, max_speed, harsh_brake_count, rapid_accel_count, turn_count, overspeed_pct, night_ratio, ... )`. Alternatively, compute features on the fly, but persisting enables auditing.  
- **risk_log:** `(trip_id, driver_id, risk_score, risk_level, model_version, timestamp)`. History of scoring events.  

Respect data normalization and constraints. For large scale, shard or partition if needed (e.g. by date). Comply with retention (below).

## Data Retention and Privacy

All telematics data is **personal data**【21†L145-L153】. System must implement:  
- **Consent:** Require explicit opt-in from drivers to collect location/behavior data【21†L169-L177】. Include consent timestamps and versioning.  
- **Minimization:** Collect only needed data types (speed, accel, location, distance, timestamps)【21†L145-L153】. Avoid collecting unrelated PII (e.g. do not track phone contacts or unrelated sensors).  
- **Retention Policy:** Define retention (e.g. delete raw telemetry after 1 year, aggregated scores after 3 years). As a legal best practice, “data retention periods should be clearly determined and data should be deleted at the end of these periods”【21†L206-L210】. Anonymize or aggregate older data for analysis.  
- **Security:** Encrypt data at rest and in transit. PII (driver info) stored hashed/encrypted. Access control on data (no plaintext logs of PII).  
- **Compliance:** Follow GDPR/PDPA-like rules: allow users to view/download their data, and request deletion. Ensure transparency (clear privacy policy).  

## Feature Engineering & Analytics

After trip end, process raw telemetry into driving metrics:  
- **Trip distance and time** (calculate via GPS coordinates and timestamps).  
- **Speed stats:** average/maximum speed, speed limit compliance (compare against map speed limits).  
- **Acceleration events:** count events where longitudinal acceleration ≫ +3 m/s² (rapid accel) or ≪ –3 m/s² (hard brake)【25†L62-L70】【6†L87-L91】.  
- **Cornering events:** identify high lateral acceleration or gyro peaks.  
- **Smoothness/consistency:** e.g. jerk (derivative of accel), speed variance.  
- **Driving context:** proportion of night driving (e.g. between 22:00–05:00).  
- **External data:** optionally integrate road type (highway vs city) and weather (rain, snow) to contextualize behaviors【25†L152-L160】.  

These features should be normalized (e.g. per kilometer or per hour) for fair comparison. Store features in `trip_features`. Also log any anomalous points (e.g. impossible spikes) for debugging.

## Machine Learning & Scoring Pipeline

- **Model Training:** Using historical trip features and ground-truth labels (claims or expert scores), train a risk model (e.g. gradient boosted trees). Cross-validate and tune to prevent overfitting.  
- **Inference:** On each trip completion, feed the trip’s features into the ML model to compute a **risk_score** and risk category. Store the result with a timestamp.  
- **Periodic Retraining:** Schedule retraining (e.g. monthly) with new data to adapt to changing behavior patterns. Use versioning for the model.  
- **Explainability:** Optionally compute feature attributions (e.g. with SHAP) so the system can report why a trip was risky. This helps build trust (“Your score was +X due to speeding and +Y due to harsh braking”).  
- **Batch vs Real-time:** Scoring can be immediate (upon trip end) since volume is moderate per trip. For high throughput, use a message queue or stream processing (e.g. Kafka) to decouple ingestion from scoring.

## Mobile App & OBD Integration

- **Smartphone Sensors:** The mobile app (Android/iOS/Flutter) runs in the background and collects: GPS location, accelerometer, gyroscope, and optionally magnetometer/barometer. It should use efficient sampling (e.g. 1–5 Hz) to save battery. It must request location and motion permissions from the user.  
- **Bluetooth OBD-II:** Support ELM327-style OBD-II dongles via Bluetooth. On pairing, regularly query standard PIDs such as engine RPM (PID 010C), vehicle speed (010D), throttle position (0111), engine load (0104), etc. This yields high-quality vehicle data【15†L92-L100】. Use an SDK or library that automatically handles Bluetooth connectivity in the background【15†L85-L94】.  
- **Automatic Sync:** As Damoov’s SDK demonstrates, the app should **automatically sync** OBD and phone data in the background without user intervention【15†L92-L100】. That is, once the trip starts, data flows seamlessly: “Data is automatically synced between the Bluetooth OBD, smartphone, and telematics platform. Everything runs fully automated without the driver needing to open an app”【15†L92-L100】.  
- **Data Queueing:** The app must handle offline scenarios. Telemetry should be buffered locally (with timestamps and sequence IDs) if the network is unavailable, and sent once reconnected. Implement retries with exponential backoff for failed uploads. The app should ensure **exactly-once** or **at-least-once** delivery (deduplicate on server if needed).  
- **Energy Management:** Throttle sensor collection to balance accuracy and battery. Use location updates only when moving (pause when stationary).  
- **User Feedback:** The app UI should display real-time trip status, connectivity, and any errors (e.g. “OBD disconnected – reconnect to continue data logging”). It may also show running risk metrics or gamification (badges, leaderboard) to motivate safe driving.

## Data Ingestion and Processing Flow

1. **Trip Start:** Driver taps “Start Trip.” App records initial GPS fix and calls `/api/trips/start`. Server logs trip start.  
2. **Live Streaming:** As driver moves, the app collects sensors and OBD data and periodically POSTS to `/api/telematics`. Each record includes `trip_id` and a timestamp. The server **validates** inputs (correct trip_id, valid ranges) and writes to `telemetry_data`. (If invalid data, return 400 and log the event.)  
3. **Trip End:** Driver taps “End Trip.” App sends a final `/api/trips/end` with end GPS. Server finalizes the trip record.  
4. **Feature Calculation:** A backend process (triggered or scheduled) reads all telemetry for that trip, computes features, and writes to `trip_features`. Use SQL or a data-processing job.  
5. **Risk Scoring:** The features are fed into the ML model to generate `risk_score`/`risk_level` which is saved in `trips.risk_score`.  
6. **Post-Processing:** Optionally, update driver’s aggregate score, add to leaderboards, send notifications or suggestions via other APIs.  
7. **Data Availability:** Processed data is made available through API (`/api/trips/{driver}`) and dashboard queries. All steps should log activity and handle errors (see below).  

Throughout, ensure idempotency (using unique trip IDs) and maintain data ordering. Use HTTPS/TLS for all API calls. For scalability, consider ingesting into a streaming service (Kafka/Kinesis) for decoupling ingestion from processing if needed.

## Validation and Error Handling

- **API Validation:** All API inputs must be strictly validated (required fields, numeric ranges, data types). For example, reject nonsensical GPS coordinates or negative speeds.  
- **HTTP Errors:** On bad requests, return **400 Bad Request** with JSON error explaining which field is wrong. For missing resources, return **404 Not Found**【28†L147-L156】. For unauthorized/expired tokens, return **401 Unauthorized**. For server-side issues, use **500 Internal Server Error** with a generic message.  
- **Consistent Error Format:** Follow a consistent JSON error schema as above【28†L232-L240】. Do not expose stack traces or sensitive info in errors【28†L147-L156】. Include a `timestamp` and request path for troubleshooting.  
- **Logging:** Every error (client or server) should be logged with a unique request ID and context (trip_id, driver_id). This aids debugging. Retain logs in a central store (e.g. Elasticsearch).  
- **Mobile Sync Errors:** If the app fails to send data (network or server down), it should retry and alert the user if persistent. The server should handle duplicates (e.g. by rejecting already-logged record IDs).  
- **Data Integrity:** If telemetry timestamps are out of order or overlap trips, handle gracefully (e.g. ignore late packets or append if during trip). Mark any inconsistency for audit.  
- **Invalid OBD Data:** If OBD readings are missing or out of plausible range, app should flag (e.g. set throttle=0) but continue using other data. The backend can ignore null OBD fields.  
- **Anomalies:** If feature calculations produce impossible values (e.g. negative distance), raise an alert.  

By handling errors cleanly and logging them, the system remains robust and debuggable【28†L147-L156】.

## Security and Compliance

- **Encryption:** Use HTTPS for all API traffic. Store data encrypted at rest. Use TLS for DB connections.  
- **Authentication:** Use token-based auth (JWT/OAuth). Tokens expire and are revocable. Optionally support 2FA for driver portal.  
- **Authorization:** Enforce that drivers can only access their own data. Admin endpoints (if any) require elevated roles.  
- **Data Protection:** PII (name, email) should be hashed/encrypted. Location and behavioral data should be treated as sensitive; apply role-based access (only authorized services can read raw telemetry)【25†L159-L164】.  
- **Auditing & Logging:** Maintain audit trails of data access. Log whenever sensitive data is retrieved or exported.  
- **Consent & Privacy:** Present clear disclosures in the app about what is collected. Allow drivers to withdraw consent and have their data deleted.  
- **Standards:** Comply with relevant standards (ISO 27001 for security, GDPR/PDPA for data privacy). Maintain an updated privacy policy and data processing agreement.  

## Deployment & Scalability

- **Microservices Architecture:** Containerize services (backend API, ML scoring, database) using Docker. Deploy on a cloud platform or cluster (e.g. Kubernetes) to allow horizontal scaling. For example, running in AWS/GCP/EKS enables handling spikes.  
- **Database:** Use a managed PostgreSQL with replication. Partition telemetry_data by date if needed. Consider a time-series DB (InfluxDB) for raw sensor streams if volume is huge.  
- **Load Balancing:** Front the API with a load balancer or API gateway to distribute requests. Implement autoscaling based on CPU or request metrics.  
- **High Throughput:** As proven in practice, similar systems have scaled to 100k+ users and hundreds of requests/sec【6†L33-L40】. Design for that scale: use caching (e.g. Redis) for frequent reads, and asynchronous processing (workers/queues) for heavy tasks (feature computation) to avoid blocking ingestion.  
- **CI/CD:** Set up continuous integration pipelines (tests, security scans) and automated deployment pipelines. Every change (code or model) must be tested before production rollout.  
- **Configuration:** Store secrets (API keys, DB passwords) in a secure vault. Use environment variables for config. Maintain separate dev/test/prod environments.

## Testing and Validation

- **Unit Tests:** Write tests for each component: API handlers, database operations, feature computation, ML scoring. Cover edge cases (e.g. zero-length trips).  
- **Integration Tests:** Simulate full trip flows: the app posts telemetry, server computes score, and checks outputs. Use tools like pytest and Postman/Newman for API tests.  
- **End-to-End:** On a staging environment, test with a real or emulated mobile app sending dummy data, verifying end-to-end functionality.   
- **Performance Testing:** Use load tests (e.g. JMeter or Locust) to simulate thousands of trips and concurrent users. Ensure latency stays low (e.g. <200ms for API calls, <1s for scoring).  
- **Data Quality Tests:** Validate that feature generation is correct by running known test trajectories. Check model predictions match expectations.  
- **Security Testing:** Perform penetration testing on APIs (SQL injection, auth bypass). Audit code for vulnerabilities.  
- **Usability:** Test the mobile app UI for correct prompts and user flows (start/end trip, permission requests, error messages).

## Monitoring and Operations

- **Logging:** Aggregate logs from all services (APIs, background jobs, mobile app errors) into a centralized system (e.g. ELK Stack or CloudWatch). Tag logs by request_id, driver_id, trip_id.  
- **Metrics:** Continuously monitor: 
  - **Ingestion Rate:** records/sec received【32†L9-L18】.  
  - **Processing Latency:** time from trip end to score availability【32†L15-L19】.  
  - **Error Rates:** % of API calls failing or returning errors.  
  - **Anomaly Detection:** fraction of trips with implausible data【32†L28-L33】.  
  - **System Load:** CPU, memory of services.  
  Use Prometheus/Grafana or cloud monitoring.  
- **Alerts:** Set alerts if ingestion rate drops (indicating app issues) or spikes in errors. If processing queue backs up, alert ops.  
- **Health Checks:** Each service exposes a health endpoint; monitor them. Automatically restart failed services (k8s liveness probes).  
- **Data Auditing:** Periodically audit retention compliance (e.g. scripts that delete old data). Verify backups are running.  
- **User Support:** Provide a way for users to report issues (support email/endpoint). Track bug reports and crash logs.  
- **Runbook:** Maintain an operational playbook: how to recover from failures (database restore, etc.), contact points, and escalation for incidents. Include steps for on-call engineers to handle common issues.  

By following this specification, the OpenHands agent can generate the full system (APIs, DB schema, feature pipeline, mobile integration, etc.) in logical order. The result will be a robust telematics-driven insurance platform that ingests driving data, computes safety scores, and serves analytics via REST APIs【6†L33-L40】【15†L92-L100】【25†L62-L70】.
