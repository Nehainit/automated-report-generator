"""Anomaly detection for metrics and time series."""

import numpy as np
import pandas as pd
from typing import Tuple

from app.models import MetricResult


class AnomalyDetector:
    """Detect anomalies in metrics and time series data."""

    def __init__(
        self,
        z_threshold: float = 2.5,
        percent_change_threshold: float = 30.0,
    ):
        """
        Initialize anomaly detector.

        Args:
            z_threshold: Z-score threshold for statistical anomaly
            percent_change_threshold: Percent change threshold for flagging
        """
        self.z_threshold = z_threshold
        self.percent_change_threshold = percent_change_threshold

    def check_metric_anomaly(self, metric: MetricResult) -> MetricResult:
        """Check if a metric value is anomalous."""
        is_anomaly = False
        anomaly_reason = None

        # Check percent change threshold
        if metric.change_percent is not None:
            if abs(metric.change_percent) > self.percent_change_threshold:
                is_anomaly = True
                direction = "increased" if metric.change_percent > 0 else "decreased"
                anomaly_reason = f"Value {direction} by {abs(metric.change_percent):.1f}% compared to previous period"

        # Update metric with anomaly info
        metric.is_anomaly = is_anomaly
        metric.anomaly_reason = anomaly_reason

        return metric

    def detect_time_series_anomalies(
        self,
        df: pd.DataFrame,
        value_column: str,
        date_column: str,
    ) -> pd.DataFrame:
        """
        Detect anomalies in time series data using multiple methods.

        Returns DataFrame with anomaly flags and scores.
        """
        df = df.copy()
        df[date_column] = pd.to_datetime(df[date_column])
        df = df.sort_values(date_column)

        values = df[value_column].values

        # Z-score method
        z_scores = self._calculate_z_scores(values)
        df["z_score"] = z_scores
        df["is_anomaly_zscore"] = np.abs(z_scores) > self.z_threshold

        # IQR method
        iqr_anomalies = self._detect_iqr_anomalies(values)
        df["is_anomaly_iqr"] = iqr_anomalies

        # Rolling mean deviation
        rolling_anomalies = self._detect_rolling_anomalies(values)
        df["is_anomaly_rolling"] = rolling_anomalies

        # Combined flag (anomaly if detected by any method)
        df["is_anomaly"] = (
            df["is_anomaly_zscore"] |
            df["is_anomaly_iqr"] |
            df["is_anomaly_rolling"]
        )

        return df

    def _calculate_z_scores(self, values: np.ndarray) -> np.ndarray:
        """Calculate Z-scores for values."""
        mean = np.mean(values)
        std = np.std(values)
        if std == 0:
            return np.zeros_like(values)
        return (values - mean) / std

    def _detect_iqr_anomalies(self, values: np.ndarray) -> np.ndarray:
        """Detect anomalies using IQR method."""
        q1 = np.percentile(values, 25)
        q3 = np.percentile(values, 75)
        iqr = q3 - q1

        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        return (values < lower_bound) | (values > upper_bound)

    def _detect_rolling_anomalies(
        self,
        values: np.ndarray,
        window: int = 7,
        threshold: float = 2.0
    ) -> np.ndarray:
        """Detect anomalies using rolling statistics."""
        if len(values) < window:
            return np.zeros(len(values), dtype=bool)

        series = pd.Series(values)
        rolling_mean = series.rolling(window=window, center=True).mean()
        rolling_std = series.rolling(window=window, center=True).std()

        # Fill NaN at edges
        rolling_mean = rolling_mean.fillna(series.mean())
        rolling_std = rolling_std.fillna(series.std())

        # Avoid division by zero
        rolling_std = rolling_std.replace(0, 1)

        deviation = np.abs(values - rolling_mean.values) / rolling_std.values
        return deviation > threshold

    def get_anomaly_summary(self, df: pd.DataFrame) -> dict:
        """Get summary of detected anomalies."""
        if "is_anomaly" not in df.columns:
            return {"total_anomalies": 0, "anomaly_rate": 0}

        total = len(df)
        anomalies = df["is_anomaly"].sum()

        return {
            "total_points": total,
            "total_anomalies": int(anomalies),
            "anomaly_rate": float(anomalies / total * 100) if total > 0 else 0,
            "anomaly_indices": df[df["is_anomaly"]].index.tolist(),
        }

    def explain_anomaly(
        self,
        value: float,
        historical_values: np.ndarray,
    ) -> str:
        """Generate explanation for why a value is anomalous."""
        mean = np.mean(historical_values)
        std = np.std(historical_values)
        z_score = (value - mean) / std if std > 0 else 0

        q1 = np.percentile(historical_values, 25)
        q3 = np.percentile(historical_values, 75)

        explanations = []

        if abs(z_score) > self.z_threshold:
            direction = "above" if z_score > 0 else "below"
            explanations.append(
                f"Value is {abs(z_score):.1f} standard deviations {direction} the mean"
            )

        if value < q1:
            explanations.append(f"Value is below the 25th percentile ({q1:.2f})")
        elif value > q3:
            explanations.append(f"Value is above the 75th percentile ({q3:.2f})")

        percent_diff = ((value - mean) / mean * 100) if mean != 0 else 0
        explanations.append(
            f"Value differs from historical average by {abs(percent_diff):.1f}%"
        )

        return "; ".join(explanations)
