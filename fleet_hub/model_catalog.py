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
    "gemini-4-neon": ModelPricing(1.50, 12.00),
    "gemini-4-hydrogen": ModelPricing(1.25, 10.00),
    "gemini-4-carbon": ModelPricing(1.25, 10.00),
    "gemini-3.8-flash": ModelPricing(0.30, 2.50),
    "gemini-3.7-flash": ModelPricing(0.30, 2.50),
    "gemini-3.6-flash": ModelPricing(0.30, 2.50),
    "gemini-3.5-flash": ModelPricing(0.25, 2.00),
    "gemini-3-flash-preview": ModelPricing(0.30, 2.50),
    "gemini-3.1-pro-preview": ModelPricing(1.25, 10.00),
    "gemini-pro-latest": ModelPricing(1.25, 10.00),
    "gemini-flash-latest": ModelPricing(0.30, 2.50),
    "gemini-2.5-flash": ModelPricing(0.30, 2.50),
    "gemini-2.5-pro": ModelPricing(1.25, 10.00),
}

TRIAGE_MODEL_OPTIONS: tuple[tuple[str, str, str], ...] = (
    ("gemini-3.8-flash", "Gemini 3.8 Flash（推荐，高速省赠金）", "Gemini 3.8 Flash (Recommended)"),
    ("gemini-3.5-flash", "Gemini 3.5 Flash（2.9s 极速最省）", "Gemini 3.5 Flash (Ultra Fast)"),
    ("gemini-3.6-flash", "Gemini 3.6 Flash（3.3s）", "Gemini 3.6 Flash"),
    ("gemini-3.7-flash", "Gemini 3.7 Flash（5.1s）", "Gemini 3.7 Flash"),
    ("gemini-3-flash-preview", "Gemini 3 Flash Preview", "Gemini 3 Flash Preview"),
    ("gemini-flash-latest", "Gemini Flash Latest（自动最新）", "Gemini Flash Latest"),
)

PAID_API_MODEL_OPTIONS: tuple[tuple[str, str, str], ...] = (
    ("gemini-4-neon", "Gemini 4 Neon（实测 4s，旗舰主力）", "Gemini 4 Neon (Flagship)"),
    ("gemini-4-hydrogen", "Gemini 4 Hydrogen（实测 4s）", "Gemini 4 Hydrogen"),
    ("gemini-4-carbon", "Gemini 4 Carbon（实测 5.7s）", "Gemini 4 Carbon"),
    ("gemini-3.8-flash", "Gemini 3.8 Flash（实测 4.3s，高速省赠金）", "Gemini 3.8 Flash (Fast)"),
    ("gemini-3.7-flash", "Gemini 3.7 Flash（实测 5.1s）", "Gemini 3.7 Flash"),
    ("gemini-3.6-flash", "Gemini 3.6 Flash（实测 3.3s）", "Gemini 3.6 Flash"),
    ("gemini-3.5-flash", "Gemini 3.5 Flash（实测 2.9s 极速）", "Gemini 3.5 Flash (Ultra Fast)"),
    ("gemini-3.1-pro-preview", "Gemini 3.1 Pro Preview（实测 5.2s）", "Gemini 3.1 Pro Preview"),
    ("gemini-3-flash-preview", "Gemini 3 Flash Preview（实测 4.5s）", "Gemini 3 Flash Preview"),
    ("gemini-pro-latest", "Gemini Pro Latest（自动最新 Pro）", "Gemini Pro Latest"),
    ("gemini-flash-latest", "Gemini Flash Latest（自动最新 Flash）", "Gemini Flash Latest"),
)

VERTEX_MODEL_OPTIONS: tuple[tuple[str, str, str], ...] = (
    ("gemini-3.8-flash", "Gemini 3.8 Flash（实测可用，主力高速）", "Gemini 3.8 Flash (Verified Fast)"),
    ("gemini-4-neon", "Gemini 4 Neon（旗舰推理，高峰可能限流）", "Gemini 4 Neon (Flagship)"),
    ("gemini-3.7-flash", "Gemini 3.7 Flash（实测可用）", "Gemini 3.7 Flash (Verified)"),
    ("gemini-3.5-flash", "Gemini 3.5 Flash（实测 3s 极速）", "Gemini 3.5 Flash (Ultra Fast)"),
    ("gemini-3.1-pro-preview", "Gemini 3.1 Pro Preview（实测可用，深度审计）", "Gemini 3.1 Pro Preview (Deep Audit)"),
    ("gemini-3-flash-preview", "Gemini 3 Flash Preview（实测可用，稳定省赠金）", "Gemini 3 Flash Preview (Stable)"),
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
