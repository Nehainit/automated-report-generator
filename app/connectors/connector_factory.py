"""Factory for creating data source connectors."""

from app.models import DataSourceConfig, DataSourceType
from .base import BaseConnector
from .database import DatabaseConnector
from .csv_connector import CSVConnector
from .google_sheets import GoogleSheetsConnector
from .api_connector import APIConnector


class ConnectorFactory:
    """Factory class for creating appropriate connectors."""

    _connectors = {
        DataSourceType.POSTGRESQL: DatabaseConnector,
        DataSourceType.MYSQL: DatabaseConnector,
        DataSourceType.SQLITE: DatabaseConnector,
        DataSourceType.CSV: CSVConnector,
        DataSourceType.GOOGLE_SHEETS: GoogleSheetsConnector,
        DataSourceType.REST_API: APIConnector,
    }

    @classmethod
    def create(cls, config: DataSourceConfig) -> BaseConnector:
        """
        Create a connector based on the data source type.

        Args:
            config: Data source configuration

        Returns:
            Appropriate connector instance

        Raises:
            ValueError: If data source type is not supported
        """
        connector_class = cls._connectors.get(config.type)

        if not connector_class:
            raise ValueError(f"Unsupported data source type: {config.type}")

        return connector_class(config)

    @classmethod
    def supported_types(cls) -> list[DataSourceType]:
        """Get list of supported data source types."""
        return list(cls._connectors.keys())
