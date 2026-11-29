"""Clean account-switching helper for decoupled Google AI Pro / Ultra transitions."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .config import PLAN_PRESETS, STATE_DIR, save_settings_patch
from .db import FleetDB
from .telemetry import invalidate_telemetry_cache

ACCOUNT_META_KEYS = (
    "telemetry_agy_json",
    "telemetry_agy_lens_json",
    "telemetry_colab_json",
    "telemetry_gflow_json",
    "telemetry_gcp_credits_json",
    "telemetry_storage_json",
)


def _cookie_candidates() -> list[Path]:
    home = Path.home()
    return [
        home / ".config" / "google-pro-dashboard" / "gflow_cookies.json",
        home / ".config" / "ultra-maximizer" / "gflow_cookies.json",
        home / ".config" / "fleet-hub" / "gflow_cookies.json",
        STATE_DIR / "gflow_cookies.json",
    ]


def switch_account(
    db: FleetDB,
    wipe_cookies: bool = True,
    plan_tier: str = "",
    dry_run: bool = False,
) -> dict[str, Any]:
    """Clear stale per-account telemetry snapshots and cookie caches without touching code."""
    cleared_meta: list[str] = []
    removed_files: list[str] = []
    plan_updated = ""

    for key in ACCOUNT_META_KEYS:
        if db.get_meta(key, ""):
            cleared_meta.append(key)
            if not dry_run:
                db.set_meta(key, "")

    if wipe_cookies:
        for path in _cookie_candidates():
            if path.exists():
                removed_files.append(str(path))
                if not dry_run:
                    path.unlink(missing_ok=True)

    normalized_tier = plan_tier.strip().lower()
    if normalized_tier in PLAN_PRESETS:
        plan_updated = normalized_tier
        if not dry_run:
            save_settings_patch({"PLAN_TIER": normalized_tier})

    if not dry_run:
        invalidate_telemetry_cache()

    next_steps = [
        "1. 在 Antigravity IDE 中退出旧账号并登录新的 Google 账号",
        "2. 终端执行 `colab usage` 触发 OAuth 登录绑定新账号的 Colab 200 CU",
        "3. 终端执行 `pro gcp-login` 并 `pro sync-gcp-credits` 刷新新账号 GCP 赠金",
        "4. 如需监控 Flow 积分，执行 `gflow auth login`",
        "5. 执行 `pro doctor` 与 `pro status` 验证全部探针已切换到新账号",
    ]

    return {
        "ok": True,
        "dry_run": dry_run,
        "cleared_meta_keys": cleared_meta,
        "removed_cookie_files": removed_files,
        "plan_tier_updated": plan_updated,
        "next_steps": next_steps,
    }
