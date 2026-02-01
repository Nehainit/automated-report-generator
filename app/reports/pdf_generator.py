"""PDF report generation."""

from pathlib import Path
from datetime import datetime

from app.models import ReportData
from app.config import get_settings
from .html_generator import HTMLReportGenerator


class PDFReportGenerator:
    """Generate PDF reports from report data."""

    def __init__(self):
        settings = get_settings()
        self.output_path = settings.reports_path
        self.html_generator = HTMLReportGenerator()

    def generate(self, report_data: ReportData, output_path: Path | None = None) -> Path:
        """Generate PDF report."""
        # First generate HTML
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        html_path = self.output_path / f"temp_{timestamp}.html"
        self.html_generator.generate(report_data, html_path)

        # Convert to PDF
        if output_path is None:
            output_path = self.output_path / f"report_{timestamp}.pdf"

        output_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            from weasyprint import HTML
            HTML(filename=str(html_path)).write_pdf(str(output_path))
        except ImportError:
            # Fallback: just return HTML if WeasyPrint not available
            print("WeasyPrint not installed, generating HTML instead")
            output_path = html_path
        finally:
            # Clean up temp HTML if PDF was generated
            if output_path.suffix == ".pdf" and html_path.exists():
                html_path.unlink()

        return output_path

    def generate_from_html(self, html_content: str, output_path: Path) -> Path:
        """Generate PDF from HTML string."""
        try:
            from weasyprint import HTML
            HTML(string=html_content).write_pdf(str(output_path))
            return output_path
        except ImportError:
            # Save as HTML if WeasyPrint not available
            html_path = output_path.with_suffix(".html")
            html_path.write_text(html_content)
            return html_path
