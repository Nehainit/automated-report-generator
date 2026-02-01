"""Streamlit UI for the Automated Report Generator."""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
import json

# Add app to path
import sys
sys.path.insert(0, str(Path(__file__).parent))

from app.models import (
    ReportConfig,
    DataSourceConfig,
    MetricConfig,
    DataSourceType,
    ReportFormat,
    DeliveryMethod,
)
from app.reports import ReportBuilder
from app.connectors import ConnectorFactory

# Page config
st.set_page_config(
    page_title="Automated Report Generator",
    page_icon="📊",
    layout="wide",
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 1rem;
    }
    .metric-card {
        background: #f8f9ff;
        border-radius: 10px;
        padding: 20px;
        text-align: center;
    }
    .success-box {
        background: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 5px;
        padding: 15px;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)


def main():
    """Main Streamlit application."""

    # Header
    st.markdown('<p class="main-header">📊 Automated Report Generator</p>', unsafe_allow_html=True)
    st.markdown("Generate AI-powered business reports from your data sources")

    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")

        # Data Source Selection
        st.subheader("1. Data Source")
        source_type = st.selectbox(
            "Select data source type",
            options=["CSV File", "PostgreSQL", "Google Sheets", "REST API"],
        )

        data_source_config = None

        if source_type == "CSV File":
            uploaded_file = st.file_uploader("Upload CSV file", type=["csv"])
            if uploaded_file:
                # Save temporarily
                temp_path = Path("./sample_data/uploaded.csv")
                temp_path.parent.mkdir(exist_ok=True)
                temp_path.write_bytes(uploaded_file.getvalue())

                data_source_config = DataSourceConfig(
                    name="uploaded_data",
                    type=DataSourceType.CSV,
                    file_path=str(temp_path),
                )
                st.success("✅ File uploaded!")

            # Option to use sample data
            use_sample = st.checkbox("Use sample sales data", value=True)
            if use_sample:
                data_source_config = DataSourceConfig(
                    name="sample_sales",
                    type=DataSourceType.CSV,
                    file_path="./sample_data/sales_data.csv",
                )

        elif source_type == "PostgreSQL":
            db_url = st.text_input(
                "Database URL",
                placeholder="postgresql://user:pass@host:5432/db",
            )
            if db_url:
                data_source_config = DataSourceConfig(
                    name="database",
                    type=DataSourceType.POSTGRESQL,
                    connection_string=db_url,
                )

        elif source_type == "Google Sheets":
            sheet_id = st.text_input("Spreadsheet ID")
            sheet_name = st.text_input("Sheet Name", value="Sheet1")
            if sheet_id:
                data_source_config = DataSourceConfig(
                    name="google_sheet",
                    type=DataSourceType.GOOGLE_SHEETS,
                    spreadsheet_id=sheet_id,
                    sheet_name=sheet_name,
                )

        else:  # REST API
            api_url = st.text_input("API Base URL")
            if api_url:
                data_source_config = DataSourceConfig(
                    name="api_data",
                    type=DataSourceType.REST_API,
                    api_url=api_url,
                )

        st.divider()

        # Report Settings
        st.subheader("2. Report Settings")

        report_name = st.text_input("Report Name", value="Weekly Sales Report")
        time_range = st.slider("Time Range (days)", 1, 90, 7)
        report_format = st.selectbox("Output Format", ["PDF", "HTML", "Markdown"])

        include_charts = st.checkbox("Include Charts", value=True)
        include_ai = st.checkbox("Include AI Insights", value=True)

        st.divider()

        # Generate button
        generate_clicked = st.button("🚀 Generate Report", type="primary", use_container_width=True)

    # Main content
    tabs = st.tabs(["📊 Preview Data", "📈 Report Preview", "📋 History"])

    with tabs[0]:  # Data Preview
        st.subheader("Data Preview")

        if data_source_config:
            try:
                connector = ConnectorFactory.create(data_source_config)
                with connector:
                    df = connector.execute_query("*")

                st.dataframe(df.head(100), use_container_width=True)

                # Show data stats
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Rows", len(df))
                with col2:
                    st.metric("Columns", len(df.columns))
                with col3:
                    numeric_cols = df.select_dtypes(include=["number"]).columns
                    st.metric("Numeric Columns", len(numeric_cols))
                with col4:
                    st.metric("Date Columns", len([c for c in df.columns if "date" in c.lower()]))

                # Column info
                with st.expander("Column Details"):
                    for col in df.columns:
                        st.write(f"**{col}**: {df[col].dtype}")

            except Exception as e:
                st.error(f"Error loading data: {e}")
        else:
            st.info("👈 Configure a data source in the sidebar to preview data")

    with tabs[1]:  # Report Preview
        st.subheader("Report Preview")

        if generate_clicked and data_source_config:
            with st.spinner("Generating report..."):
                try:
                    # Build metrics based on data
                    connector = ConnectorFactory.create(data_source_config)
                    with connector:
                        df = connector.execute_query("*")

                    # Auto-detect metrics
                    metrics = []
                    numeric_cols = df.select_dtypes(include=["number"]).columns

                    for col in numeric_cols[:5]:  # Limit to 5 metrics
                        metrics.append(MetricConfig(
                            name=col.replace("_", " ").title(),
                            description=f"Total {col}",
                            query=col,
                            aggregation="sum",
                        ))

                    # Create report config
                    config = ReportConfig(
                        name=report_name,
                        description=f"Automated report for {data_source_config.name}",
                        data_sources=[data_source_config],
                        metrics=metrics,
                        time_range_days=time_range,
                        include_charts=include_charts,
                        include_ai_insights=include_ai,
                        format=ReportFormat(report_format.lower()),
                        delivery=DeliveryMethod.DOWNLOAD,
                    )

                    # Generate report
                    builder = ReportBuilder(config)
                    report = builder.build()

                    st.success(f"✅ Report generated successfully!")

                    # Show report details
                    st.write(f"**Report ID:** {report.report_id}")
                    st.write(f"**Generated:** {report.generated_at}")
                    st.write(f"**Format:** {report.format.value.upper()}")
                    st.write(f"**Size:** {report.file_size_bytes / 1024:.1f} KB")

                    # Download button
                    with open(report.file_path, "rb") as f:
                        st.download_button(
                            label="📥 Download Report",
                            data=f.read(),
                            file_name=Path(report.file_path).name,
                            mime="application/octet-stream",
                        )

                    # Preview if HTML
                    if report.format == ReportFormat.HTML:
                        with st.expander("Preview Report"):
                            with open(report.file_path, "r") as f:
                                st.components.v1.html(f.read(), height=600, scrolling=True)

                except Exception as e:
                    st.error(f"Error generating report: {e}")
                    st.exception(e)

        elif generate_clicked:
            st.warning("Please configure a data source first")
        else:
            st.info("Click 'Generate Report' to create your report")

    with tabs[2]:  # History
        st.subheader("Report History")

        # Check for generated reports
        reports_dir = Path("./generated_reports")
        if reports_dir.exists():
            reports = list(reports_dir.glob("*"))
            if reports:
                for report_file in sorted(reports, key=lambda x: x.stat().st_mtime, reverse=True)[:10]:
                    col1, col2, col3 = st.columns([3, 1, 1])
                    with col1:
                        st.write(f"📄 {report_file.name}")
                    with col2:
                        st.write(f"{report_file.stat().st_size / 1024:.1f} KB")
                    with col3:
                        with open(report_file, "rb") as f:
                            st.download_button(
                                "Download",
                                data=f.read(),
                                file_name=report_file.name,
                                key=f"dl_{report_file.name}",
                            )
            else:
                st.info("No reports generated yet")
        else:
            st.info("No reports generated yet")


if __name__ == "__main__":
    main()
