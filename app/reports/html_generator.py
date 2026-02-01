"""HTML report generation."""

from pathlib import Path
from datetime import datetime
from jinja2 import Environment, FileSystemLoader, select_autoescape
import base64

from app.models import ReportData, MetricResult, AIInsight, ChartData
from app.config import get_settings


class HTMLReportGenerator:
    """Generate HTML reports from report data."""

    def __init__(self):
        settings = get_settings()
        self.templates_path = settings.templates_path
        self.output_path = settings.reports_path

        # Initialize Jinja2 environment
        self.env = Environment(
            loader=FileSystemLoader(self.templates_path),
            autoescape=select_autoescape(["html", "xml"]),
        )

        # Add custom filters
        self.env.filters["format_number"] = self._format_number
        self.env.filters["format_currency"] = self._format_currency
        self.env.filters["format_percent"] = self._format_percent

    def generate(self, report_data: ReportData, output_path: Path | None = None) -> Path:
        """Generate HTML report."""
        # Try to load template, fall back to default
        try:
            template = self.env.get_template("report.html")
        except Exception:
            template = self.env.from_string(self._get_default_template())

        # Prepare chart images as base64
        charts_base64 = []
        for chart in report_data.charts:
            if chart.file_path and Path(chart.file_path).exists():
                with open(chart.file_path, "rb") as f:
                    img_data = base64.b64encode(f.read()).decode()
                    charts_base64.append({
                        "title": chart.title,
                        "image": f"data:image/png;base64,{img_data}",
                    })

        # Render template
        html_content = template.render(
            report_name=report_data.config.name,
            report_description=report_data.config.description,
            generated_at=report_data.generated_at.strftime("%Y-%m-%d %H:%M:%S"),
            period_start=report_data.period_start.strftime("%Y-%m-%d"),
            period_end=report_data.period_end.strftime("%Y-%m-%d"),
            executive_summary=report_data.executive_summary,
            metrics=report_data.metrics,
            charts=charts_base64,
            insights=report_data.insights,
        )

        # Save to file
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = self.output_path / f"report_{timestamp}.html"

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html_content)

        return output_path

    def _format_number(self, value: float) -> str:
        """Format number with thousands separator."""
        return f"{value:,.0f}"

    def _format_currency(self, value: float) -> str:
        """Format as currency."""
        return f"${value:,.2f}"

    def _format_percent(self, value: float) -> str:
        """Format as percentage."""
        return f"{value:+.1f}%" if value else "0%"

    def _get_default_template(self) -> str:
        """Return default HTML template."""
        return '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ report_name }}</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 1200px;
            margin: 0 auto;
            padding: 40px 20px;
            background: #f5f7fa;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            border-radius: 12px;
            margin-bottom: 30px;
        }
        .header h1 { font-size: 2.5em; margin-bottom: 10px; }
        .header p { opacity: 0.9; }
        .meta { font-size: 0.9em; opacity: 0.8; margin-top: 15px; }

        .section {
            background: white;
            border-radius: 12px;
            padding: 30px;
            margin-bottom: 20px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        }
        .section h2 {
            color: #667eea;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #eee;
        }

        .summary {
            background: #f8f9ff;
            border-left: 4px solid #667eea;
            padding: 20px;
            font-size: 1.1em;
        }

        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
        }
        .metric-card {
            background: #f8f9ff;
            border-radius: 8px;
            padding: 20px;
            text-align: center;
        }
        .metric-card .value {
            font-size: 2em;
            font-weight: bold;
            color: #333;
        }
        .metric-card .name {
            color: #666;
            margin-bottom: 10px;
        }
        .metric-card .change {
            font-size: 0.9em;
            padding: 4px 8px;
            border-radius: 4px;
        }
        .change.up { background: #d4edda; color: #155724; }
        .change.down { background: #f8d7da; color: #721c24; }
        .change.stable { background: #fff3cd; color: #856404; }

        .chart { margin: 20px 0; text-align: center; }
        .chart img { max-width: 100%; border-radius: 8px; }
        .chart-title { font-weight: 600; margin-bottom: 10px; }

        .insights-list { list-style: none; }
        .insight {
            padding: 15px;
            margin-bottom: 10px;
            border-radius: 8px;
            border-left: 4px solid #667eea;
            background: #f8f9ff;
        }
        .insight.high { border-left-color: #dc3545; }
        .insight.medium { border-left-color: #ffc107; }
        .insight.low { border-left-color: #28a745; }
        .insight-title { font-weight: 600; margin-bottom: 5px; }
        .insight-category {
            font-size: 0.8em;
            color: #666;
            text-transform: uppercase;
        }

        .footer {
            text-align: center;
            padding: 20px;
            color: #666;
            font-size: 0.9em;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>{{ report_name }}</h1>
        <p>{{ report_description }}</p>
        <div class="meta">
            Period: {{ period_start }} to {{ period_end }} | Generated: {{ generated_at }}
        </div>
    </div>

    {% if executive_summary %}
    <div class="section">
        <h2>📊 Executive Summary</h2>
        <div class="summary">{{ executive_summary }}</div>
    </div>
    {% endif %}

    <div class="section">
        <h2>📈 Key Metrics</h2>
        <div class="metrics-grid">
            {% for metric in metrics %}
            <div class="metric-card">
                <div class="name">{{ metric.name }}</div>
                <div class="value">{{ metric.current_value | format_number }}</div>
                {% if metric.change_percent %}
                <div class="change {{ metric.trend }}">
                    {{ metric.change_percent | format_percent }}
                </div>
                {% endif %}
            </div>
            {% endfor %}
        </div>
    </div>

    {% if charts %}
    <div class="section">
        <h2>📉 Charts</h2>
        {% for chart in charts %}
        <div class="chart">
            <div class="chart-title">{{ chart.title }}</div>
            <img src="{{ chart.image }}" alt="{{ chart.title }}">
        </div>
        {% endfor %}
    </div>
    {% endif %}

    {% if insights %}
    <div class="section">
        <h2>💡 AI Insights</h2>
        <ul class="insights-list">
            {% for insight in insights %}
            <li class="insight {{ insight.priority }}">
                <div class="insight-category">{{ insight.category }}</div>
                <div class="insight-title">{{ insight.title }}</div>
                <p>{{ insight.content }}</p>
            </li>
            {% endfor %}
        </ul>
    </div>
    {% endif %}

    <div class="footer">
        Generated by Automated Report Generator | Powered by AI
    </div>
</body>
</html>'''
