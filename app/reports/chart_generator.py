"""Chart generation using Plotly."""

from pathlib import Path
from typing import Any
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd

from app.models import ChartData
from app.config import get_settings


class ChartGenerator:
    """Generate charts for reports using Plotly."""

    def __init__(self, output_dir: Path | None = None):
        settings = get_settings()
        self.output_dir = output_dir or settings.reports_path / "charts"
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Default styling
        self.colors = px.colors.qualitative.Set2
        self.template = "plotly_white"

    def create_line_chart(
        self,
        df: pd.DataFrame,
        x_column: str,
        y_column: str,
        title: str,
        filename: str | None = None,
    ) -> ChartData:
        """Create a line chart."""
        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=df[x_column],
            y=df[y_column],
            mode="lines+markers",
            name=y_column,
            line=dict(color=self.colors[0], width=2),
            marker=dict(size=6),
        ))

        fig.update_layout(
            title=title,
            xaxis_title=x_column,
            yaxis_title=y_column,
            template=self.template,
            hovermode="x unified",
        )

        file_path = self._save_chart(fig, filename or f"line_{y_column}")

        return ChartData(
            chart_type="line",
            title=title,
            x_label=x_column,
            y_label=y_column,
            data={"x": df[x_column].tolist(), "y": df[y_column].tolist()},
            file_path=str(file_path),
        )

    def create_bar_chart(
        self,
        df: pd.DataFrame,
        x_column: str,
        y_column: str,
        title: str,
        filename: str | None = None,
        horizontal: bool = False,
    ) -> ChartData:
        """Create a bar chart."""
        if horizontal:
            fig = go.Figure(go.Bar(
                x=df[y_column],
                y=df[x_column],
                orientation="h",
                marker_color=self.colors[1],
            ))
        else:
            fig = go.Figure(go.Bar(
                x=df[x_column],
                y=df[y_column],
                marker_color=self.colors[1],
            ))

        fig.update_layout(
            title=title,
            xaxis_title=y_column if horizontal else x_column,
            yaxis_title=x_column if horizontal else y_column,
            template=self.template,
        )

        file_path = self._save_chart(fig, filename or f"bar_{y_column}")

        return ChartData(
            chart_type="bar",
            title=title,
            x_label=x_column,
            y_label=y_column,
            data={"x": df[x_column].tolist(), "y": df[y_column].tolist()},
            file_path=str(file_path),
        )

    def create_pie_chart(
        self,
        df: pd.DataFrame,
        labels_column: str,
        values_column: str,
        title: str,
        filename: str | None = None,
    ) -> ChartData:
        """Create a pie chart."""
        fig = go.Figure(go.Pie(
            labels=df[labels_column],
            values=df[values_column],
            hole=0.3,  # Donut style
            marker_colors=self.colors,
        ))

        fig.update_layout(
            title=title,
            template=self.template,
        )

        file_path = self._save_chart(fig, filename or f"pie_{values_column}")

        return ChartData(
            chart_type="pie",
            title=title,
            x_label=labels_column,
            y_label=values_column,
            data={
                "labels": df[labels_column].tolist(),
                "values": df[values_column].tolist()
            },
            file_path=str(file_path),
        )

    def create_area_chart(
        self,
        df: pd.DataFrame,
        x_column: str,
        y_columns: list[str],
        title: str,
        filename: str | None = None,
        stacked: bool = True,
    ) -> ChartData:
        """Create an area chart."""
        fig = go.Figure()

        for i, col in enumerate(y_columns):
            fig.add_trace(go.Scatter(
                x=df[x_column],
                y=df[col],
                name=col,
                mode="lines",
                fill="tonexty" if stacked and i > 0 else "tozeroy",
                line=dict(color=self.colors[i % len(self.colors)]),
            ))

        fig.update_layout(
            title=title,
            xaxis_title=x_column,
            yaxis_title="Value",
            template=self.template,
            hovermode="x unified",
        )

        file_path = self._save_chart(fig, filename or f"area_{x_column}")

        return ChartData(
            chart_type="area",
            title=title,
            x_label=x_column,
            y_label="Value",
            data={
                "x": df[x_column].tolist(),
                **{col: df[col].tolist() for col in y_columns}
            },
            file_path=str(file_path),
        )

    def create_metric_cards(
        self,
        metrics: list[dict[str, Any]],
        title: str,
        filename: str | None = None,
    ) -> ChartData:
        """Create metric indicator cards."""
        n_metrics = len(metrics)
        cols = min(n_metrics, 4)
        rows = (n_metrics + cols - 1) // cols

        fig = make_subplots(
            rows=rows,
            cols=cols,
            specs=[[{"type": "indicator"}] * cols for _ in range(rows)],
        )

        for i, metric in enumerate(metrics):
            row = i // cols + 1
            col = i % cols + 1

            fig.add_trace(go.Indicator(
                mode="number+delta",
                value=metric["value"],
                title={"text": metric["name"]},
                delta={
                    "reference": metric.get("previous", metric["value"]),
                    "relative": True,
                    "valueformat": ".1%",
                },
                number={"valueformat": metric.get("format", ",.0f")},
            ), row=row, col=col)

        fig.update_layout(
            title=title,
            template=self.template,
            height=200 * rows,
        )

        file_path = self._save_chart(fig, filename or "metrics")

        return ChartData(
            chart_type="indicators",
            title=title,
            x_label="",
            y_label="",
            data={"metrics": metrics},
            file_path=str(file_path),
        )

    def create_comparison_chart(
        self,
        current_df: pd.DataFrame,
        previous_df: pd.DataFrame,
        x_column: str,
        y_column: str,
        title: str,
        filename: str | None = None,
    ) -> ChartData:
        """Create a comparison chart between two periods."""
        fig = go.Figure()

        fig.add_trace(go.Bar(
            x=current_df[x_column],
            y=current_df[y_column],
            name="Current Period",
            marker_color=self.colors[0],
        ))

        fig.add_trace(go.Bar(
            x=previous_df[x_column],
            y=previous_df[y_column],
            name="Previous Period",
            marker_color=self.colors[2],
            opacity=0.6,
        ))

        fig.update_layout(
            title=title,
            xaxis_title=x_column,
            yaxis_title=y_column,
            template=self.template,
            barmode="group",
        )

        file_path = self._save_chart(fig, filename or f"comparison_{y_column}")

        return ChartData(
            chart_type="comparison",
            title=title,
            x_label=x_column,
            y_label=y_column,
            data={
                "current": {
                    "x": current_df[x_column].tolist(),
                    "y": current_df[y_column].tolist()
                },
                "previous": {
                    "x": previous_df[x_column].tolist(),
                    "y": previous_df[y_column].tolist()
                }
            },
            file_path=str(file_path),
        )

    def _save_chart(self, fig: go.Figure, name: str) -> Path:
        """Save chart to file."""
        file_path = self.output_dir / f"{name}.png"
        fig.write_image(str(file_path), scale=2)
        return file_path

    def get_chart_as_base64(self, fig: go.Figure) -> str:
        """Get chart as base64 encoded image."""
        import base64
        img_bytes = fig.to_image(format="png", scale=2)
        return base64.b64encode(img_bytes).decode()
