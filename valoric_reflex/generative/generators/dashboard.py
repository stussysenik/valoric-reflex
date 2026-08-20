"""Offline generator for analytics dashboard layouts."""

from __future__ import annotations

from ..models import (
    AppLayout,
    ChartBlock,
    FooterBlock,
    MetricCard,
    NavBlock,
    TableBlock,
)


class DashboardGenerator:
    """Produces a complete analytics-dashboard :class:`AppLayout` offline."""

    def generate(self, prompt: str) -> AppLayout:
        """Build a dashboard layout from *prompt*."""
        title = _extract_brand(prompt) + " Dashboard"

        blocks = [
            NavBlock(
                brand=title,
                links=["Overview", "Analytics", "Reports", "Settings"],
            ),
            MetricCard(label="Total Revenue", value="$48,250", delta="+12.5%", trend="up"),
            MetricCard(label="Active Users", value="2,420", delta="+8.1%", trend="up"),
            MetricCard(label="Churn Rate", value="2.4%", delta="-0.3%", trend="down"),
            MetricCard(label="Avg. Session", value="4m 32s", delta="+18s", trend="up"),
            ChartBlock(
                chart_type="area",
                title="Revenue Over Time",
                labels=["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
                values=[12000, 19000, 15000, 24000, 32000, 41000],
            ),
            ChartBlock(
                chart_type="bar",
                title="Signups by Source",
                labels=["Organic", "Referral", "Social", "Ads", "Direct"],
                values=[420, 310, 180, 240, 150],
            ),
            ChartBlock(
                chart_type="pie",
                title="Traffic Share",
                labels=["Desktop", "Mobile", "Tablet"],
                values=[55, 35, 10],
            ),
            TableBlock(
                title="Recent Transactions",
                columns=["Date", "Customer", "Amount", "Status"],
                rows=[
                    ["2026-08-15", "Acme Corp", "$1,200", "Completed"],
                    ["2026-08-14", "Globex", "$850", "Completed"],
                    ["2026-08-14", "Initech", "$2,400", "Pending"],
                    ["2026-08-13", "Umbrella", "$3,100", "Completed"],
                    ["2026-08-12", "Stark Industries", "$5,600", "Completed"],
                ],
            ),
            FooterBlock(
                copyright=f"© 2026 {title}",
            ),
        ]

        return AppLayout(
            title=title,
            theme="light",
            blocks=blocks,
        )


def _extract_brand(prompt: str) -> str:
    """Try to find a product / brand name in the prompt."""
    import re

    patterns = [
        r"(?:called|named)\s+[\"']?(\w+)",
        r"(?:for|build|create)\s+(?:a\s+)?(?:\"|')?(\w{3,})",
    ]
    for pat in patterns:
        m = re.search(pat, prompt, re.IGNORECASE)
        if m:
            return m.group(1).capitalize()
    return "Valoric"
