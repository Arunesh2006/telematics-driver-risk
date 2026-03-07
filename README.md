# 🛰️ Real-Time Fleet Telemetry Command Center

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-00a393.svg)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15.0+-336791.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.25+-FF4B4B.svg)
![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED.svg)

> **A full-stack, containerized microservice architecture designed to ingest, store, and visualize high-frequency IoT GPS and sensor data in real-time.**

![Main Dashboard Overview](assets/dashboard_hero.png)

## 📖 Overview
The Fleet Telemetry Command Center is an end-to-end data pipeline built to bridge the gap between raw hardware telemetry and actionable intelligence. It features a high-throughput REST API for data ingestion, a relational database optimized for time-series geospatial data, and an interactive dashboard for real-time driver monitoring.

## 📸 System Previews

### 1. Geospatial Trip Mapping (Folium Integration)
Custom-engineered Folium integration to bypass Docker-WebGL limitations, rendering interactive OpenStreetMap routes with live start/end telemetry markers.
![Geospatial Mapping](assets/folium_map.png)

### 2. Live Risk Analytics & Speed Tracking
Deep-dive analytics showing real-time speed variations and acceleration profiles for driver behavior analysis.
![Risk Analytics](assets/telemetry_analytics.png)

### 3. Mobile Telemetry Ingestion
Native mobile integration showcasing robust telemetry handling. We utilize a side-by-side comparison to demonstrate the architecture's ability to queue data locally during network outages and synchronize with the FastAPI backend once connectivity is restored.

| **Live Streaming (Online)** | **Local Queuing (Offline)** |
| :---: | :---: |
| <img src="assets/mobile_online.png" width="320" /> | <img src="assets/mobile_offline.png" width="320" /> |

## 🏗️ System Architecture

The project is designed as a **Hybrid Edge-Cloud Telematics System**. It utilizes a mobile device as an **Edge Gateway** to bridge vehicle-level data (CAN Bus) to a containerized cloud backend.

![System Architecture Diagram](assets/mermaid-diagram (1).png)

### Core Microservices
1. **Vehicle Edge Layer (Mobile Gateway):** Bridges the vehicle's **OBD-II port** via Bluetooth (ELM327). It performs initial edge processing to filter noise and manages an **Offline Queue** for data resilience during network drops.
2. **FastAPI Backend (`/api`):** A high-throughput REST API that handles mTLS-authenticated telemetry ingestion, Pydantic schema validation, and database session management.
3. **Data Platform (PostgreSQL + PostGIS):** Relational storage utilizing SQLAlchemy ORM. It is optimized for time-series sensor data and geospatial route storage using normalized `Drivers`, `Trips`, and `TelemetryData` tables.
4. **Diagnostic & Scoring Engine:** Asynchronous background workers that interpret **OBD-II Diagnostic Trouble Codes (DTCs)** and calculate real-time **Driver Risk Scores** based on high-frequency accelerometer data.
5. **Streamlit Command Center:** A Pythonic frontend rendering dynamic Plotly gauges for risk analysis and custom HTML-compiled **Folium maps** to bypass containerized WebGL rendering limitations.
   
## ✨ Key Features & Technical Achievements

* **Robust Data Ingestion:** Engineered a `/api/telematics` endpoint capable of receiving continuous GPS streams and gracefully handling database session management.
* **Geospatial Visualization Bypass:** Overcame standard WebGL/Pydeck rendering limitations inherent in strict Dockerized browser environments by implementing a resilient, HTML-compiled **Folium OpenStreetMap** integration.
* **Dynamic Risk Scoring:** Implemented an analytics engine that calculates and visualizes real-time driver risk metrics using Plotly indicator gauges.
* **Fully Containerized:** The entire stack is orchestrated via `docker-compose`, ensuring absolute environment parity across development and production.

## 🚀 Quick Start Guide

### Prerequisites
* Docker and Docker Compose installed on your host machine.

### 1. Build and Run the Stack
Clone the repository and spin up the microservices:
```bash
git clone <your-repo-url>
cd fleet-telemetry-dashboard
docker-compose up --build -d
```

### 2. Seed the Database (Crucial)
Out of the box, the database is empty. To populate it with synthetic drivers and realistic GPS trip data, run the seed script:
```bash
docker-compose exec backend python seed_gps.py
```

### 3. Access the Command Center
Once seeded, open your browser and navigate to the Streamlit dashboard:
* **URL:** `http://localhost:8501`

Explore the **Trip Analytics** page to view driver speed gauges, or the **Trip Mapping** page to view the Folium-traced GPS routes.

## 📡 API Reference
To ingest live data from a physical device (like a phone running a GPS Webhook app), point the device to your host machine's IP address:

**`POST /api/telematics`**
```json
{
  "trip_id": 1,
  "timestamp": "2026-03-07T14:30:00Z",
  "latitude": 12.9716,
  "longitude": 77.5946,
  "speed": 45.2,
  "accel_x": 0.01,
  "accel_y": -0.05,
  "accel_z": 9.81
}
```

## 🛠️ Tech Stack Details
* **Language:** Python 3
* **API Framework:** FastAPI, Uvicorn, Pydantic
* **Database & ORM:** PostgreSQL, SQLAlchemy, psycopg2
* **Frontend:** Streamlit, Pandas
* **Data Visualization:** Plotly Express, Folium, streamlit-folium
