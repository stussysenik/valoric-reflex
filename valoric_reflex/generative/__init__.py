"""Generative UI subsystem - the onion-layer architecture for AI-powered app generation.

Layer 4 (Core):      LLM clients (OpenAI / Anthropic) + Instructor structured output
Layer 3 (Orchestrate): LangGraph-style generators that produce Pydantic models
Layer 2 (Bridge):     Reflex state that maps Pydantic models directly to UI components
Layer 1 (Front):       Product shell - landing, gallery, generator, showcase

The key insight: a single Pydantic model defines what the LLM must output
AND how Reflex renders it. Zero translation layers.
"""
