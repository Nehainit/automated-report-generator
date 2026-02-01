"""Tests for data source connectors."""

import pytest
import pandas as pd
from pathlib import Path

from app.models import DataSourceConfig, DataSourceType
from app.connectors import (
    CSVConnector,
    ConnectorFactory,
)


class TestCSVConnector:
    """Tests for CSV connector."""

    @pytest.fixture
    def sample_csv(self, tmp_path):
        """Create a sample CSV file."""
        csv_path = tmp_path / "test_data.csv"
        csv_path.write_text(
            "date,product,sales,quantity\n"
            "2026-01-01,Widget A,100.50,10\n"
            "2026-01-02,Widget B,200.75,20\n"
            "2026-01-03,Widget A,150.25,15\n"
        )
        return csv_path

    def test_connect_and_read(self, sample_csv):
        """Test connecting and reading CSV data."""
        config = DataSourceConfig(
            name="test",
            type=DataSourceType.CSV,
            file_path=str(sample_csv),
        )

        connector = CSVConnector(config)
        with connector:
            df = connector.execute_query("*")

        assert len(df) == 3
        assert "date" in df.columns
        assert "sales" in df.columns

    def test_get_schema(self, sample_csv):
        """Test getting CSV schema."""
        config = DataSourceConfig(
            name="test",
            type=DataSourceType.CSV,
            file_path=str(sample_csv),
        )

        connector = CSVConnector(config)
        with connector:
            schema = connector.get_schema()

        assert schema["row_count"] == 3
        assert len(schema["columns"]) == 4

    def test_column_selection(self, sample_csv):
        """Test selecting specific columns."""
        config = DataSourceConfig(
            name="test",
            type=DataSourceType.CSV,
            file_path=str(sample_csv),
        )

        connector = CSVConnector(config)
        with connector:
            df = connector.execute_query("product, sales")

        assert len(df.columns) == 2
        assert "product" in df.columns
        assert "sales" in df.columns


class TestConnectorFactory:
    """Tests for connector factory."""

    def test_create_csv_connector(self, tmp_path):
        """Test creating CSV connector via factory."""
        csv_path = tmp_path / "test.csv"
        csv_path.write_text("col1,col2\n1,2\n")

        config = DataSourceConfig(
            name="test",
            type=DataSourceType.CSV,
            file_path=str(csv_path),
        )

        connector = ConnectorFactory.create(config)
        assert isinstance(connector, CSVConnector)

    def test_supported_types(self):
        """Test getting supported types."""
        types = ConnectorFactory.supported_types()
        assert DataSourceType.CSV in types
        assert DataSourceType.POSTGRESQL in types

    def test_unsupported_type(self):
        """Test handling unsupported type."""
        config = DataSourceConfig(
            name="test",
            type="unsupported",  # type: ignore
        )

        with pytest.raises(ValueError):
            ConnectorFactory.create(config)
