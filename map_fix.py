import streamlit as st
import pandas as pd
import requests

st.set_page_config(page_title="Trip Mapping", layout="wide")
st.title("🗺️ Trip Mapping Command Center")

try:
    # 1. Fetch Trips directly
    res = requests.get("http://backend:8000/api/trips", timeout=5)
    trips = res.json()
    
    if isinstance(trips, dict): 
        trips = trips.get('data', trips.get('trips', []))
        
    if not trips:
        st.warning("No trips found in database.")
        st.stop()
        
    trip_ids = [str(t.get('id', t.get('trip_id'))) for t in trips]
    selected_trip = st.selectbox("Select Trip ID to Map", trip_ids)
    
    # 2. Fetch Telemetry (Testing OpenHands' likely endpoints)
    endpoints = [
        f"http://backend:8000/api/telemetry/{selected_trip}",
        f"http://backend:8000/api/trips/{selected_trip}/telemetry",
        f"http://backend:8000/api/telemetry?trip_id={selected_trip}"
    ]
    
    data = None
    for ep in endpoints:
        try:
            t_res = requests.get(ep, timeout=2)
            if t_res.status_code == 200 and t_res.json():
                data = t_res.json()
                break
        except: 
            pass
            
    if not data:
        st.error(f"No GPS coordinates found for Trip #{selected_trip}.")
        st.stop()
        
    # 3. Clean and Map
    df = pd.DataFrame(data)
    df['latitude'] = pd.to_numeric(df.get('latitude'), errors='coerce')
    df['longitude'] = pd.to_numeric(df.get('longitude'), errors='coerce')
    df = df.dropna(subset=['latitude', 'longitude'])
    
    if df.empty:
        st.error("GPS data found, but coordinates are invalid.")
        st.dataframe(df)
        st.stop()
        
    st.success(f"Successfully loaded {len(df)} GPS points!")
    st.map(df, latitude='latitude', longitude='longitude', color='#00ff00', zoom=11)
    
except Exception as e:
    st.error(f"System Error: {e}")
