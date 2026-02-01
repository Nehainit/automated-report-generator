"""Tests for analysis modules."""

import pytest
import pandas as pd
import numpy as np

from app.models import MetricResult
from app.analysis import AnomalyDetector


class TestAnomalyDetector:
    """Tests for anomaly detection."""

    @pytest.fixture
    def detector(self):
        """Create anomaly detector."""
        return AnomalyDetector(
            z_threshold=2.5,
            percent_change_threshold=30.0,
        )

    def test_check_metric_anomaly_large_increase(self, detector):
        """Test detecting large increase anomaly."""
        metric = MetricResult(
            name="Revenue",
            description="Total revenue",
            current_value=1500,
            previous_value=1000,
            change_percent=50.0,
            trend="up",
        )

        result = detector.check_metric_anomaly(metric)
        assert result.is_anomaly is True
        assert "increased" in result.anomaly_reason

    def test_check_metric_anomaly_large_decrease(self, detector):
        """Test detecting large decrease anomaly."""
        metric = MetricResult(
            name="Revenue",
            description="Total revenue",
            current_value=500,
            previous_value=1000,
            change_percent=-50.0,
            trend="down",
        )

        result = detector.check_metric_anomaly(metric)
        assert result.is_anomaly is True
        assert "decreased" in result.anomaly_reason

    def test_check_metric_normal(self, detector):
        """Test normal metric is not flagged."""
        metric = MetricResult(
            name="Revenue",
            description="Total revenue",
            current_value=1100,
            previous_value=1000,
            change_percent=10.0,
            trend="up",
        )

        result = detector.check_metric_anomaly(metric)
        assert result.is_anomaly is False

    def test_time_series_anomaly_detection(self, detector):
        """Test detecting anomalies in time series."""
        # Create data with one anomaly
        dates = pd.date_range("2026-01-01", periods=30)
        values = [100 + np.random.normal(0, 5) for _ in range(29)]
        values.append(200)  # Anomaly

        df = pd.DataFrame({
            "date": dates,
            "value": values,
        })

        result = detector.detect_time_series_anomalies(df, "value", "date")

        assert "is_anomaly" in result.columns
        # The last value should be detected as anomaly
        assert result.iloc[-1]["is_anomaly"] is True

    def test_anomaly_summary(self, detector):
        """Test anomaly summary generation."""
        df = pd.DataFrame({
            "is_anomaly": [False, False, True, False, True],
        })

        summary = detector.get_anomaly_summary(df)

        assert summary["total_points"] == 5
        assert summary["total_anomalies"] == 2
        assert summary["anomaly_rate"] == 40.0

    def test_explain_anomaly(self, detector):
        """Test anomaly explanation."""
        historical = np.array([100, 102, 98, 101, 99, 103, 97])
        anomalous_value = 150

        explanation = detector.explain_anomaly(anomalous_value, historical)

        assert "standard deviations" in explanation
        assert "differs from historical" in explanation
