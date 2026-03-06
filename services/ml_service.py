from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import shap
from sqlalchemy.orm import Session

from ml.feature_calc import calculate_features_from_telemetry
from ml.scoring import FEATURE_COLUMNS, get_pipeline

FEATURE_LABELS = {
    "distance_km": "trip distance",
    "duration_minutes": "trip duration",
    "harsh_braking_count": "harsh braking",
    "rapid_accel_count": "rapid acceleration",
    "sharp_turn_count": "sharp turning",
    "avg_speed_kph": "average speed",
    "max_speed_kph": "top speed",
    "night_driving_ratio": "night driving",
}


_pipeline = get_pipeline()
_explainer = shap.Explainer(_pipeline.model)


def analyze_trip_and_explain(
    trip_id: int, db: Session
) -> Tuple[Dict[str, float], float, str, List[str]]:
    features = calculate_features_from_telemetry(db, trip_id)
    feature_row = {name: float(features.get(name, 0.0)) for name in FEATURE_COLUMNS}
    data = pd.DataFrame([feature_row])

    prediction = float(_pipeline.model.predict(data)[0])
    score = float(np.clip(prediction, 0, 100))
    risk_level = _pipeline._score_to_level(score)

    shap_values = _explainer(data)
    values = shap_values.values if hasattr(shap_values, "values") else shap_values
    values = np.asarray(values)
    if values.ndim == 1:
        values = values.reshape(1, -1)
    row_values = values[0]

    ranked = sorted(
        zip(FEATURE_COLUMNS, row_values), key=lambda item: abs(item[1]), reverse=True
    )
    insights = [
        _format_insight(feature, value)
        for feature, value in ranked[:3]
        if abs(value) > 0
    ]

    return features, round(score, 2), risk_level, insights


def _format_insight(feature: str, shap_value: float) -> str:
    label = FEATURE_LABELS.get(feature, feature.replace("_", " "))
    magnitude = round(abs(shap_value), 2)
    if shap_value >= 0:
        return f"Your score was penalized +{magnitude} pts due to {label}."
    return f"Your score was reduced by {magnitude} pts thanks to {label}."
