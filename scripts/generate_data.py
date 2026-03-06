from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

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


def main() -> None:
    rng = np.random.default_rng(42)
    sample_size = 1000

    distance_km = rng.uniform(1, 220, sample_size)
    avg_speed_kph = rng.uniform(20, 110, sample_size)
    duration_minutes = (distance_km / avg_speed_kph) * 60
    duration_minutes *= rng.normal(1.0, 0.06, sample_size)
    duration_minutes = np.clip(duration_minutes, 5, None)

    max_speed_kph = avg_speed_kph + rng.uniform(5, 45, sample_size)

    harsh_braking_count = rng.poisson(lam=np.clip(distance_km / 35, 0.3, None))
    rapid_accel_count = rng.poisson(lam=np.clip(distance_km / 30, 0.3, None))
    sharp_turn_count = rng.poisson(lam=np.clip(distance_km / 45, 0.2, None))

    night_driving_ratio = rng.beta(2.2, 5.5, sample_size)

    risk_base = (
        5
        + harsh_braking_count * 3.5
        + rapid_accel_count * 3.0
        + sharp_turn_count * 2.5
        + np.maximum(max_speed_kph - 80, 0) * 0.6
        + np.maximum(avg_speed_kph - 60, 0) * 0.2
        + night_driving_ratio * 25
    )
    risk_noise = rng.normal(0, 5, sample_size)
    risk_score = np.clip(risk_base + risk_noise, 0, 100)

    data = pd.DataFrame(
        {
            "distance_km": distance_km,
            "duration_minutes": duration_minutes,
            "harsh_braking_count": harsh_braking_count,
            "rapid_accel_count": rapid_accel_count,
            "sharp_turn_count": sharp_turn_count,
            "avg_speed_kph": avg_speed_kph,
            "max_speed_kph": max_speed_kph,
            "night_driving_ratio": night_driving_ratio,
            "risk_score": risk_score,
        }
    )

    output_dir = Path(__file__).resolve().parents[1] / "data"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "synthetic_trips.csv"
    data.to_csv(output_path, index=False)
    print(f"Wrote {len(data)} rows to {output_path}")


if __name__ == "__main__":
    main()
