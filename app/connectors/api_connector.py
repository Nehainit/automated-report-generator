"""REST API connector."""

from typing import Any
import pandas as pd
import httpx

from .base import BaseConnector
from app.models import DataSourceConfig


class APIConnector(BaseConnector):
    """Connector for REST APIs."""

    def __init__(self, config: DataSourceConfig):
        super().__init__(config)
        self._client: httpx.Client | None = None

    def connect(self) -> None:
        """Initialize HTTP client."""
        headers = self.config.api_headers or {}
        self._client = httpx.Client(
            headers=headers,
            timeout=30.0,
        )

    def disconnect(self) -> None:
        """Close HTTP client."""
        if self._client:
            self._client.close()
            self._client = None

    def execute_query(self, query: str) -> pd.DataFrame:
        """
        Execute API request and return data as DataFrame.

        Query format: "METHOD /endpoint" or just "/endpoint" for GET
        Examples:
            - "GET /api/sales"
            - "/api/users?limit=100"
            - "POST /api/report"
        """
        if not self._client:
            self.connect()

        if not self.config.api_url:
            raise ValueError("API URL is required")

        # Parse query
        parts = query.strip().split(" ", 1)
        if len(parts) == 2:
            method, endpoint = parts
        else:
            method = "GET"
            endpoint = parts[0]

        url = f"{self.config.api_url.rstrip('/')}/{endpoint.lstrip('/')}"

        # Make request
        response = self._client.request(method, url)
        response.raise_for_status()

        data = response.json()

        # Handle different response formats
        if isinstance(data, list):
            return pd.DataFrame(data)
        elif isinstance(data, dict):
            # Check for common patterns
            if "data" in data:
                return pd.DataFrame(data["data"])
            elif "results" in data:
                return pd.DataFrame(data["results"])
            elif "items" in data:
                return pd.DataFrame(data["items"])
            else:
                return pd.DataFrame([data])
        else:
            raise ValueError(f"Unexpected API response type: {type(data)}")

    def get_schema(self) -> dict[str, Any]:
        """Get API schema (sample response structure)."""
        return {
            "api_url": self.config.api_url,
            "headers": list(self.config.api_headers.keys()) if self.config.api_headers else [],
            "note": "Schema depends on API endpoint",
        }

    def fetch_json(self, endpoint: str, method: str = "GET", **kwargs) -> dict:
        """Fetch raw JSON from API."""
        if not self._client:
            self.connect()

        url = f"{self.config.api_url.rstrip('/')}/{endpoint.lstrip('/')}"
        response = self._client.request(method, url, **kwargs)
        response.raise_for_status()
        return response.json()
