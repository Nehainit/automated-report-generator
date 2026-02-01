"""FastAPI routes for the report generator."""

from pathlib import Path
from typing import Any
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.models import (
    ReportConfig,
    DataSourceConfig,
    MetricConfig,
    GeneratedReport,
    DataSourceType,
    ReportFormat,
    DeliveryMethod,
    ScheduleFrequency,
)
from app.reports import ReportBuilder
from app.delivery import DeliveryManager
from app.connectors import ConnectorFactory

router = APIRouter(prefix="/api/v1", tags=["reports"])


class ReportRequest(BaseModel):
    """Request model for creating a report."""
    name: str
    description: str = ""
    data_sources: list[DataSourceConfig]
    metrics: list[MetricConfig]
    time_range_days: int = 7
    include_charts: bool = True
    include_ai_insights: bool = True
    format: ReportFormat = ReportFormat.PDF
    delivery: DeliveryMethod = DeliveryMethod.DOWNLOAD
    recipients: list[str] = []


class TestConnectionRequest(BaseModel):
    """Request model for testing a data source connection."""
    type: DataSourceType
    connection_string: str | None = None
    file_path: str | None = None
    spreadsheet_id: str | None = None


# In-memory storage for demo (use database in production)
_reports: dict[str, GeneratedReport] = {}


@router.post("/reports", response_model=GeneratedReport)
async def create_report(
    request: ReportRequest,
    background_tasks: BackgroundTasks,
) -> GeneratedReport:
    """
    Create a new report.

    This endpoint generates a report based on the provided configuration.
    The report is generated synchronously and returned.
    """
    config = ReportConfig(
        name=request.name,
        description=request.description,
        data_sources=request.data_sources,
        metrics=request.metrics,
        time_range_days=request.time_range_days,
        include_charts=request.include_charts,
        include_ai_insights=request.include_ai_insights,
        format=request.format,
        delivery=request.delivery,
        recipients=request.recipients,
    )

    try:
        builder = ReportBuilder(config)
        report = builder.build()

        # Store report
        _reports[report.report_id] = report

        # Handle delivery in background if needed
        if config.delivery != DeliveryMethod.DOWNLOAD:
            delivery_manager = DeliveryManager()
            background_tasks.add_task(
                delivery_manager.deliver_report,
                report,
                config,
            )

        return report

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reports", response_model=list[GeneratedReport])
async def list_reports() -> list[GeneratedReport]:
    """List all generated reports."""
    return list(_reports.values())


@router.get("/reports/{report_id}", response_model=GeneratedReport)
async def get_report(report_id: str) -> GeneratedReport:
    """Get a specific report by ID."""
    if report_id not in _reports:
        raise HTTPException(status_code=404, detail="Report not found")
    return _reports[report_id]


@router.get("/reports/{report_id}/download")
async def download_report(report_id: str) -> FileResponse:
    """Download a generated report file."""
    if report_id not in _reports:
        raise HTTPException(status_code=404, detail="Report not found")

    report = _reports[report_id]
    file_path = Path(report.file_path)

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Report file not found")

    return FileResponse(
        path=file_path,
        filename=file_path.name,
        media_type="application/octet-stream",
    )


@router.delete("/reports/{report_id}")
async def delete_report(report_id: str) -> dict[str, str]:
    """Delete a report."""
    if report_id not in _reports:
        raise HTTPException(status_code=404, detail="Report not found")

    report = _reports.pop(report_id)

    # Delete file if exists
    file_path = Path(report.file_path)
    if file_path.exists():
        file_path.unlink()

    return {"status": "deleted", "report_id": report_id}


@router.post("/test-connection")
async def test_connection(request: TestConnectionRequest) -> dict[str, Any]:
    """Test a data source connection."""
    config = DataSourceConfig(
        name="test",
        type=request.type,
        connection_string=request.connection_string,
        file_path=request.file_path,
        spreadsheet_id=request.spreadsheet_id,
    )

    try:
        connector = ConnectorFactory.create(config)
        success = connector.test_connection()

        if success:
            # Get schema info
            with connector:
                schema = connector.get_schema()
            return {
                "status": "connected",
                "schema": schema,
            }
        else:
            return {"status": "failed", "error": "Connection test failed"}

    except Exception as e:
        return {"status": "failed", "error": str(e)}


@router.get("/data-source-types")
async def get_data_source_types() -> list[str]:
    """Get list of supported data source types."""
    return [t.value for t in DataSourceType]


@router.get("/report-formats")
async def get_report_formats() -> list[str]:
    """Get list of supported report formats."""
    return [f.value for f in ReportFormat]


@router.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy", "service": "report-generator"}
