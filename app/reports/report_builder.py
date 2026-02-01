"""Main report builder that orchestrates the entire report generation process."""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
import uuid

from app.models import (
    ReportConfig,
    ReportData,
    ReportFormat,
    GeneratedReport,
    ChartData,
)
from app.config import get_settings
from app.analysis import DataProcessor, LLMAnalyzer, AnomalyDetector
from .chart_generator import ChartGenerator
from .html_generator import HTMLReportGenerator
from .pdf_generator import PDFReportGenerator


class ReportBuilder:
    """
    Main class for building reports.

    Orchestrates data fetching, analysis, chart generation,
    and report rendering.
    """

    def __init__(self, config: ReportConfig):
        self.config = config
        self.settings = get_settings()

        # Initialize components
        self.data_processor = DataProcessor(config)
        self.chart_generator = ChartGenerator()
        self.anomaly_detector = AnomalyDetector()

        # LLM analyzer (only if AI insights enabled)
        self.llm_analyzer = LLMAnalyzer() if config.include_ai_insights else None

        # Report generators
        self.html_generator = HTMLReportGenerator()
        self.pdf_generator = PDFReportGenerator()

    def build(self) -> GeneratedReport:
        """
        Build the complete report.

        Returns:
            GeneratedReport with file path and metadata
        """
        # Calculate period
        period_end = datetime.now()
        period_start = period_end - timedelta(days=self.config.time_range_days)

        # Fetch and process data
        raw_data = self.data_processor.fetch_all_data()

        # Calculate metrics
        metrics = self.data_processor.calculate_all_metrics()

        # Check for anomalies
        for metric in metrics:
            self.anomaly_detector.check_metric_anomaly(metric)

        # Generate charts
        charts = []
        if self.config.include_charts:
            charts = self._generate_charts(raw_data)

        # Generate AI insights
        executive_summary = None
        insights = []

        if self.llm_analyzer and self.config.include_ai_insights:
            # Get summary statistics for context
            combined_data = {}
            for name, df in raw_data.items():
                combined_data[name] = self.data_processor.get_summary_statistics(df)

            # Generate executive summary
            executive_summary = self.llm_analyzer.generate_executive_summary(
                metrics=metrics,
                report_name=self.config.name,
                period_description=f"{period_start.strftime('%b %d')} - {period_end.strftime('%b %d, %Y')}",
            )

            # Generate insights
            insights = self.llm_analyzer.generate_insights(
                metrics=metrics,
                raw_data_summary=combined_data,
            )

            # Analyze anomalies
            anomaly_insights = self.llm_analyzer.analyze_anomalies(metrics)
            insights.extend(anomaly_insights)

        # Build report data
        report_data = ReportData(
            config=self.config,
            period_start=period_start,
            period_end=period_end,
            metrics=metrics,
            charts=charts,
            insights=insights,
            executive_summary=executive_summary,
            raw_data={name: df.to_dict() for name, df in raw_data.items()},
        )

        # Generate report file
        output_path = self._generate_report_file(report_data)

        # Create result
        return GeneratedReport(
            report_id=str(uuid.uuid4()),
            name=self.config.name,
            generated_at=datetime.now(),
            format=self.config.format,
            file_path=str(output_path),
            file_size_bytes=output_path.stat().st_size,
        )

    def _generate_charts(self, raw_data: dict[str, Any]) -> list[ChartData]:
        """Generate charts from raw data."""
        charts = []

        for name, df in raw_data.items():
            # Detect date column
            date_cols = [col for col in df.columns if "date" in col.lower()]
            numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()

            if date_cols and numeric_cols:
                date_col = date_cols[0]
                value_col = numeric_cols[0]

                # Time series chart
                time_series = self.data_processor.get_time_series(
                    df, date_col, value_col
                )
                chart = self.chart_generator.create_line_chart(
                    time_series,
                    x_column="date",
                    y_column="value",
                    title=f"{value_col} Over Time",
                    filename=f"timeseries_{name}_{value_col}",
                )
                charts.append(chart)

            # Category breakdown if categorical columns exist
            cat_cols = df.select_dtypes(include=["object", "category"]).columns
            if len(cat_cols) > 0 and len(numeric_cols) > 0:
                cat_col = cat_cols[0]
                val_col = numeric_cols[0]

                breakdown = self.data_processor.get_breakdown(df, cat_col, val_col)
                chart = self.chart_generator.create_bar_chart(
                    breakdown,
                    x_column=cat_col,
                    y_column=val_col,
                    title=f"{val_col} by {cat_col}",
                    filename=f"breakdown_{name}_{val_col}",
                )
                charts.append(chart)

        return charts

    def _generate_report_file(self, report_data: ReportData) -> Path:
        """Generate the report file in the configured format."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = self.config.name.lower().replace(" ", "_")

        if self.config.format == ReportFormat.PDF:
            output_path = self.settings.reports_path / f"{safe_name}_{timestamp}.pdf"
            return self.pdf_generator.generate(report_data, output_path)

        elif self.config.format == ReportFormat.HTML:
            output_path = self.settings.reports_path / f"{safe_name}_{timestamp}.html"
            return self.html_generator.generate(report_data, output_path)

        else:  # Markdown
            output_path = self.settings.reports_path / f"{safe_name}_{timestamp}.md"
            return self._generate_markdown(report_data, output_path)

    def _generate_markdown(self, report_data: ReportData, output_path: Path) -> Path:
        """Generate markdown report."""
        lines = [
            f"# {report_data.config.name}",
            "",
            f"**Period:** {report_data.period_start.strftime('%Y-%m-%d')} to {report_data.period_end.strftime('%Y-%m-%d')}",
            f"**Generated:** {report_data.generated_at.strftime('%Y-%m-%d %H:%M:%S')}",
            "",
        ]

        if report_data.executive_summary:
            lines.extend([
                "## Executive Summary",
                "",
                report_data.executive_summary,
                "",
            ])

        lines.extend([
            "## Key Metrics",
            "",
            "| Metric | Current | Previous | Change |",
            "|--------|---------|----------|--------|",
        ])

        for m in report_data.metrics:
            prev = f"{m.previous_value:,.0f}" if m.previous_value else "N/A"
            change = f"{m.change_percent:+.1f}%" if m.change_percent else "N/A"
            lines.append(f"| {m.name} | {m.current_value:,.0f} | {prev} | {change} |")

        if report_data.insights:
            lines.extend(["", "## AI Insights", ""])
            for insight in report_data.insights:
                lines.extend([
                    f"### {insight.title}",
                    f"*Category: {insight.category} | Priority: {insight.priority}*",
                    "",
                    insight.content,
                    "",
                ])

        output_path.write_text("\n".join(lines))
        return output_path
