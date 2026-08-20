"""Authentication pages for Valoric Studio.

Login and signup pages matching the monochrome aesthetic of the landing page.
Uses design tokens from valoric_reflex.landing.
"""

from __future__ import annotations

import reflex as rx

from valoric_reflex.auth import AuthState
from valoric_reflex.landing import (
    ACCENT,
    ACCENT_LIGHT,
    ALIVE,
    BG,
    BORDER,
    DANGER,
    GOLEM,
    R_FULL,
    R_L,
    R_M,
    SURFACE,
    SURFACE_2,
    SURFACE_3,
    TEXT,
    TEXT_DIM,
    TEXT_FAINT,
)


# ----------------------------------------------------------------------
# Shared layout
# ----------------------------------------------------------------------
def _auth_layout(title: str, subtitle: str, children: list) -> rx.Component:
    """Centered auth card on the standard background."""
    return rx.box(
        rx.vstack(
            # Logo mark
            rx.hstack(
                rx.box(
                    width="28px",
                    height="28px",
                    background_color=ACCENT,
                    border_radius=R_M,
                ),
                rx.text("Valoric", size="3", font_weight="700", color=TEXT),
                spacing="2",
                align_items="center",
                justify_content="center",
            ),
            rx.heading(title, size="6", color=TEXT, font_weight="700"),
            rx.text(subtitle, size="2", color=TEXT_DIM),
            # Card
            rx.card(
                rx.vstack(
                    *children,
                    spacing="3",
                    width="100%",
                    align_items="stretch",
                ),
                background_color=SURFACE,
                border=f"1px solid {BORDER}",
                border_radius=R_L,
                padding="28px",
                width="100%",
            ),
            spacing="4",
            align_items="center",
            width="100%",
            max_width="380px",
        ),
        display="flex",
        justify_content="center",
        align_items="center",
        min_height="100vh",
        background_color=BG,
        padding="24px",
    )


# ----------------------------------------------------------------------
# Login page
# ----------------------------------------------------------------------
def login_page() -> rx.Component:
    """Email/password login form."""
    return _auth_layout(
        "Welcome back",
        "Sign in to your Valoric Studio account",
        [
            rx.input(
                placeholder="Email",
                value=AuthState.email,
                on_change=AuthState.set_email,
                type="email",
                background_color=BG,
                border=f"1px solid {BORDER}",
                border_radius=R_M,
                padding="10px 14px",
                color=TEXT,
                width="100%",
            ),
            rx.input(
                placeholder="Password",
                value=AuthState.password,
                on_change=AuthState.set_password,
                type="password",
                background_color=BG,
                border=f"1px solid {BORDER}",
                border_radius=R_M,
                padding="10px 14px",
                color=TEXT,
                width="100%",
            ),
            rx.cond(
                AuthState.auth_error != "",
                rx.text(
                    AuthState.auth_error,
                    size="1",
                    color=DANGER,
                    width="100%",
                ),
            ),
            rx.button(
                "Sign In",
                on_click=AuthState.login,
                background_color=ACCENT,
                color="#FFFFFF",
                border_radius=R_M,
                padding="10px 24px",
                font_weight="600",
                width="100%",
            ),
            rx.hstack(
                rx.text(
                    "Don't have an account?",
                    size="2",
                    color=TEXT_DIM,
                ),
                rx.link(
                    "Sign up",
                    href="/signup",
                    color=ACCENT,
                    font_weight="600",
                    size="2",
                ),
                spacing="1",
                justify_content="center",
            ),
        ],
    )


# ----------------------------------------------------------------------
# Signup page
# ----------------------------------------------------------------------
def signup_page() -> rx.Component:
    """Email/password signup form with confirm password."""
    return _auth_layout(
        "Create account",
        "Start building with Valoric Studio",
        [
            rx.input(
                placeholder="Email",
                value=AuthState.email,
                on_change=AuthState.set_email,
                type="email",
                background_color=BG,
                border=f"1px solid {BORDER}",
                border_radius=R_M,
                padding="10px 14px",
                color=TEXT,
                width="100%",
            ),
            rx.input(
                placeholder="Password",
                value=AuthState.password,
                on_change=AuthState.set_password,
                type="password",
                background_color=BG,
                border=f"1px solid {BORDER}",
                border_radius=R_M,
                padding="10px 14px",
                color=TEXT,
                width="100%",
            ),
            rx.input(
                placeholder="Confirm password",
                value=AuthState.confirm_password,
                on_change=AuthState.set_confirm_password,
                type="password",
                background_color=BG,
                border=f"1px solid {BORDER}",
                border_radius=R_M,
                padding="10px 14px",
                color=TEXT,
                width="100%",
            ),
            rx.cond(
                AuthState.auth_error != "",
                rx.text(
                    AuthState.auth_error,
                    size="1",
                    color=DANGER,
                    width="100%",
                ),
            ),
            rx.button(
                "Create Account",
                on_click=AuthState.signup,
                background_color=ACCENT,
                color="#FFFFFF",
                border_radius=R_M,
                padding="10px 24px",
                font_weight="600",
                width="100%",
            ),
            rx.hstack(
                rx.text(
                    "Already have an account?",
                    size="2",
                    color=TEXT_DIM,
                ),
                rx.link(
                    "Sign in",
                    href="/login",
                    color=ACCENT,
                    font_weight="600",
                    size="2",
                ),
                spacing="1",
                justify_content="center",
            ),
        ],
    )
