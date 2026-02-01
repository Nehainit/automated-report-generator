"""Database connector for SQL databases."""

from typing import Any
import pandas as pd
from sqlalchemy import create_engine, text, inspect

from .base import BaseConnector
from app.models import DataSourceConfig


class DatabaseConnector(BaseConnector):
    """Connector for SQL databases (PostgreSQL, MySQL, SQLite)."""

    def __init__(self, config: DataSourceConfig):
        super().__init__(config)
        self._engine = None

    def connect(self) -> None:
        """Create database engine and connection."""
        if not self.config.connection_string:
            raise ValueError("Connection string is required for database connector")
        self._engine = create_engine(self.config.connection_string)
        self._connection = self._engine.connect()

    def disconnect(self) -> None:
        """Close database connection."""
        if self._connection:
            self._connection.close()
        if self._engine:
            self._engine.dispose()

    def execute_query(self, query: str) -> pd.DataFrame:
        """Execute SQL query and return results as DataFrame."""
        if not self._connection:
            self.connect()
        return pd.read_sql(text(query), self._connection)

    def get_schema(self) -> dict[str, Any]:
        """Get database schema information."""
        if not self._engine:
            self.connect()

        inspector = inspect(self._engine)
        schema = {}

        for table_name in inspector.get_table_names():
            columns = []
            for column in inspector.get_columns(table_name):
                columns.append({
                    "name": column["name"],
                    "type": str(column["type"]),
                    "nullable": column.get("nullable", True),
                })
            schema[table_name] = columns

        return schema

    def get_tables(self) -> list[str]:
        """Get list of table names."""
        if not self._engine:
            self.connect()
        inspector = inspect(self._engine)
        return inspector.get_table_names()

    def get_row_count(self, table_name: str) -> int:
        """Get row count for a table."""
        df = self.execute_query(f"SELECT COUNT(*) as count FROM {table_name}")
        return int(df["count"].iloc[0])
