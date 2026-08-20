"""Offline generator for SaaS / product landing page layouts."""

from __future__ import annotations

from ..models import (
    AppLayout,
    CTABlock,
    FeatureCard,
    FooterBlock,
    HeroBlock,
    NavBlock,
    PricingTier,
    StatBlock,
    TestimonialBlock,
)


class LandingPageGenerator:
    """Produces a complete landing-page :class:`AppLayout` without an LLM.

    The content is derived from keywords found in the user prompt so the
    offline demo still feels tailored.
    """

    def generate(self, prompt: str) -> AppLayout:
        """Build a landing page layout from *prompt*."""
        prompt_lower = prompt.lower()
        brand = _extract_brand(prompt)
        tagline = _extract_tagline(prompt)

        blocks = [
            NavBlock(
                brand=brand,
                links=["Features", "Pricing", "About", "Contact"],
            ),
            HeroBlock(
                title=tagline,
                subtitle=(
                    f"{brand} helps you ship faster with less effort. "
                    "Built for teams who value clarity and speed."
                ),
                cta="Start Free Trial",
            ),
            StatBlock(label="Active Users", value="12,400", change="+18%"),
            StatBlock(label="Uptime", value="99.99%", change="+0.02%"),
            StatBlock(label="Support Response", value="< 2 hr", change="-30%"),
            FeatureCard(
                icon="zap",
                title="Lightning Fast",
                description="Sub-second load times with edge-cached rendering worldwide.",
            ),
            FeatureCard(
                icon="shield",
                title="Enterprise Security",
                description="SOC 2 Type II certified with end-to-end encryption at rest.",
            ),
            FeatureCard(
                icon="puzzle",
                title="Seamless Integrations",
                description="Connect to 200+ tools including Slack, GitHub, and Jira.",
            ),
            PricingTier(
                name="Starter",
                price="$0",
                features=["1 project", "Community support", "Basic analytics"],
            ),
            PricingTier(
                name="Pro",
                price="$29/mo",
                features=["Unlimited projects", "Priority support", "Advanced analytics", "Custom domains"],
                highlighted=True,
            ),
            PricingTier(
                name="Enterprise",
                price="Custom",
                features=["Everything in Pro", "SSO / SAML", "Dedicated CSM", "SLA"],
            ),
            TestimonialBlock(
                quote="Switching to {brand} cut our onboarding time in half. "
                "The team actually enjoys using it.",
                author="Sarah Chen",
                role="VP Engineering, Acme Corp",
            ),
            TestimonialBlock(
                quote="The best developer experience I've seen in a SaaS product. "
                "Period.",
                author="Marcus Rivera",
                role="CTO, Streamline",
            ),
            CTABlock(
                headline="Ready to ship faster?",
                subtext="Start your free trial today. No credit card required.",
                button_text="Get Started",
            ),
            FooterBlock(
                columns=[
                    {"title": "Product", "links": ["Features", "Pricing", "Changelog"]},
                    {"title": "Company", "links": ["About", "Blog", "Careers"]},
                    {"title": "Legal", "links": ["Privacy", "Terms", "Security"]},
                ],
                copyright=f"© 2026 {brand}. All rights reserved.",
            ),
        ]

        return AppLayout(
            title=brand,
            theme="light",
            blocks=blocks,
        )


def _extract_brand(prompt: str) -> str:
    """Try to find a product / brand name in the prompt."""
    import re

    # Look for patterns like "called X" or "named X" or "for X"
    patterns = [
        r"(?:called|named)\s+[\"']?(\w+)",
        r"(?:for|build|create)\s+(?:a\s+)?(?:\"|')?(\w{3,})",
    ]
    for pat in patterns:
        m = re.search(pat, prompt, re.IGNORECASE)
        if m:
            return m.group(1).capitalize()
    return "Valoric"


def _extract_tagline(prompt: str) -> str:
    """Derive a hero tagline from the prompt."""
    # Use the first sentence, trimmed
    first_sentence = prompt.split(".")[0].strip()
    if len(first_sentence) > 80:
        first_sentence = first_sentence[:77] + "..."
    if not first_sentence:
        return "Build something remarkable."
    return first_sentence
