"""LLM-powered analysis and insight generation."""

import json
from typing import Any

from app.config import get_settings
from app.models import MetricResult, AIInsight


class LLMAnalyzer:
    """Generate insights and summaries using LLMs."""

    def __init__(self):
        self.settings = get_settings()
        self._client = None

    def _get_client(self):
        """Get LLM client based on configuration."""
        if self._client:
            return self._client

        if self.settings.llm_provider == "anthropic":
            import anthropic
            self._client = anthropic.Anthropic(
                api_key=self.settings.anthropic_api_key
            )
        else:
            import openai
            self._client = openai.OpenAI(
                api_key=self.settings.openai_api_key
            )

        return self._client

    def _call_llm(self, prompt: str, system: str = "") -> str:
        """Make LLM API call."""
        client = self._get_client()

        if self.settings.llm_provider == "anthropic":
            response = client.messages.create(
                model=self.settings.llm_model,
                max_tokens=2000,
                system=system,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        else:
            messages = []
            if system:
                messages.append({"role": "system", "content": system})
            messages.append({"role": "user", "content": prompt})

            response = client.chat.completions.create(
                model=self.settings.llm_model,
                max_tokens=2000,
                messages=messages
            )
            return response.choices[0].message.content

    def generate_executive_summary(
        self,
        metrics: list[MetricResult],
        report_name: str,
        period_description: str,
    ) -> str:
        """Generate executive summary from metrics."""
        metrics_text = self._format_metrics_for_prompt(metrics)

        system = """You are a senior business analyst writing executive summaries for business reports.
Your summaries are:
- Concise (3-5 sentences)
- Focused on key insights and action items
- Written for C-level executives
- Data-driven with specific numbers"""

        prompt = f"""Write an executive summary for the following {report_name} covering {period_description}.

METRICS:
{metrics_text}

Write a brief executive summary highlighting:
1. Overall performance
2. Key wins or concerns
3. Most important trend
4. One recommended action

Keep it under 150 words. Be specific with numbers."""

        return self._call_llm(prompt, system)

    def generate_insights(
        self,
        metrics: list[MetricResult],
        raw_data_summary: dict[str, Any],
    ) -> list[AIInsight]:
        """Generate detailed insights from data."""
        metrics_text = self._format_metrics_for_prompt(metrics)

        system = """You are a data analyst generating actionable insights from business data.
Return your analysis as a JSON array of insights."""

        prompt = f"""Analyze this business data and provide insights.

METRICS:
{metrics_text}

DATA SUMMARY:
{json.dumps(raw_data_summary, indent=2, default=str)}

Return a JSON array with 3-5 insights. Each insight should have:
- "category": one of "trend", "anomaly", "opportunity", "risk", "recommendation"
- "title": short title (5-10 words)
- "content": detailed insight (2-3 sentences)
- "priority": "high", "medium", or "low"

Return ONLY valid JSON array, no other text."""

        response = self._call_llm(prompt, system)

        # Parse JSON response
        try:
            # Clean response if needed
            response = response.strip()
            if response.startswith("```"):
                response = response.split("```")[1]
                if response.startswith("json"):
                    response = response[4:]

            insights_data = json.loads(response)
            return [AIInsight(**insight) for insight in insights_data]
        except (json.JSONDecodeError, TypeError):
            # Fallback insight if parsing fails
            return [AIInsight(
                category="summary",
                title="Analysis Summary",
                content=response[:500],
                priority="medium"
            )]

    def analyze_anomalies(
        self,
        metrics: list[MetricResult],
    ) -> list[AIInsight]:
        """Analyze anomalies in metrics."""
        anomalies = [m for m in metrics if m.is_anomaly]

        if not anomalies:
            return []

        anomaly_text = "\n".join([
            f"- {m.name}: {m.current_value} (previous: {m.previous_value}, change: {m.change_percent:.1f}%)"
            for m in anomalies
        ])

        system = "You are a data analyst investigating unusual patterns in business metrics."

        prompt = f"""The following metrics show anomalous behavior:

{anomaly_text}

For each anomaly, provide:
1. Possible causes (2-3 bullet points)
2. Recommended investigation steps
3. Potential business impact

Be specific and actionable."""

        response = self._call_llm(prompt, system)

        return [AIInsight(
            category="anomaly",
            title="Anomaly Analysis",
            content=response,
            priority="high"
        )]

    def generate_recommendations(
        self,
        metrics: list[MetricResult],
        business_context: str = "",
    ) -> list[AIInsight]:
        """Generate actionable recommendations."""
        metrics_text = self._format_metrics_for_prompt(metrics)

        system = """You are a business strategy consultant providing actionable recommendations.
Focus on specific, implementable actions with clear expected outcomes."""

        prompt = f"""Based on these metrics, provide strategic recommendations.

METRICS:
{metrics_text}

{f"BUSINESS CONTEXT: {business_context}" if business_context else ""}

Provide 3 specific recommendations. For each:
1. What to do (specific action)
2. Why (based on the data)
3. Expected impact

Return as JSON array with fields: "category" (always "recommendation"), "title", "content", "priority"."""

        response = self._call_llm(prompt, system)

        try:
            response = response.strip()
            if response.startswith("```"):
                response = response.split("```")[1]
                if response.startswith("json"):
                    response = response[4:]

            recs_data = json.loads(response)
            return [AIInsight(**rec) for rec in recs_data]
        except (json.JSONDecodeError, TypeError):
            return [AIInsight(
                category="recommendation",
                title="Strategic Recommendations",
                content=response[:500],
                priority="medium"
            )]

    def _format_metrics_for_prompt(self, metrics: list[MetricResult]) -> str:
        """Format metrics as text for LLM prompts."""
        lines = []
        for m in metrics:
            line = f"- {m.name}: {m.current_value:,.2f}"
            if m.previous_value is not None:
                line += f" (previous: {m.previous_value:,.2f}"
                if m.change_percent is not None:
                    sign = "+" if m.change_percent > 0 else ""
                    line += f", change: {sign}{m.change_percent:.1f}%"
                line += ")"
            if m.trend:
                line += f" [trend: {m.trend}]"
            if m.is_anomaly:
                line += " ⚠️ ANOMALY"
            lines.append(line)
        return "\n".join(lines)
