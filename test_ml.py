import requests
import time
from datetime import datetime, timezone

BASE_URL = "http://127.0.0.1:8000"
unique_id = int(time.time())
email = f"test_{unique_id}@demo.com"

print("\n🚀 Starting End-to-End Localhost Test...")

# 1. Register
print(f"1️⃣ Registering dummy driver ({email})...")
reg_res = requests.post(f"{BASE_URL}/api/auth/register", json={"name": "AI Test", "email": email, "password": "pass"}).json()
driver_id = reg_res["driver_id"]

# 2. Login
print("2️⃣ Logging in to get secure JWT...")
token = requests.post(f"{BASE_URL}/api/auth/login", data={"username": email, "password": "pass"}).json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# 3. Create Vehicle
print("3️⃣ Registering a test vehicle...")
veh_res = requests.post(f"{BASE_URL}/api/vehicles", headers=headers, json={"make": "Test", "model": "Car", "year": 2024}).json()
vehicle_id = veh_res["vehicle_id"]

# 4. Start Trip
print("4️⃣ Starting a new trip...")
now = datetime.now(timezone.utc).isoformat()
trip_res = requests.post(f"{BASE_URL}/api/trips/start", headers=headers, json={
    "driver_id": driver_id, "vehicle_id": vehicle_id, "start_time": now, "start_lat": 40.0, "start_lon": -73.0
}).json()
trip_id = trip_res["trip_id"]

# 5. Send Telemetry (Simulate Harsh Braking & Speeding)
print("5️⃣ Sending telemetry data (simulating harsh braking!)...")
telemetry_data = [
    {"trip_id": trip_id, "timestamp": now, "latitude": 40.0, "longitude": -73.0, "speed": 120.0, "accel_x": -4.5, "accel_y": 0.0, "accel_z": 9.8, "gyro_x": 0, "gyro_y": 0, "gyro_z": 0}
]
requests.post(f"{BASE_URL}/api/telematics/batch", headers=headers, json=telemetry_data)

# 6. End Trip (TRIGGER ML)
print("6️⃣ Ending trip and triggering XGBoost/SHAP Pipeline...\n")
end_res = requests.post(f"{BASE_URL}/api/trips/end", headers=headers, json={
    "trip_id": trip_id, "end_time": now, "end_lat": 40.1, "end_lon": -73.1
}).json()

print("========================================")
print("🎉 TRIP ENDED! Here are your ML Insights:")
print("========================================")
print(f"⭐ Risk Score: {end_res.get('risk_score')}")
print(f"🚦 Risk Level: {end_res.get('risk_level')}")
print("🧠 SHAP Explanations:")
for insight in end_res.get('insights', []):
    print(f"   - {insight}")
print("========================================")
