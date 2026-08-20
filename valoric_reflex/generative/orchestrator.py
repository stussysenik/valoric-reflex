"""Multi-step AI generation pipeline for app layouts.

The orchestrator runs three stages:

1. **Structure** — decide which block types the layout needs.
2. **Content** — fill each block with text / data (via LLM or offline).
3. **Assembly** — collect everything into an :class:`AppLayout`.

If no LLM client is configured (no API key) the orchestrator silently falls
back to the offline generators so the UI always has something to render.
"""

from __future__ import annotations

import logging
from typing import Optional

from .models import (
    AppLayout,
    AnyBlock,
    CTABlock,
    FeatureCard,
    FooterBlock,
    HeroBlock,
    NavBlock,
    PricingTier,
    StatBlock,
    TestimonialBlock,
)
from .generators.landing_page import LandingPageGenerator
from .generators.dashboard import DashboardGenerator
from .generators.form import FormGenerator

logger = logging.getLogger(__name__)

# Mapping from template type string to its offline generator.
_TEMPLATE_GENERATORS = {
    "landing": LandingPageGenerator,
    "dashboard": DashboardGenerator,
    "form": FormGenerator,
}


class GenerationOrchestrator:
    """Orchestrates multi-step AI generation of app layouts.

    Parameters
    ----------
    llm_client:
        Any async callable ``(system_prompt, user_prompt) -> str`` that returns
        JSON.  When ``None`` the orchestrator uses offline generation only.
    """

    def __init__(self, llm_client=None) -> None:
        self.llm = llm_client

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def generate_layout(
        self, prompt: str, template_type: str = "landing"
    ) -> AppLayout:
        """Generate a complete app layout from a natural-language prompt.

        Attempts LLM generation first; falls back to offline generation if the
        LLM client is missing or errors out.
        """
        if self.llm is None:
            logger.info("No LLM client configured — using offline generation.")
            return self.generate_offline(prompt, template_type)

        try:
            return await self._generate_with_llm(prompt, template_type)
        except Exception:
            logger.exception("LLM generation failed — falling back to offline.")
            return self.generate_offline(prompt, template_type)

    def generate_offline(self, prompt: str, template_type: str = "landing") -> AppLayout:
        """Generate a demo layout without any API call.

        Delegates to the appropriate domain-specific generator based on
        *template_type*.
        """
        gen_cls = _TEMPLATE_GENERATORS.get(template_type, LandingPageGenerator)
        generator = gen_cls()
        return generator.generate(prompt)

    async def generate_block(self, kind: str, context: dict) -> AnyBlock:
        """Generate a single UI block of the given *kind*.

        Attempts LLM, falls back to a simple heuristic fill.
        """
        if self.llm is None:
            return self._offline_block(kind, context)

        try:
            return await self._llm_block(kind, context)
        except Exception:
            logger.exception("Block generation failed for kind=%s", kind)
            return self._offline_block(kind, context)

    # ------------------------------------------------------------------
    # Internal — LLM path
    # ------------------------------------------------------------------

    async def _generate_with_llm(
        self, prompt: str, template_type: str
    ) -> AppLayout:
        """Three-step LLM pipeline."""
        # Step 1: structure
        structure = await self._llm_structure(prompt, template_type)
        block_kinds: list[str] = structure.get("blocks", [])
        title: str = structure.get("title", "Generated App")

        # Step 2: content for each block
        blocks: list[AnyBlock] = []
        for kind in block_kinds:
            block = await self.generate_block(kind, {"prompt": prompt, "title": title})
            blocks.append(block)

        # Step 3: assemble
        return AppLayout(title=title, theme="light", blocks=blocks)

    async def _llm_structure(self, prompt: str, template_type: str) -> dict:
        """Ask the LLM for the high-level structure (which blocks, title)."""
        system = (
            "You are a UI architect. Given a user's description of an app, "
            "decide which UI blocks to include and a page title. "
            "Return JSON with keys: title (str), blocks (list of block kinds). "
            "Available kinds: hero, feature_card, stat, pricing_tier, "
            "testimonial, cta, nav, footer, chart, table, metric, form."
        )
        user = f"Template type: {template_type}\nUser prompt: {prompt}"
        raw = await self.llm(system, user)
        return _safe_json_loads(raw, default={"title": "Generated App", "blocks": []})

    async def _llm_block(self, kind: str, context: dict) -> AnyBlock:
        """Ask the LLM to fill one block's content."""
        system = (
            f"You are generating a '{kind}' UI block. "
            "Return a JSON object with the fields for this block kind. "
            f"Available fields depend on the block. Context: {context}"
        )
        raw = await self.llm(system, f"Generate a {kind} block.")
        data = _safe_json_loads(raw, default={})
        data["kind"] = kind
        return _dict_to_block(data)

    # ------------------------------------------------------------------
    # Internal — offline path
    # ------------------------------------------------------------------

    def _offline_block(self, kind: str, context: dict) -> AnyBlock:
        """Produce a block with placeholder content."""
        title = context.get("title", "")
        defaults: dict[str, AnyBlock] = {
            "hero": HeroBlock(
                title=title or "Welcome",
                subtitle="Generated without an LLM — add an API key for live content.",
                cta="Get Started",
            ),
            "feature_card": FeatureCard(
                icon="sparkles",
                title="Feature",
                description="Describe what makes this great.",
            ),
            "stat": StatBlock(label="Metric", value="42", change="+12%"),
            "pricing_tier": PricingTier(
                name="Pro", price="$29/mo", features=["A", "B", "C"]
            ),
            "testimonial": TestimonialBlock(
                quote="This is a placeholder testimonial.",
                author="Jane Doe",
                role="CEO",
            ),
            "cta": CTABlock(
                headline="Ready to start?",
                subtext="Join us today.",
                button_text="Start Free",
            ),
            "nav": NavBlock(brand=title or "Brand", links=["Home", "Pricing", "About"]),
            "footer": FooterBlock(
                copyright=f"© 2026 {title or 'Brand'}",
            ),
        }
        return defaults.get(kind, FeatureCard(title="Unknown", description=kind))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _safe_json_loads(raw: str, default: dict) -> dict:
    """Parse JSON from an LLM response, tolerating markdown fences."""
    import json

    text = raw.strip()
    if text.startswith("```"):
        # Strip fenced code block
        lines = text.splitlines()
        # Remove first/last fence lines
        if lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        if lines[0].strip().startswith("```"):
            lines = lines[1:]
        text = "\n".join(lines).strip()
    try:
        return json.loads(text)
    except (json.JSONDecodeError, ValueError):
        return default


def _dict_to_block(data: dict) -> AnyBlock:
    """Convert a dict (from LLM JSON or offline) into a concrete UIBlock."""
    kind = data.get("kind", "feature_card")
    # Remove 'kind' so it doesn't conflict when we splat into the model
    data.pop("kind", None)
    # Pydantic v2: use model_validate for the correct subclass
    from .models import AnyBlock as _AB  # noqa: F401  (ensures models imported)

    _REGISTRY: dict[str, type[AnyBlock]] = {
        "hero": HeroBlock,
        "feature_card": FeatureCard,
        "stat": StatBlock,
        "pricing_tier": PricingTier,
        "testimonial": TestimonialBlock,
        "cta": CTABlock,
        "nav": NavBlock,
        "footer": FooterBlock,
    }
    cls = _REGISTRY.get(kind, FeatureCard)
    return cls.model_validate(data)
