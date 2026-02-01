# 📊 Automated Business Report Generator

An AI-powered system that automatically generates professional business reports from multiple data sources. Connect your databases, spreadsheets, or APIs, and get beautifully formatted reports with AI-generated insights delivered on schedule.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## ✨ Features

- **Multi-Source Connectivity**: PostgreSQL, MySQL, SQLite, CSV, Google Sheets, REST APIs
- **AI-Powered Analysis**: LLM-generated insights, anomaly detection, and recommendations
- **Professional Reports**: PDF, HTML, and Markdown output with charts and visualizations
- **Scheduled Delivery**: Daily, weekly, or monthly reports via email or Slack
- **Interactive UI**: Streamlit dashboard for easy configuration and preview
- **REST API**: Full API for programmatic access

## 🏗️ Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Data Sources  │────▶│  Processing     │────▶│  Report Gen     │
│  - PostgreSQL   │     │  - Fetch data   │     │  - Charts       │
│  - CSV/Excel    │     │  - Calculate    │     │  - PDF/HTML     │
│  - Google Sheets│     │  - Anomaly det. │     │  - AI Summary   │
│  - REST APIs    │     │  - LLM Analysis │     │  - Delivery     │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Redis (optional, for scheduling)
- Anthropic or OpenAI API key

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/automated-report-generator.git
cd automated-report-generator

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env
# Edit .env with your API keys
```

### Running the Application

#### Option 1: Streamlit UI (Recommended for demo)

```bash
streamlit run streamlit_app.py
```

Open http://localhost:8501 in your browser.

#### Option 2: FastAPI Server

```bash
uvicorn app.main:app --reload
```

API available at http://localhost:8000. Docs at http://localhost:8000/docs.

## 📖 Usage

### Using the Streamlit UI

1. Select your data source (CSV, Database, Google Sheets, or API)
2. Upload or connect to your data
3. Configure report settings (name, time range, format)
4. Click "Generate Report"
5. Download or view the generated report

### Using the API

```python
import httpx

# Create a report
response = httpx.post("http://localhost:8000/api/v1/reports", json={
    "name": "Weekly Sales Report",
    "data_sources": [{
        "name": "sales",
        "type": "csv",
        "file_path": "./sample_data/sales_data.csv"
    }],
    "metrics": [{
        "name": "Total Revenue",
        "query": "sales",
        "aggregation": "sum"
    }],
    "include_ai_insights": True,
    "format": "pdf"
})

report = response.json()
print(f"Report generated: {report['file_path']}")
```

### Python SDK

```python
from app.models import ReportConfig, DataSourceConfig, MetricConfig
from app.reports import ReportBuilder

config = ReportConfig(
    name="Monthly Sales Report",
    data_sources=[
        DataSourceConfig(
            name="sales_db",
            type="postgresql",
            connection_string="postgresql://user:pass@localhost/sales"
        )
    ],
    metrics=[
        MetricConfig(name="Revenue", query="amount", aggregation="sum"),
        MetricConfig(name="Orders", query="*", aggregation="count"),
    ],
    include_ai_insights=True,
)

builder = ReportBuilder(config)
report = builder.build()
print(f"Report saved to: {report.file_path}")
```

## 📁 Project Structure

```
automated-report-generator/
├── app/
│   ├── __init__.py
│   ├── config.py           # Configuration management
│   ├── models.py           # Pydantic models
│   ├── main.py             # FastAPI application
│   ├── connectors/         # Data source connectors
│   │   ├── base.py
│   │   ├── database.py
│   │   ├── csv_connector.py
│   │   ├── google_sheets.py
│   │   └── api_connector.py
│   ├── analysis/           # Data analysis & AI
│   │   ├── data_processor.py
│   │   ├── llm_analyzer.py
│   │   └── anomaly_detector.py
│   ├── reports/            # Report generation
│   │   ├── chart_generator.py
│   │   ├── html_generator.py
│   │   ├── pdf_generator.py
│   │   └── report_builder.py
│   ├── delivery/           # Report delivery
│   │   ├── email_sender.py
│   │   ├── slack_sender.py
│   │   └── delivery_manager.py
│   └── api/                # API routes
│       ├── routes.py
│       └── scheduler.py
├── templates/              # Report templates
├── sample_data/            # Sample data files
├── tests/                  # Test files
├── streamlit_app.py        # Streamlit UI
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `ANTHROPIC_API_KEY` | Anthropic API key for Claude | Yes* |
| `OPENAI_API_KEY` | OpenAI API key for GPT | Yes* |
| `DATABASE_URL` | Default database connection | No |
| `SENDGRID_API_KEY` | SendGrid API for emails | No |
| `SLACK_WEBHOOK_URL` | Slack webhook for notifications | No |
| `REDIS_URL` | Redis URL for scheduling | No |

*At least one LLM API key is required for AI insights.

### Supported Data Sources

| Source | Connection String Example |
|--------|--------------------------|
| PostgreSQL | `postgresql://user:pass@host:5432/db` |
| MySQL | `mysql://user:pass@host:3306/db` |
| SQLite | `sqlite:///path/to/database.db` |
| CSV | File path: `./data/sales.csv` |
| Google Sheets | Spreadsheet ID from URL |
| REST API | Base URL: `https://api.example.com` |

## 🐳 Docker Deployment

```bash
# Build and run with Docker Compose
docker-compose up -d

# Or build manually
docker build -t report-generator .
docker run -p 8000:8000 -p 8501:8501 report-generator
```

## 📊 Sample Report Output

The generated reports include:

1. **Executive Summary** - AI-generated overview of key findings
2. **Key Metrics** - Visual metric cards with trend indicators
3. **Charts** - Time series, breakdowns, and comparisons
4. **AI Insights** - Anomaly detection, trends, and recommendations

## 🧪 Testing

```bash
# Run tests
pytest tests/

# Run with coverage
pytest --cov=app tests/
```

## 🤝 Contributing

Contributions are welcome! Please read our contributing guidelines before submitting PRs.

## 📄 License

MIT License - see LICENSE file for details.

## 🙏 Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- AI powered by [Anthropic Claude](https://anthropic.com/)
- Charts by [Plotly](https://plotly.com/)
- UI by [Streamlit](https://streamlit.io/)
