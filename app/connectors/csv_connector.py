"""CSV file connector."""

from pathlib import Path
from typing import Any
import pandas as pd

from .base import BaseConnector
from app.models import DataSourceConfig


class CSVConnector(BaseConnector):
    """Connector for CSV files."""

    def __init__(self, config: DataSourceConfig):
        super().__init__(config)
        self._dataframe: pd.DataFrame | None = None

    def connect(self) -> None:
        """Load CSV file into memory."""
        if not self.config.file_path:
            raise ValueError("File path is required for CSV connector")

        file_path = Path(self.config.file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"CSV file not found: {file_path}")

        self._dataframe = pd.read_csv(file_path)

    def disconnect(self) -> None:
        """Clear DataFrame from memory."""
        self._dataframe = None

    def execute_query(self, query: str) -> pd.DataFrame:
        """
        Execute a pandas query on the DataFrame.

        Supports:
        - "*" to return all data
        - Column selection: "column1, column2"
        - Filtering with pandas query syntax
        """
        if self._dataframe is None:
            self.connect()

        if query.strip() == "*":
            return self._dataframe.copy()

        # Check if it's a column selection
        if "," in query and not any(op in query for op in ["==", ">", "<", "!="]):
            columns = [col.strip() for col in query.split(",")]
            return self._dataframe[columns].copy()

        # Otherwise treat as pandas query
        try:
            return self._dataframe.query(query).copy()
        except Exception:
            # If query fails, return filtered DataFrame
            return self._dataframe.copy()

    def get_schema(self) -> dict[str, Any]:
        """Get CSV schema (column names and types)."""
        if self._dataframe is None:
            self.connect()

        schema = {
            "columns": [],
            "row_count": len(self._dataframe),
        }

        for col in self._dataframe.columns:
            schema["columns"].append({
                "name": col,
                "type": str(self._dataframe[col].dtype),
                "null_count": int(self._dataframe[col].isnull().sum()),
                "sample_values": self._dataframe[col].head(3).tolist(),
            })

        return schema

    def get_dataframe(self) -> pd.DataFrame:
        """Get the full DataFrame."""
        if self._dataframe is None:
            self.connect()
        return self._dataframe.copy()

    def filter_by_date_range(
        self,
        date_column: str,
        start_date: str,
        end_date: str
    ) -> pd.DataFrame:
        """Filter DataFrame by date range."""
        if self._dataframe is None:
            self.connect()

        df = self._dataframe.copy()
        df[date_column] = pd.to_datetime(df[date_column])
        mask = (df[date_column] >= start_date) & (df[date_column] <= end_date)
        return df[mask]
