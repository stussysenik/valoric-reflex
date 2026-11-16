"""Generative UI state — the bridge between AI generation and Reflex rendering.

This is the Reflex state that wires the generative subsystem to the UI.  It holds
the generated ``AppLayout`` (a Pydantic model) directly — no serialization, no
intermediate representation.  The render functions in ``renderers.py`` read from
state and produce ``rx.Component`` trees.

Key design principles:
- State holds the Pydantic model directly (no serialization).
- Render functions are pure: take model, return component.
- Streaming updates happen by modifying state vars.
- No API endpoints needed — everything is direct Python calls.

The orchestrator and LLM client (Layer 3/4) are imported lazily so this module
works standalone for demos and tests.  When those layers are wired in, the
``generate`` method will call them automatically.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import reflex as rx

# Make the package importable both as a package and directly.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from valoric_reflex.generative.models import AppLayout
from valoric_reflex.generative.renderers import render_layout

# ---------------------------------------------------------------------------
# Lazy imports for Layer 3/4 (orchestrator + LLM) — not yet built.
# These are imported at call time so this module works standalone.
# ---------------------------------------------------------------------------

_orchestrator_module = None
_llm_module = None


def _get_orchestrator():
    """Lazy-import the orchestrator module (Layer 3)."""
    global _orchestrator_module
    if _orchestrator_module is None:
        try:
            from valoric_reflex.generative import orchestrator as _orchestrator_module
        except ImportError:
            return None
    return _orchestrator_module


def _get_llm():
    """Lazy-import the LLM client module (Layer 4)."""
    global _llm_module
    if _llm_module is None:
        try:
            from valoric_reflex.generative import llm as _llm_module
        except ImportError:
            return None
    return _llm_module


# ---------------------------------------------------------------------------
# Demo layout — used when no LLM is available (offline mode)
# ---------------------------------------------------------------------------

def _demo_layout(prompt: str) -> AppLayout:
    """Build a demo layout from a prompt without calling any LLM.

    This lets the generative UI be exercised end-to-end before Layer 3/4 exist.
    The layout is a deterministic function of the prompt text.
    """
    from valoric_reflex.generative.models import (
        CTABlock,
        FeatureCard,
        FooterBlock,
        HeroBlock,
        NavBlock,
        PricingTier,
        StatBlock,
        TestimonialBlock,
    )

    # Derive a few content variations from the prompt so different prompts
    # produce visibly different layouts.
    word_count = len(prompt.split()) if prompt else 1
    tone = "professional" if word_count > 5 else "playful"

    hero = HeroBlock(
        title=prompt[:60] or "Build something amazing",
        subtitle="Generated from your prompt — no API key required.",
        cta="Get Started" if tone == "professional" else "Try it now",
    )

    features = [
        FeatureCard(icon="zap", title="Fast", description="Instant generation."),
        FeatureCard(icon="shield", title="Reliable", description="Always available."),
        FeatureCard(icon="sparkles", title="Beautiful", description="Pixel perfect."),
    ]

    stats = [
        StatBlock(label="Users", value="10k+"),
        StatBlock(label="Uptime", value="99.9%"),
        StatBlock(label="Speed", value="<1s"),
    ]

    pricing = [
        PricingTier(name="Free", price="$0", features=["Basic", "Community"]),
        PricingTier(name="Pro", price="$29", features=["Everything", "Priority"], highlighted=True),
    ]

    testimonials = [
        TestimonialBlock(quote="This is incredible.", author="Alex", role="Founder"),
    ]

    cta = CTABlock(
        headline="Ready to build?",
        subtext="Start generating apps from prompts today.",
        button_text="Start Free",
    )

    nav = NavBlock(brand="Valoric", links=["Features", "Pricing", "About"])

    footer = FooterBlock(
        brand="Valoric",
        copyright="© 2026 Valoric. All rights reserved.",
    )

    return AppLayout(
        title=prompt[:40] or "Generated App",
        blocks=[hero, nav, *features, *stats, *pricing, *testimonials, cta, footer],
    )


# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------


class GenerativeState(rx.State):
    """State for the generative UI system.

    Holds the prompt, generation progress, and the resulting ``AppLayout``.
    The layout is a Pydantic model stored directly in state — Reflex can hold
    Pydantic models as state vars.
    """

    # --- generation input ---
    prompt: str = ""

    # --- generation status ---
    is_generating: bool = False
    generation_progress: float = 0.0
    generation_status: str = ""

    # --- the generated layout (Pydantic model, held directly) ---
    current_layout: AppLayout = AppLayout()

    # --- spatial (valoric) layout mode ---
    # "stack" = ordered vertical blocks (content layout);
    # "canvas" = constraint-driven spatial composition (generative layout).
    layout_mode: str = "stack"
    spatial_strategy: str = "best"
    spatial_seed: int = 7
    spatial_weights: dict[str, float] = {k: 1.0 for k in
        ("balance", "density", "whitespace", "rhythm", "proportion")}

    # --- streaming tokens (for future token-by-token display) ---
    stream_tokens: list[str] = []

    # --- error / message ---
    error_message: str = ""
    saved_message: str = ""

    # ------------------------------------------------------------------
    # Computed: render the current layout to a component tree.
    # This is a @rx.var so it re-renders automatically when layout changes.
    # ------------------------------------------------------------------

    @rx.var
    def rendered_layout(self) -> rx.Component:
        """Render the current layout to a Reflex component tree.

        This is a computed var — it re-evaluates whenever ``current_layout``
        changes, and the UI updates automatically.  The render is a pure
        function call: model in, component out.
        """
        return render_layout(self.current_layout)

    @rx.var
    def spatial_placements(self) -> list[dict]:
        """Precomputed block placements for the canvas (typed list for foreach)."""
        from valoric_reflex.generative.spatial import compute_placements, CONSTRAINTS
        blocks = list(self.current_layout.blocks)
        if not blocks:
            return []
        weights = {k: float(self.spatial_weights.get(k, 1.0)) for k in CONSTRAINTS}
        return compute_placements(blocks, weights, int(self.spatial_seed),
                                  self.spatial_strategy)["placements"]

    @rx.var
    def spatial_score(self) -> float:
        """Valoric score of the current spatial composition."""
        from valoric_reflex.generative.spatial import compute_placements, CONSTRAINTS
        blocks = list(self.current_layout.blocks)
        if not blocks:
            return 0.0
        weights = {k: float(self.spatial_weights.get(k, 1.0)) for k in CONSTRAINTS}
        return compute_placements(blocks, weights, int(self.spatial_seed),
                                  self.spatial_strategy)["score"]

    @rx.var
    def spatial_breakdown(self) -> dict[str, float]:
        """Per-constraint scores for the current spatial composition."""
        from valoric_reflex.generative.spatial import compute_placements, CONSTRAINTS
        blocks = list(self.current_layout.blocks)
        if not blocks:
            return {k: 0.0 for k in CONSTRAINTS}
        weights = {k: float(self.spatial_weights.get(k, 1.0)) for k in CONSTRAINTS}
        return compute_placements(blocks, weights, int(self.spatial_seed),
                                  self.spatial_strategy)["breakdown"]

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def set_prompt(self, value: str) -> None:
        """Update the prompt text."""
        self.prompt = value

    async def generate(self) -> None:
        """Generate an app layout from the current prompt.

        Uses the orchestrator + LLM client (Layer 3/4) if available, otherwise
        falls back to the offline demo layout.  Updates progress state vars so
        the UI can show a progress indicator.
        """
        self.is_generating = True
        self.generation_progress = 0.0
        self.generation_status = "Analyzing prompt..."
        self.error_message = ""
        self.stream_tokens = []

        # Yield so the UI shows the "analyzing" state before any blocking work.
        yield

        orchestrator_mod = _get_orchestrator()
        llm_mod = _get_llm()

        if orchestrator_mod is None or llm_mod is None:
            # Layer 3/4 not built yet — use offline demo.
            self.generation_status = "Generating (offline mode)..."
            self.generation_progress = 0.5
            yield

            self.current_layout = _demo_layout(self.prompt)
            self.generation_progress = 1.0
            self.generation_status = "Complete (offline demo)"
            self.is_generating = False
            return

        # --- Full path: orchestrator + LLM ---
        try:
            self.generation_status = "Generating structure..."
            self.generation_progress = 0.3
            yield

            client = llm_mod.LLMClient()
            orchestrator = orchestrator_mod.GenerationOrchestrator(client)

            self.generation_status = "Calling LLM..."
            self.generation_progress = 0.6
            yield

            layout = await orchestrator.generate_layout(self.prompt)

            self.current_layout = layout
            self.generation_progress = 1.0
            self.generation_status = "Complete"

        except Exception as exc:
            self.error_message = f"Generation failed: {exc}"
            self.generation_status = "Failed"

        finally:
            self.is_generating = False

    def generate_offline(self) -> None:
        """Generate without any API call (for demos and testing).

        Synchronous — safe to call from any event handler.
        """
        self.current_layout = _demo_layout(self.prompt)
        self.generation_status = "Complete (offline demo)"

    def quick_generate(self, prompt: str) -> None:
        """Set the prompt and generate immediately (offline mode).

        Uses the offline demo layout so it works without an API key.
        """
        self.prompt = prompt
        self.current_layout = _demo_layout(prompt)
        self.generation_status = "Generated (offline demo)"

    # Quick-start prompt handlers (one per prompt so on_click works)
    def prompt_saas(self) -> None:
        self.quick_generate("A SaaS landing page for an AI writing tool with hero, features, pricing, and testimonials")

    def prompt_dashboard(self) -> None:
        self.quick_generate("An analytics dashboard for an e-commerce platform with KPIs, charts, and tables")

    def prompt_signup(self) -> None:
        self.quick_generate("A signup flow for a fitness app with form, progress indicator, and success state")

    def prompt_project(self) -> None:
        self.quick_generate("A project management tool with Kanban board, task cards, and team activity feed")

    def prompt_crm(self) -> None:
        self.quick_generate("A CRM dashboard with contact list, deal pipeline, and sales metrics")

    def prompt_pricing(self) -> None:
        self.quick_generate("A pricing page for a design tool with three tiers and feature comparison")

    def clear(self) -> None:
        """Reset the state to initial values."""
        self.prompt = ""
        self.is_generating = False
        self.generation_progress = 0.0
        self.generation_status = ""
        self.current_layout = AppLayout()
        self.stream_tokens = []
        self.error_message = ""
        self.saved_message = ""

    # --- spatial (valoric) handlers ---
    def set_mode(self, mode: str) -> None:
        self.layout_mode = mode

    def set_spatial_weight(self, key: str, value: float) -> None:
        self.spatial_weights[key] = value

    def set_spatial_strategy(self, value: str) -> None:
        self.spatial_strategy = value

    def reseed_spatial(self) -> None:
        self.spatial_seed += 1

    def save_project(self) -> None:
        """Save the current layout to SQLite."""
        if not self.current_layout.blocks:
            self.saved_message = "Nothing to save - generate a layout first."
            return
        try:
            from valoric_reflex.db import save_generated_project
            layout_json = self.current_layout.model_dump_json()
            save_generated_project(
                title=self.prompt[:60] or "Untitled",
                prompt=self.prompt,
                layout_json=layout_json,
            )
            self.saved_message = "Project saved."
        except Exception as e:
            self.saved_message = f"Save failed: {e}"

    def load_project(self, project_id: str) -> None:
        """Load a saved layout from SQLite."""
        try:
            from valoric_reflex.db import get_generated_project
            project = get_generated_project(project_id)
            if project:
                self.current_layout = AppLayout.model_validate_json(project["layout_json"])
                self.prompt = project.get("prompt", "")
                self.generation_status = f"Loaded: {project.get('title', 'Project')}"
        except Exception as e:
            self.error_message = f"Load failed: {e}"

    def delete_project(self, project_id: str) -> None:
        """Delete a saved project from SQLite."""
        try:
            from valoric_reflex.db import delete_generated_project
            delete_generated_project(project_id)
            self.saved_message = "Project deleted."
        except Exception as e:
            self.saved_message = f"Delete failed: {e}"
