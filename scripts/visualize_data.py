from __future__ import annotations

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from sqlalchemy import create_engine, text

ROOT_PATH = Path(__file__).resolve().parents[1]
if str(ROOT_PATH) not in sys.path:
    sys.path.insert(0, str(ROOT_PATH))

from database import DATABASE_URL

OUTPUT_DIR = ROOT_PATH / "output"


def compute_risk_level(score: float | None) -> str | None:
    if score is None or pd.isna(score):
        return None
    if score < 33:
        return "Low"
    if score < 66:
        return "Medium"
    return "High"


def fetch_trips() -> pd.DataFrame:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    with engine.connect() as connection:
        dataframe = pd.read_sql(text("SELECT * FROM trips ORDER BY trip_id"), connection)
    return dataframe


def add_missing_features(dataframe: pd.DataFrame) -> pd.DataFrame:
    if "avg_speed_kph" not in dataframe.columns:
        if {"distance", "duration"}.issubset(dataframe.columns):
            avg_speed = (dataframe["distance"] / dataframe["duration"]) * 60
            dataframe["avg_speed_kph"] = avg_speed
        elif {"distance_km", "duration_minutes"}.issubset(dataframe.columns):
            avg_speed = (dataframe["distance_km"] / dataframe["duration_minutes"]) * 60
            dataframe["avg_speed_kph"] = avg_speed

    if "harsh_braking_count" not in dataframe.columns:
        supplemental_path = ROOT_PATH / "data" / "synthetic_trips.csv"
        if supplemental_path.exists():
            supplemental = pd.read_csv(supplemental_path)
            if len(supplemental) >= len(dataframe):
                dataframe["harsh_braking_count"] = supplemental[
                    "harsh_braking_count"
                ].iloc[: len(dataframe)].reset_index(drop=True)
        if "harsh_braking_count" not in dataframe.columns:
            raise ValueError("harsh_braking_count is missing from trips data.")

    if "risk_level" not in dataframe.columns or dataframe["risk_level"].isna().any():
        dataframe["risk_level"] = dataframe["risk_score"].apply(compute_risk_level)

    return dataframe


def plot_risk_score_distribution(dataframe: pd.DataFrame) -> None:
    plt.figure(figsize=(8, 6))
    sns.histplot(dataframe["risk_score"].dropna(), bins=20, kde=True, color="#4C72B0")
    plt.xlabel("Risk Score")
    plt.ylabel("Frequency")
    plt.title("Risk Score Distribution")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "risk_score_distribution.png")
    plt.close()


def plot_harsh_braking_vs_risk(dataframe: pd.DataFrame) -> None:
    plt.figure(figsize=(8, 6))
    sns.regplot(
        data=dataframe,
        x="harsh_braking_count",
        y="risk_score",
        scatter_kws={"alpha": 0.6},
        line_kws={"color": "#C44E52"},
    )
    plt.xlabel("Harsh Braking Events")
    plt.ylabel("Risk Score")
    plt.title("Harsh Braking vs Risk Score")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "harsh_braking_vs_risk_score.png")
    plt.close()


def plot_speed_vs_risk_level(dataframe: pd.DataFrame) -> None:
    plt.figure(figsize=(8, 6))
    order = ["Low", "Medium", "High"]
    sns.boxplot(
        data=dataframe,
        x="risk_level",
        y="avg_speed_kph",
        order=[level for level in order if level in dataframe["risk_level"].unique()],
    )
    plt.xlabel("Risk Level")
    plt.ylabel("Average Speed (kph)")
    plt.title("Speed vs Risk Level")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "speed_vs_risk_level.png")
    plt.close()


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")

    trips = fetch_trips()
    trips = trips.reset_index(drop=True)
    trips = add_missing_features(trips)

    plot_risk_score_distribution(trips)
    plot_harsh_braking_vs_risk(trips)
    plot_speed_vs_risk_level(trips)

    print(f"Saved visualizations to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
