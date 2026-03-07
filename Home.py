import os

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

st.set_page_config(page_title="Telematics Fleet Dashboard", layout="wide")

st.markdown(
    """
    <style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    .glass-card,
    div[data-testid="stMetric"] {
        background: rgba(38, 39, 48, 0.6);
        border: 1px solid rgba(0, 245, 255, 0.25);
        border-radius: 16px;
        padding: 1rem;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
        backdrop-filter: blur(12px);
    }
    div[data-testid="stMetricLabel"] {
        font-size: 0.9rem;
        color: rgba(230, 241, 255, 0.75);
    }
    div[data-testid="stMetricValue"] {
        color: #00F5FF;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Telematics Fleet Dashboard")
st.caption("Fleet-level safety rankings based on average risk scores.")

api_url = os.getenv("API_URL", "http://backend:8000").rstrip("/")
leaderboard_url = f"{api_url}/api/leaderboard"

with st.spinner("Loading leaderboard data..."):
    try:
        response = requests.get(leaderboard_url, timeout=10)
        response.raise_for_status()
        leaderboard_data = response.json()
    except requests.RequestException as exc:
        st.error("Unable to load leaderboard data from the backend.")
        st.caption(str(exc))
        st.stop()

if not leaderboard_data:
    st.info("No leaderboard data available yet.")
    st.stop()

leaderboard_df = pd.DataFrame(leaderboard_data).rename(
    columns={
        "driver_id": "Driver ID",
        "email": "Driver Email",
        "trip_count": "Total Trips",
        "average_risk_score": "Average Risk Score",
    }
)

leaderboard_df["Total Trips"] = leaderboard_df["Total Trips"].fillna(0).astype(int)
leaderboard_df["Average Risk Score"] = leaderboard_df["Average Risk Score"].fillna(0).round(2)
leaderboard_df["Driver"] = leaderboard_df["Driver Email"].fillna("")
leaderboard_df.loc[leaderboard_df["Driver"].eq(""), "Driver"] = (
    "Driver " + leaderboard_df["Driver ID"].astype(str)
)

st.subheader("Driver Leaderboard")
styled_leaderboard = (
    leaderboard_df[["Driver ID", "Driver Email", "Total Trips", "Average Risk Score"]]
    .style.format({"Average Risk Score": "{:.2f}", "Total Trips": "{:.0f}"})
    .background_gradient(subset=["Average Risk Score"], cmap="Greens")
)
st.dataframe(styled_leaderboard, use_container_width=True, hide_index=True)

st.subheader("Average Risk Score by Driver")
fig = px.bar(
    leaderboard_df,
    x="Driver",
    y="Average Risk Score",
    text="Average Risk Score",
)
fig.update_traces(texttemplate="%{text:.2f}", textposition="outside")
fig.update_layout(yaxis_range=[0, 100], xaxis_title="Driver", yaxis_title="Average Risk Score")
st.plotly_chart(fig, use_container_width=True)
