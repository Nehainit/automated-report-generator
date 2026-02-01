"""Base connector interface."""

from abc import ABC, abstractmethod
from typing import Any
import pandas as pd

from app.models import DataSourceConfig


class BaseConnector(ABC):
    """Abstract base class for data source connectors."""

    def __init__(self, config: DataSourceConfig):
        self.config = config
        self._connection = None

    @abstractmethod
    def connect(self) -> None:
        """Establish connection to the data source."""
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """Close connection to the data source."""
        pass

    @abstractmethod
    def execute_query(self, query: str) -> pd.DataFrame:
        """Execute a query and return results as DataFrame."""
        pass

    @abstractmethod
    def get_schema(self) -> dict[str, Any]:
        """Get the schema of the data source."""
        pass

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()

    def test_connection(self) -> bool:
        """Test if connection can be established."""
        try:
            self.connect()
            self.disconnect()
            return True
        except Exception:
            return False
