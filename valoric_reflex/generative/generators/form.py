"""Offline generator for form-based app layouts."""

from __future__ import annotations

from ..models import (
    AppLayout,
    CTABlock,
    FeatureCard,
    FooterBlock,
    FormBlock,
    FormFieldBlock,
    NavBlock,
)


class FormGenerator:
    """Produces a complete form-based :class:`AppLayout` offline.

    Detects keywords in the prompt to choose an appropriate form template
    (signup, contact, survey, etc.).
    """

    def generate(self, prompt: str) -> AppLayout:
        """Build a form layout from *prompt*."""
        prompt_lower = prompt.lower()
        brand = _extract_brand(prompt)

        # Choose template by keyword
        if "contact" in prompt_lower:
            form_block = self._contact_form()
        elif "signup" in prompt_lower or "register" in prompt_lower:
            form_block = self._signup_form()
        elif "survey" in prompt_lower or "feedback" in prompt_lower:
            form_block = self._survey_form()
        else:
            form_block = self._generic_form()

        blocks = [
            NavBlock(
                brand=brand,
                links=["Home", "About", "Contact"],
            ),
            form_block,
            CTABlock(
                headline="Need help?",
                subtext="Our team is available 24/7 to assist you.",
                button_text="Contact Support",
            ),
            FooterBlock(
                copyright=f"© 2026 {brand}",
            ),
        ]

        return AppLayout(
            title=f"{brand} - Form",
            theme="light",
            blocks=blocks,
        )

    # ------------------------------------------------------------------
    # Form templates
    # ------------------------------------------------------------------

    @staticmethod
    def _contact_form() -> FormBlock:
        return FormBlock(
            title="Contact Us",
            submit_label="Send Message",
            fields=[
                FormFieldBlock(field_type="text", label="Full Name", placeholder="Jane Doe", required=True),
                FormFieldBlock(field_type="email", label="Email", placeholder="jane@example.com", required=True),
                FormFieldBlock(field_type="select", label="Subject", options=["General", "Sales", "Support", "Partnership"]),
                FormFieldBlock(field_type="textarea", label="Message", placeholder="How can we help?", required=True),
            ],
        )

    @staticmethod
    def _signup_form() -> FormBlock:
        return FormBlock(
            title="Create Your Account",
            submit_label="Sign Up",
            fields=[
                FormFieldBlock(field_type="text", label="Full Name", placeholder="Jane Doe", required=True),
                FormFieldBlock(field_type="email", label="Email", placeholder="jane@example.com", required=True),
                FormFieldBlock(field_type="password", label="Password", placeholder="At least 8 characters", required=True),
                FormFieldBlock(field_type="select", label="Role", options=["Developer", "Designer", "Product", "Other"]),
            ],
        )

    @staticmethod
    def _survey_form() -> FormBlock:
        return FormBlock(
            title="We'd Love Your Feedback",
            submit_label="Submit Feedback",
            fields=[
                FormFieldBlock(field_type="text", label="Name", placeholder="Optional"),
                FormFieldBlock(field_type="select", label="How did you hear about us?", options=["Search", "Social", "Friend", "Other"]),
                FormFieldBlock(field_type="number", label="Rating (1-10)", placeholder="10"),
                FormFieldBlock(field_type="textarea", label="Comments", placeholder="Tell us more..."),
            ],
        )

    @staticmethod
    def _generic_form() -> FormBlock:
        return FormBlock(
            title="Get Started",
            submit_label="Submit",
            fields=[
                FormFieldBlock(field_type="text", label="Name", placeholder="Your name", required=True),
                FormFieldBlock(field_type="email", label="Email", placeholder="you@example.com", required=True),
                FormFieldBlock(field_type="textarea", label="Details", placeholder="Tell us about your needs"),
            ],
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
