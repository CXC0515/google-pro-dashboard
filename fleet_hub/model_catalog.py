"""Centralized model catalog and pricing table (single source of truth)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ModelPricing:
    input_per_1m_usd: float
    output_per_1m_usd: float

    def estimate_usd(self, prompt_tokens: int, output_tokens: int) -> float:
        return (
            max(0, prompt_tokens) * self.input_per_1m_usd
            + max(0, output_tokens) * self.output_per_1m_usd
        ) / 1_000_000.0


DEFAULT_MODELS: dict[str, str] = {
    "coding_claude": "antigravity/claude-opus-5-5",
    "triage_claude": "antigravity/claude-sonnet-5-5",
    "coding_gemini": "antigravity/gemini-4-neon",
    "triage_gemini": "antigravity/gemini-3.8-flash",
    "vertex_default": "gemini-3-flash-preview",
    "paid_api_default": "gemini-3-flash-preview",
}

DEFAULT_PRICING: dict[str, ModelPricing] = {
    "gemini-3-flash-preview": ModelPricing(0.30, 2.50),
    "gemini-3.1-pro-preview": ModelPricing(1.25, 10.00),
    "gemini-2.5-flash": ModelPricing(0.30, 2.50),
    "gemini-2.5-pro": ModelPricing(1.25, 10.00),
}

VERTEX_MODEL_OPTIONS: tuple[tuple[str, str, str], ...] = (
    ("gemini-3-flash-preview", "Gemini 3 Flash Preview（高速省赠金）", "Gemini 3 Flash Preview (Fast)"),
    ("gemini-3.1-pro-preview", "Gemini 3.1 Pro Preview（深度审计）", "Gemini 3.1 Pro Preview (Deep Audit)"),
)


def load_model_catalog(rules_path: str = "") -> dict[str, str]:
    """Return model role mappings, allowing local overrides via rules.local.json."""
    merged = dict(DEFAULT_MODELS)
    candidates = (
        [Path(rules_path).expanduser()]
        if rules_path
        else [Path.home() / ".config" / "google-pro-dashboard" / "rules.local.json"]
    )
    for path in candidates:
        try:
            if not path.is_file():
                continue
            loaded = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(loaded, dict) and isinstance(loaded.get("models"), dict):
            for k, v in loaded["models"].items():
                if isinstance(k, str) and isinstance(v, str) and v.strip():
                    merged[k.strip()] = v.strip()
            break
    return merged


def estimate_model_cost_usd(model: str, prompt_tokens: int, output_tokens: int) -> float:
    """Estimate USD cost for a given model name using published blended rates."""
    clean = str(model or "").strip().lower()
    pricing = DEFAULT_PRICING.get(clean, ModelPricing(0.30, 2.50))
    return pricing.estimate_usd(prompt_tokens, output_tokens)
