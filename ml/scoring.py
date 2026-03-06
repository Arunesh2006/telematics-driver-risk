from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import shap
from xgboost import XGBRegressor

FEATURE_COLUMNS = [
    "distance_km",
    "duration_minutes",
    "harsh_braking_count",
    "rapid_accel_count",
    "sharp_turn_count",
    "avg_speed_kph",
    "max_speed_kph",
    "night_driving_ratio",
]

EXPLANATION_MAP = {
    "distance_km": "Longer trip distance increased your risk",
    "duration_minutes": "Longer trip duration increased your risk",
    "harsh_braking_count": "Harsh braking increased your risk",
    "rapid_accel_count": "Rapid acceleration increased your risk",
    "sharp_turn_count": "Sharp cornering increased your risk",
    "avg_speed_kph": "Higher average speed increased your risk",
    "max_speed_kph": "Higher top speed increased your risk",
    "night_driving_ratio": "Night driving increased your risk",
}


DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "synthetic_trips.csv"


class RiskScoringPipeline:
    def __init__(self, model: XGBRegressor) -> None:
        self.model = model
        self.explainer = shap.TreeExplainer(self.model)

    @classmethod
    def train_from_csv(cls, data_path: Path = DATA_PATH) -> "RiskScoringPipeline":
        if not data_path.exists():
            raise FileNotFoundError(
                f"Training data not found at {data_path}. Run scripts/generate_data.py first."
            )
        data = pd.read_csv(data_path)
        required_columns = set(FEATURE_COLUMNS + ["risk_score"])
        missing_columns = required_columns - set(data.columns)
        if missing_columns:
            raise ValueError(f"Training data missing columns: {sorted(missing_columns)}")

        features = data[FEATURE_COLUMNS]
        target = data["risk_score"]

        model = XGBRegressor(
            n_estimators=220,
            max_depth=4,
            learning_rate=0.1,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="reg:squarederror",
            random_state=42,
        )
        model.fit(features, target)
        return cls(model)

    def score_trip(self, features: Dict[str, float]) -> Tuple[float, str, List[str]]:
        feature_row = {name: float(features.get(name, 0.0)) for name in FEATURE_COLUMNS}
        data = pd.DataFrame([feature_row])
        prediction = float(self.model.predict(data)[0])
        score = float(np.clip(prediction, 0, 100))
        explanations = self._explain_trip(data)
        return round(score, 2), self._score_to_level(score), explanations

    def _explain_trip(self, data: pd.DataFrame) -> List[str]:
        shap_values = self.explainer(data)
        values = shap_values.values if hasattr(shap_values, "values") else shap_values
        values = np.asarray(values)
        if values.ndim == 1:
            values = values.reshape(1, -1)
        row_values = values[0]
        positive_contributions = [
            (feature, float(value))
            for feature, value in zip(FEATURE_COLUMNS, row_values)
            if value > 0
        ]
        positive_contributions.sort(key=lambda item: item[1], reverse=True)
        top_features = positive_contributions[:3]
        return [
            EXPLANATION_MAP.get(
                feature, f"{feature.replace('_', ' ').capitalize()} increased your risk"
            )
            for feature, _ in top_features
        ]

    @staticmethod
    def _score_to_level(score: float) -> str:
        if score < 34:
            return "Low"
        if score < 67:
            return "Medium"
        return "High"


_pipeline = RiskScoringPipeline.train_from_csv()



def get_pipeline() -> RiskScoringPipeline:
    return _pipeline


def score_trip(features: Dict[str, float]) -> Tuple[float, str, List[str]]:
    return _pipeline.score_trip(features)
