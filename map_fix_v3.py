import streamlit as st
import pandas as pd
import requests

st.set_page_config(page_title="Trip Mapping", layout="wide")
st.title("🗺️ Trip Mapping Command Center")

API_URL = "http://backend:8000"

try:
    # 1. Fetch ALL Trips Directly (No driver filtering needed)
    trips_res = requests.get(f"{API_URL}/api/trips", timeout=5)
    all_trips = trips_res.json()
    
    if isinstance(all_trips, dict):
        all_trips = all_trips.get('data', all_trips.get('trips', []))
        
    if not all_trips:
        st.warning("No trips exist in the database at all.")
        st.stop()
        
    # 2. Create a simple dropdown for ALL trips
    trip_options = {}
    for t in all_trips:
        t_id = t.get('id', t.get('trip_id', 'Unknown'))
        d_id = t.get('driver_id', t.get('user_id', 'Unknown'))
        trip_options[f"Trip #{t_id} (Driver: {d_id})"] = t_id
        
    selected_trip_label = st.selectbox("Select Any Trip to Map", list(trip_options.keys()))
    selected_trip_id = trip_options[selected_trip_label]

    # 3. Fetch GPS Telemetry
    endpoints = [
        f"{API_URL}/api/telemetry/{selected_trip_id}",
        f"{API_URL}/api/trips/{selected_trip_id}/telemetry",
        f"{API_URL}/api/telemetry?trip_id={selected_trip_id}"
    ]
    
    telemetry_data = None
    for ep in endpoints:
        try:
            t_res = requests.get(ep, timeout=3)
            if t_res.status_code == 200 and t_res.json():
                telemetry_data = t_res.json()
                break
        except:
            continue
            
    if not telemetry_data:
        st.error(f"No GPS route data found for Trip #{selected_trip_id}.")
        st.stop()
        
    # 4. Clean and Map the Data
    df = pd.DataFrame(telemetry_data)
    
    if 'latitude' not in df.columns or 'longitude' not in df.columns:
        st.error("Data found, but it is missing latitude/longitude columns!")
        st.write(df.head())
        st.stop()
        
    df['latitude'] = pd.to_numeric(df['latitude'], errors='coerce')
    df['longitude'] = pd.to_numeric(df['longitude'], errors='coerce')
    df = df.dropna(subset=['latitude', 'longitude'])
    
    if df.empty:
        st.error("GPS coordinates are corrupted (NaN).")
        st.stop()
        
    st.success(f"Successfully loaded {len(df)} GPS points!")
    st.map(df, latitude='latitude', longitude='longitude', color='#00ff00', zoom=11)
    
except Exception as e:
    st.error(f"System Error: {e}")
