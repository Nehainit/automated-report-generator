"""Data processing and metric calculation."""

from datetime import datetime, timedelta
from typing import Any
import pandas as pd
import numpy as np

from app.models import (
    ReportConfig,
    MetricConfig,
    MetricResult,
    DataSourceConfig,
)
from app.connectors import ConnectorFactory


class DataProcessor:
    """Process data from various sources and calculate metrics."""

    def __init__(self, config: ReportConfig):
        self.config = config
        self._raw_data: dict[str, pd.DataFrame] = {}

    def fetch_all_data(self) -> dict[str, pd.DataFrame]:
        """Fetch data from all configured data sources."""
        for source in self.config.data_sources:
            connector = ConnectorFactory.create(source)
            with connector:
                if source.query:
                    self._raw_data[source.name] = connector.execute_query(source.query)
                else:
                    self._raw_data[source.name] = connector.execute_query("*")

        return self._raw_data

    def calculate_metric(
        self,
        metric: MetricConfig,
        df: pd.DataFrame,
        date_column: str | None = None,
    ) -> MetricResult:
        """Calculate a single metric from data."""
        # Apply aggregation
        if metric.aggregation == "sum":
            current_value = float(df.eval(metric.query).sum())
        elif metric.aggregation == "avg":
            current_value = float(df.eval(metric.query).mean())
        elif metric.aggregation == "count":
            current_value = float(len(df.query(metric.query)) if metric.query != "*" else len(df))
        elif metric.aggregation == "min":
            current_value = float(df.eval(metric.query).min())
        elif metric.aggregation == "max":
            current_value = float(df.eval(metric.query).max())
        else:
            current_value = float(df.eval(metric.query).sum())

        # Calculate previous period value if date column is available
        previous_value = None
        change_percent = None
        trend = None

        if metric.compare_to_previous and date_column and date_column in df.columns:
            previous_value = self._calculate_previous_period(
                df, metric, date_column
            )
            if previous_value and previous_value != 0:
                change_percent = ((current_value - previous_value) / previous_value) * 100
                if change_percent > 5:
                    trend = "up"
                elif change_percent < -5:
                    trend = "down"
                else:
                    trend = "stable"

        return MetricResult(
            name=metric.name,
            description=metric.description,
            current_value=current_value,
            previous_value=previous_value,
            change_percent=change_percent,
            trend=trend,
        )

    def _calculate_previous_period(
        self,
        df: pd.DataFrame,
        metric: MetricConfig,
        date_column: str,
    ) -> float | None:
        """Calculate metric for previous period."""
        try:
            df = df.copy()
            df[date_column] = pd.to_datetime(df[date_column])

            # Determine period boundaries
            end_date = df[date_column].max()
            period_days = self.config.time_range_days

            prev_end = end_date - timedelta(days=period_days)
            prev_start = prev_end - timedelta(days=period_days)

            # Filter to previous period
            mask = (df[date_column] >= prev_start) & (df[date_column] < prev_end)
            prev_df = df[mask]

            if prev_df.empty:
                return None

            if metric.aggregation == "sum":
                return float(prev_df.eval(metric.query).sum())
            elif metric.aggregation == "avg":
                return float(prev_df.eval(metric.query).mean())
            elif metric.aggregation == "count":
                return float(len(prev_df))
            else:
                return float(prev_df.eval(metric.query).sum())

        except Exception:
            return None

    def calculate_all_metrics(
        self,
        date_column: str | None = None
    ) -> list[MetricResult]:
        """Calculate all configured metrics."""
        if not self._raw_data:
            self.fetch_all_data()

        results = []
        # Combine all data sources
        combined_df = pd.concat(list(self._raw_data.values()), ignore_index=True)

        for metric in self.config.metrics:
            result = self.calculate_metric(metric, combined_df, date_column)
            results.append(result)

        return results

    def get_time_series(
        self,
        df: pd.DataFrame,
        date_column: str,
        value_column: str,
        freq: str = "D"
    ) -> pd.DataFrame:
        """Get time series data for charting."""
        df = df.copy()
        df[date_column] = pd.to_datetime(df[date_column])
        df = df.set_index(date_column)

        # Resample to desired frequency
        time_series = df[value_column].resample(freq).sum().reset_index()
        time_series.columns = ["date", "value"]

        return time_series

    def get_breakdown(
        self,
        df: pd.DataFrame,
        group_column: str,
        value_column: str,
        top_n: int = 10
    ) -> pd.DataFrame:
        """Get breakdown by category."""
        breakdown = df.groupby(group_column)[value_column].sum()
        breakdown = breakdown.sort_values(ascending=False).head(top_n)
        return breakdown.reset_index()

    def get_summary_statistics(self, df: pd.DataFrame) -> dict[str, Any]:
        """Get summary statistics for numeric columns."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        stats = {}

        for col in numeric_cols:
            stats[col] = {
                "mean": float(df[col].mean()),
                "median": float(df[col].median()),
                "std": float(df[col].std()),
                "min": float(df[col].min()),
                "max": float(df[col].max()),
                "sum": float(df[col].sum()),
            }

        return stats
