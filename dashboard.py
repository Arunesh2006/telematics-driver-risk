import os

import pandas as pd
import streamlit as st

from database import engine


st.set_page_config(page_title="Telematics Risk Dashboard", layout="wide")
st.title("Telematics Risk Dashboard")

summary_df = pd.read_sql(
    "SELECT COUNT(*) AS total_trips, AVG(risk_score) AS avg_risk_score FROM trips",
    engine,
)

if summary_df.empty:
    total_trips = 0
    avg_risk_score = None
else:
    total_trips = int(summary_df.loc[0, "total_trips"] or 0)
    avg_risk_score = summary_df.loc[0, "avg_risk_score"]

avg_display = f"{avg_risk_score:.2f}" if avg_risk_score is not None else "N/A"

col1, col2 = st.columns(2)
col1.metric("Total Trips", total_trips)
col2.metric("Average Risk Score", avg_display)

trips_df = pd.read_sql("SELECT * FROM trips", engine)
st.dataframe(trips_df, use_container_width=True)

risk_image_path = os.path.join("output", "risk_score_distribution.png")
if os.path.exists(risk_image_path):
    st.image(risk_image_path, caption="Risk Score Distribution")
else:
    st.warning("Risk score distribution image not found.")
