"""Tests for report generation."""

import pytest
import pandas as pd
from pathlib import Path

from app.reports import ChartGenerator


class TestChartGenerator:
    """Tests for chart generation."""

    @pytest.fixture
    def chart_gen(self, tmp_path):
        """Create chart generator."""
        return ChartGenerator(output_dir=tmp_path)

    @pytest.fixture
    def sample_df(self):
        """Create sample DataFrame."""
        return pd.DataFrame({
            "date": pd.date_range("2026-01-01", periods=10),
            "sales": [100, 120, 115, 130, 125, 140, 135, 150, 145, 160],
            "category": ["A", "B", "A", "B", "A", "B", "A", "B", "A", "B"],
        })

    def test_create_line_chart(self, chart_gen, sample_df):
        """Test line chart creation."""
        chart = chart_gen.create_line_chart(
            sample_df,
            x_column="date",
            y_column="sales",
            title="Sales Over Time",
        )

        assert chart.chart_type == "line"
        assert chart.title == "Sales Over Time"
        assert Path(chart.file_path).exists()

    def test_create_bar_chart(self, chart_gen):
        """Test bar chart creation."""
        df = pd.DataFrame({
            "region": ["North", "South", "East", "West"],
            "revenue": [1000, 1500, 1200, 1800],
        })

        chart = chart_gen.create_bar_chart(
            df,
            x_column="region",
            y_column="revenue",
            title="Revenue by Region",
        )

        assert chart.chart_type == "bar"
        assert Path(chart.file_path).exists()

    def test_create_pie_chart(self, chart_gen):
        """Test pie chart creation."""
        df = pd.DataFrame({
            "product": ["Widget A", "Widget B", "Widget C"],
            "sales": [45, 30, 25],
        })

        chart = chart_gen.create_pie_chart(
            df,
            labels_column="product",
            values_column="sales",
            title="Sales Distribution",
        )

        assert chart.chart_type == "pie"
        assert "labels" in chart.data
        assert "values" in chart.data

    def test_create_metric_cards(self, chart_gen):
        """Test metric indicator cards."""
        metrics = [
            {"name": "Revenue", "value": 150000, "previous": 140000},
            {"name": "Orders", "value": 1250, "previous": 1100},
            {"name": "Customers", "value": 850, "previous": 800},
        ]

        chart = chart_gen.create_metric_cards(
            metrics,
            title="Key Metrics",
        )

        assert chart.chart_type == "indicators"
        assert len(chart.data["metrics"]) == 3
