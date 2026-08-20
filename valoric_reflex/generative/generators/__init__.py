"""Domain-specific offline generators for the generative UI subsystem.

Each generator produces a complete :class:`AppLayout` without any LLM call,
serving as the offline fallback when no API key is configured.

Available generators:
- ``LandingPageGenerator`` — SaaS / product landing pages
- ``DashboardGenerator`` — analytics dashboards
- ``FormGenerator`` — form-based app layouts
"""

from .landing_page import LandingPageGenerator
from .dashboard import DashboardGenerator
from .form import FormGenerator

__all__ = [
    "LandingPageGenerator",
    "DashboardGenerator",
    "FormGenerator",
]
