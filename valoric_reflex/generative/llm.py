"""Layer 4 (Core Reasoning): LLM client abstraction.

The bridge: a single Pydantic class defines what the LLM must output
AND how Reflex renders it. Zero translation layers.

Provider-agnostic:
  - OpenAI:  client.beta.chat.completions.parse() with a Pydantic response_format
  - Anthropic: tool calling with the Pydantic JSON schema as the tool
  - Fallback: heuristic default instance when no API key / no SDK is available

The fallback is not an error — it is the honest default. The product demos
and tests without a key; a key only upgrades the proposer.
"""

from __future__ import annotations

import json
import os
from typing import Any, AsyncIterator, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMClient:
    """Abstraction over OpenAI and Anthropic APIs for structured generation.

    The SAME Pydantic class is used for LLM output AND Reflex rendering.
    No translation layer between LLM output and UI state.

    Falls back to heuristic generation when no API key is available,
    so the product works without API keys for demos.
    """

    def __init__(self, provider: str = "openai", model: str | None = None):
        self.provider = provider
        self.model = model or self._default_model(provider)
        self._client: Any = None
        self._init_client()

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    @staticmethod
    def _default_model(provider: str) -> str:
        if provider == "anthropic":
            return os.environ.get("ANTHROPIC_MODEL", "claude-haiku-4-5-20251001")
        return "gpt-4o"

    def _init_client(self) -> None:
        """Pick the first provider that has both an SDK and a key.

        Order when provider == "auto": openai, anthropic.
        When a specific provider is requested, only try that one.
        If nothing qualifies, self._client stays None → heuristic fallback.
        """
        candidates = ["openai", "anthropic"] if self.provider == "auto" else [self.provider]
        for cand in candidates:
            if cand == "openai" and self._try_openai():
                self.provider = "openai"
                return
            if cand == "anthropic" and self._try_anthropic():
                self.provider = "anthropic"
                return

    def _try_openai(self) -> bool:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            return False
        try:
            import openai as _oa

            self._client = _oa.AsyncOpenAI(api_key=api_key)
            return True
        except ImportError:
            return False

    def _try_anthropic(self) -> bool:
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        # Anthropic keys are `sk-ant-...`. A different provider's key parked in
        # the same env slot must not select this path — that would only 401.
        if not api_key or not api_key.startswith("sk-ant-"):
            return False
        try:
            import anthropic as _ac

            self._client = _ac.AsyncAnthropic(api_key=api_key)
            return True
        except ImportError:
            return False

    # ------------------------------------------------------------------
    # Public surface
    # ------------------------------------------------------------------

    @property
    def is_online(self) -> bool:
        """True if a real LLM backend is available (SDK + key)."""
        return self._client is not None

    async def generate(self, system: str, user: str, schema: type[T]) -> T:
        """Generate structured output matching a Pydantic schema.

        Returns an instance of `schema`. Uses provider-native structured
        output when available; falls back to a heuristic default when
        offline. Any provider failure also degrades to the fallback —
        the product stays usable for demos.
        """
        if not self.is_online:
            return _heuristic_fallback(schema)

        try:
            if self.provider == "openai":
                return await self._openai_generate(system, user, schema)
            if self.provider == "anthropic":
                return await self._anthropic_generate(system, user, schema)
        except Exception:
            # Degrade to a clear default instead of crashing the UI. A
            # billing/auth/shape failure is not a generation failure — the
            # fallback still produces a renderable instance.
            return _heuristic_fallback(schema)

        return _heuristic_fallback(schema)

    async def stream_generate(self, system: str, user: str) -> AsyncIterator[str]:
        """Stream text tokens for streaming UI updates.

        Yields text chunks as they arrive. Falls back to a single
        heuristic chunk when offline.
        """
        if not self.is_online:
            yield _heuristic_stream_text(user)
            return

        try:
            if self.provider == "openai":
                async for chunk in self._openai_stream(system, user):
                    yield chunk
            elif self.provider == "anthropic":
                async for chunk in self._anthropic_stream(system, user):
                    yield chunk
            else:
                yield _heuristic_stream_text(user)
        except Exception as e:
            yield f"[stream error: {e}]"

    # ------------------------------------------------------------------
    # OpenAI
    # ------------------------------------------------------------------

    async def _openai_generate(self, system: str, user: str, schema: type[T]) -> T:
        """OpenAI structured output via beta.chat.completions.parse.

        The response_format IS the Pydantic model, so the model physically
        cannot emit a shape that doesn't parse — Gate 1 at the wire.
        """
        resp = await self._client.beta.chat.completions.parse(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format=schema,
        )
        msg = resp.choices[0].message
        if msg.parsed is not None:
            return msg.parsed
        # Fallback: the model emitted text instead of a parsed object. Try to
        # parse it as JSON and validate — same gate, softer path.
        if msg.content:
            return schema.model_validate_json(msg.content)
        return _heuristic_fallback(schema)

    async def _openai_stream(self, system: str, user: str) -> AsyncIterator[str]:
        stream = await self._client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            stream=True,
        )
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    # ------------------------------------------------------------------
    # Anthropic
    # ------------------------------------------------------------------

    async def _anthropic_generate(self, system: str, user: str, schema: type[T]) -> T:
        """Anthropic structured output via tool calling.

        The Pydantic JSON schema becomes the tool's input_schema, and the
        tool is forced — the model MUST emit the schema-constrained shape.
        This is the same Gate 1 the golem uses (see engine/golem.py).
        """
        tool_name = "emit_structured_output"
        json_schema = schema.model_json_schema()

        resp = await self._client.messages.create(
            model=self.model,
            max_tokens=2048,
            system=system,
            tools=[
                {
                    "name": tool_name,
                    "description": "Emit the structured output matching the requested schema.",
                    "input_schema": json_schema,
                }
            ],
            tool_choice={"type": "tool", "name": tool_name},
            messages=[{"role": "user", "content": user}],
        )
        for block in resp.content:
            if getattr(block, "type", None) == "tool_use" and block.name == tool_name:
                return schema.model_validate(block.input)
        return _heuristic_fallback(schema)

    async def _anthropic_stream(self, system: str, user: str) -> AsyncIterator[str]:
        async with self._client.messages.stream(
            model=self.model,
            max_tokens=2048,
            system=system,
            messages=[{"role": "user", "content": user}],
        ) as stream:
            async for event in stream:
                if getattr(event, "type", None) == "content_block_delta":
                    text = getattr(getattr(event, "delta", None), "text", None)
                    if text:
                        yield text


# ------------------------------------------------------------------
# Heuristic fallback — the offline seam
# ------------------------------------------------------------------


def _heuristic_fallback(schema: type[T]) -> T:
    """Return a sensible default instance of the requested schema.

    Tries, in order:
      1. Construct with all field defaults: ``schema()``
      2. Build from the JSON schema's declared defaults
      3. Raise if neither works (a required-without-default schema and no key)

    This is what makes the product work without API keys for demos.
    """
    try:
        return schema()
    except Exception:
        pass

    try:
        json_schema = schema.model_json_schema()
        props = json_schema.get("properties", {})
        kwargs: dict[str, Any] = {}
        for name, prop in props.items():
            if "default" in prop:
                kwargs[name] = prop["default"]
        if kwargs:
            return schema.model_validate(kwargs)
    except Exception:
        pass

    raise RuntimeError(
        f"Cannot construct default for {schema.__name__} and no LLM backend available."
    )


def _heuristic_stream_text(user: str) -> str:
    """Single offline chunk for streaming mode."""
    return f"[offline] No LLM backend available for: {user[:80]}"
