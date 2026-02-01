"""Pydantic models for the report generator."""

from datetime import datetime
from typing import Optional, Any
from enum import Enum
from pydantic import BaseModel, Field


class DataSourceType(str, Enum):
    """Supported data source types."""
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    SQLITE = "sqlite"
    CSV = "csv"
    GOOGLE_SHEETS = "google_sheets"
    REST_API = "rest_api"


class DeliveryMethod(str, Enum):
    """Report delivery methods."""
    EMAIL = "email"
    SLACK = "slack"
    DOWNLOAD = "download"


class ReportFormat(str, Enum):
    """Output report formats."""
    PDF = "pdf"
    HTML = "html"
    MARKDOWN = "markdown"


class ScheduleFrequency(str, Enum):
    """Report schedule frequency."""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    MANUAL = "manual"


class DataSourceConfig(BaseModel):
    """Configuration for a data source."""
    name: str
    type: DataSourceType
    connection_string: Optional[str] = None
    file_path: Optional[str] = None
    spreadsheet_id: Optional[str] = None
    sheet_name: Optional[str] = None
    api_url: Optional[str] = None
    api_headers: Optional[dict[str, str]] = None
    query: Optional[str] = None


class MetricConfig(BaseModel):
    """Configuration for a metric to track."""
    name: str
    description: str
    query: str  # SQL query or data path
    aggregation: str = "sum"  # sum, avg, count, min, max
    format: str = "number"  # number, currency, percentage
    compare_to_previous: bool = True


class ReportConfig(BaseModel):
    """Configuration for a report."""
    name: str
    description: str
    data_sources: list[DataSourceConfig]
    metrics: list[MetricConfig]
    time_range_days: int = 7
    compare_previous_period: bool = True
    include_charts: bool = True
    include_ai_insights: bool = True
    format: ReportFormat = ReportFormat.PDF
    delivery: DeliveryMethod = DeliveryMethod.DOWNLOAD
    recipients: list[str] = Field(default_factory=list)
    schedule: ScheduleFrequency = ScheduleFrequency.MANUAL


class MetricResult(BaseModel):
    """Result of a metric calculation."""
    name: str
    description: str
    current_value: float
    previous_value: Optional[float] = None
    change_percent: Optional[float] = None
    trend: Optional[str] = None  # "up", "down", "stable"
    is_anomaly: bool = False
    anomaly_reason: Optional[str] = None


class ChartData(BaseModel):
    """Data for chart generation."""
    chart_type: str  # "line", "bar", "pie", "area"
    title: str
    x_label: str
    y_label: str
    data: dict[str, Any]
    file_path: Optional[str] = None


class AIInsight(BaseModel):
    """AI-generated insight."""
    category: str  # "summary", "trend", "anomaly", "recommendation"
    title: str
    content: str
    priority: str = "medium"  # "high", "medium", "low"


class ReportData(BaseModel):
    """Complete data for report generation."""
    config: ReportConfig
    generated_at: datetime = Field(default_factory=datetime.now)
    period_start: datetime
    period_end: datetime
    metrics: list[MetricResult]
    charts: list[ChartData] = Field(default_factory=list)
    insights: list[AIInsight] = Field(default_factory=list)
    executive_summary: Optional[str] = None
    raw_data: Optional[dict[str, Any]] = None


class GeneratedReport(BaseModel):
    """Generated report output."""
    report_id: str
    name: str
    generated_at: datetime
    format: ReportFormat
    file_path: str
    file_size_bytes: int
    delivery_status: Optional[str] = None
