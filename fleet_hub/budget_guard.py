"""Hard local budget & rate-limit gate protecting prepaid cash balances from accidental overspend."""

from __future__ import annotations

import threading
import time
from collections import deque
from typing import Any

from .config import RuntimeSecrets
from .db import FleetDB

SOFT_CAP_RATIO = 0.90  # Hard-stop at 90% of monthly credit budget (e.g. $9.00 of $10.00)
MAX_CALLS_PER_HOUR = 30
MAX_PROMPT_CHARS = 180_000
MAX_OUTPUT_TOKENS = 8192

_RATE_LOCK = threading.Lock()
_CALL_TIMESTAMPS: deque[float] = deque()


def reset_rate_limiter_for_tests() -> None:
    with _RATE_LOCK:
        _CALL_TIMESTAMPS.clear()


def compute_monthly_spend_usd(db: FleetDB, secrets: RuntimeSecrets) -> tuple[float, float, float]:
    """Return (used_usd, monthly_budget_usd, hard_stop_usd)."""
    ledger_used = 0.0
    for row in db.get_quota_ledger():
        if row.get("pool") == "paid_gemini_api":
            ledger_used = float(row.get("used_units") or 0.0)
            break
    ext_used = max(0.0, float(secrets.paid_api_external_used_usd or 0.0))
    total_used = ledger_used + ext_used

    configured_budget = float(secrets.paid_api_monthly_usd or 0.0)
    # Default safe credit cap for Pro is $10/mo if user hasn't explicitly calibrated
    budget_usd = configured_budget if configured_budget > 0 else (100.0 if secrets.plan_tier == "ultra" else 10.0)
    hard_stop_usd = round(budget_usd * SOFT_CAP_RATIO, 4)
    return round(total_used, 6), round(budget_usd, 4), hard_stop_usd


def check_budget_gate(
    db: FleetDB | None,
    secrets: RuntimeSecrets,
    *,
    prompt_chars: int = 0,
    record_call: bool = True,
) -> tuple[bool, str, dict[str, Any]]:
    """Enforce hard budget cap, hourly call rate limit, and prompt size guard."""
    if prompt_chars > MAX_PROMPT_CHARS:
        return (
            False,
            f"[门禁拦截] 单次输入 {prompt_chars:,} 字符超过安全上限 {MAX_PROMPT_CHARS:,}，已拒绝发送",
            {"reason": "prompt_too_large"},
        )

    now = time.monotonic()
    with _RATE_LOCK:
        while _CALL_TIMESTAMPS and (now - _CALL_TIMESTAMPS[0]) > 3600.0:
            _CALL_TIMESTAMPS.popleft()
        if len(_CALL_TIMESTAMPS) >= MAX_CALLS_PER_HOUR:
            return (
                False,
                f"[门禁拦截] 过去 1 小时付费 API 调用已达上限 ({MAX_CALLS_PER_HOUR} 次/小时)，已自动熔断防死循环",
                {"reason": "rate_limited", "calls_last_hour": len(_CALL_TIMESTAMPS)},
            )

    used_usd, budget_usd, hard_stop_usd = (
        compute_monthly_spend_usd(db, secrets)
        if db is not None
        else (float(secrets.paid_api_external_used_usd or 0.0), 10.0, 9.0)
    )
    if used_usd >= hard_stop_usd:
        if db is not None:
            db.add_event(
                "budget_guard",
                "BUDGET_TRIPPED",
                f"blocked call: used=${used_usd:.4f} >= hard_stop=${hard_stop_usd:.2f} (budget=${budget_usd:.2f})",
            )
        return (
            False,
            f"[门禁拦截] 本月已用 ${used_usd:.2f} 已触及 90% 熔断线 (${hard_stop_usd:.2f} / ${budget_usd:.2f})，已暂停调用保护预付余额",
            {"reason": "budget_exceeded", "used_usd": used_usd, "hard_stop_usd": hard_stop_usd},
        )

    if record_call:
        with _RATE_LOCK:
            _CALL_TIMESTAMPS.append(now)

    return (
        True,
        "ok",
        {"used_usd": used_usd, "budget_usd": budget_usd, "hard_stop_usd": hard_stop_usd},
    )


def record_paid_api_usage(db: FleetDB | None, est_usd: float, prompt_tokens: int, output_tokens: int) -> None:
    """Persist real token & estimated USD spend into the local ledger."""
    if db is None:
        return
    if est_usd > 0 or prompt_tokens > 0 or output_tokens > 0:
        db.increment_quota("paid_gemini_api", max(0.0, float(est_usd)))
        calls = int(db.get_meta("paid_api_calls", "0") or 0) + 1
        p_tok = int(db.get_meta("paid_api_prompt_tokens", "0") or 0) + max(0, int(prompt_tokens))
        o_tok = int(db.get_meta("paid_api_output_tokens", "0") or 0) + max(0, int(output_tokens))
        db.set_meta("paid_api_calls", str(calls))
        db.set_meta("paid_api_prompt_tokens", str(p_tok))
        db.set_meta("paid_api_output_tokens", str(o_tok))
