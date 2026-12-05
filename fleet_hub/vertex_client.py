"""Zero-dependency Vertex AI ADC client using local gcloud credentials (no prepay gate)."""

from __future__ import annotations

import json
import subprocess
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .budget_guard import MAX_OUTPUT_TOKENS, check_budget_gate, record_paid_api_usage
from .config import RuntimeSecrets, resolve_tool_bin
from .db import FleetDB
from .model_catalog import estimate_model_cost_usd

_TOKEN_LOCK = threading.Lock()
_CACHED_TOKEN: tuple[str, float] = ("", 0.0)
_CACHED_PROJECT: tuple[str, float] = ("", 0.0)
_TOKEN_TTL_SEC = 2400.0
_PROJECT_TTL_SEC = 300.0


def _gcloud_bin() -> Path | None:
    return resolve_tool_bin(
        "gcloud",
        extra_candidates=(
            Path("/opt/homebrew/bin/gcloud"),
            Path("/usr/local/bin/gcloud"),
        ),
    )


def detect_vertex_project(secrets: RuntimeSecrets | None = None) -> str:
    """Return configured VERTEX_PROJECT_ID or active gcloud default project."""
    global _CACHED_PROJECT
    if secrets is not None and secrets.vertex_project_id.strip():
        return secrets.vertex_project_id.strip()
    now = time.monotonic()
    with _TOKEN_LOCK:
        if _CACHED_PROJECT[0] and (now - _CACHED_PROJECT[1]) < _PROJECT_TTL_SEC:
            return _CACHED_PROJECT[0]
    gcloud = _gcloud_bin()
    if gcloud is None:
        return ""
    try:
        proc = subprocess.run(
            [str(gcloud), "config", "get-value", "project"],
            capture_output=True,
            text=True,
            timeout=6,
        )
        proj = proc.stdout.strip() if proc.returncode == 0 else ""
        if proj == "(unset)":
            proj = ""
    except (subprocess.SubprocessError, OSError):
        proj = ""
    with _TOKEN_LOCK:
        _CACHED_PROJECT = (proj, now)
    return proj


def get_adc_access_token(force_refresh: bool = False) -> tuple[str, str]:
    """Fetch a short-lived OAuth2 bearer token via gcloud ADC without ever logging it."""
    global _CACHED_TOKEN
    now = time.monotonic()
    if not force_refresh:
        with _TOKEN_LOCK:
            if _CACHED_TOKEN[0] and (now - _CACHED_TOKEN[1]) < _TOKEN_TTL_SEC:
                return _CACHED_TOKEN[0], ""
    gcloud = _gcloud_bin()
    if gcloud is None:
        return "", "gcloud CLI not installed"
    try:
        proc = subprocess.run(
            [str(gcloud), "auth", "application-default", "print-access-token"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (subprocess.SubprocessError, OSError) as exc:
        return "", f"gcloud ADC invocation failed: {exc}"
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "ADC unavailable").strip().splitlines()[-1][:180]
        return "", err
    tok = proc.stdout.strip()
    if not tok:
        return "", "empty ADC token"
    with _TOKEN_LOCK:
        _CACHED_TOKEN = (tok, now)
    return tok, ""


def probe_vertex_adc_ready(secrets: RuntimeSecrets | None = None) -> dict[str, Any]:
    """Zero-cost local check for Vertex AI ADC readiness."""
    gcloud = _gcloud_bin()
    adc_file = Path.home() / ".config" / "gcloud" / "application_default_credentials.json"
    try:
        adc_exists = adc_file.is_file()
    except OSError:
        adc_exists = False
    project_id = detect_vertex_project(secrets) if (gcloud is not None or (secrets and secrets.vertex_project_id)) else ""
    model = (secrets.vertex_model if secrets and secrets.vertex_model else "gemini-3-flash-preview")
    location = (secrets.vertex_location if secrets and secrets.vertex_location else "global")
    ready = bool(gcloud is not None and adc_exists and project_id)
    return {
        "ready": ready,
        "gcloud_installed": gcloud is not None,
        "adc_present": adc_exists,
        "project_id": project_id,
        "location": location,
        "model": model,
    }


def vertex_generate_content(
    prompt: str,
    *,
    secrets: RuntimeSecrets | None = None,
    db: FleetDB | None = None,
    model: str = "",
    project_id: str = "",
    location: str = "",
    json_mode: bool = False,
    temperature: float = 0.2,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """Call Vertex AI Gemini publisher endpoint via ADC (guarded by hard local budget gate)."""
    if secrets is not None:
        gate_ok, gate_msg, gate_meta = check_budget_gate(db, secrets, prompt_chars=len(prompt))
        if not gate_ok:
            return {"ok": False, "error": gate_msg, "gated": True, **gate_meta}
    proj = project_id.strip() or detect_vertex_project(secrets)
    if not proj:
        return {"ok": False, "error": "Vertex AI project_id not configured (run `gcloud config set project <ID>`)"}
    loc = location.strip() or (secrets.vertex_location if secrets and secrets.vertex_location else "global")
    use_model = model.strip() or (secrets.vertex_model if secrets and secrets.vertex_model else "gemini-3-flash-preview")
    tok, tok_err = get_adc_access_token()
    if not tok:
        return {"ok": False, "error": f"ADC token unavailable: {tok_err}"}

    host = "aiplatform.googleapis.com" if loc == "global" else f"{loc}-aiplatform.googleapis.com"
    url = f"https://{host}/v1/projects/{proj}/locations/{loc}/publishers/google/models/{use_model}:generateContent"
    gen_cfg: dict[str, Any] = {"temperature": temperature, "maxOutputTokens": MAX_OUTPUT_TOKENS}
    if json_mode:
        gen_cfg["responseMimeType"] = "application/json"
    body = json.dumps(
        {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": gen_cfg,
        },
        ensure_ascii=False,
    ).encode("utf-8")

    proxy = secrets.fleet_proxy.strip() if secrets and secrets.fleet_proxy else ""
    handlers = [urllib.request.ProxyHandler({"http": proxy, "https": proxy})] if proxy else []
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {tok}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with opener.open(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        return {"ok": False, "error": f"Vertex HTTP {exc.code}: {detail}"}
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return {"ok": False, "error": f"Vertex request failed: {exc}"}

    candidates = payload.get("candidates") or []
    parts = ((candidates[0].get("content") or {}).get("parts") or []) if candidates else []
    text = "".join(str(p.get("text") or "") for p in parts if isinstance(p, dict)).strip()
    usage = payload.get("usageMetadata") or {}
    p_tok = int(usage.get("promptTokenCount") or 0)
    o_tok = int(usage.get("candidatesTokenCount") or 0) + int(usage.get("thoughtsTokenCount") or 0)
    est_usd = estimate_model_cost_usd(use_model, p_tok, o_tok)
    record_paid_api_usage(db, est_usd, p_tok, o_tok, secrets=secrets)
    return {
        "ok": True,
        "text": text,
        "model": use_model,
        "provider": "vertex_adc",
        "project_id": proj,
        "location": loc,
        "prompt_tokens": p_tok,
        "output_tokens": o_tok,
        "estimated_usd": est_usd,
    }


def gemini_api_generate_content(
    prompt: str,
    *,
    secrets: RuntimeSecrets,
    db: FleetDB | None = None,
    model: str = "",
    json_mode: bool = False,
    temperature: float = 0.2,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """Call AI Studio Paid Gemini API (guarded by hard local 90% budget & hourly rate gate)."""
    if not secrets.paid_api_enabled:
        return {"ok": False, "error": "GEMINI_PAID_API_KEY 未配置"}
    gate_ok, gate_msg, gate_meta = check_budget_gate(db, secrets, prompt_chars=len(prompt))
    if not gate_ok:
        return {"ok": False, "error": gate_msg, "gated": True, **gate_meta}

    use_model = model.strip() or secrets.gemini_triage_model or "gemini-3.8-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{use_model}:generateContent?key={secrets.gemini_paid_api_key}"
    gen_cfg: dict[str, Any] = {"temperature": temperature, "maxOutputTokens": MAX_OUTPUT_TOKENS}
    if json_mode:
        gen_cfg["responseMimeType"] = "application/json"
    body = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": gen_cfg,
        },
        ensure_ascii=False,
    ).encode("utf-8")

    proxy = secrets.fleet_proxy.strip() if secrets.fleet_proxy else ""
    handlers = [urllib.request.ProxyHandler({"http": proxy, "https": proxy})] if proxy else []
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with opener.open(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        return {"ok": False, "error": f"Gemini API HTTP {exc.code}: {detail}"}
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        return {"ok": False, "error": f"Gemini API request failed: {exc}"}

    candidates = payload.get("candidates") or []
    parts = ((candidates[0].get("content") or {}).get("parts") or []) if candidates else []
    text = "".join(str(p.get("text") or "") for p in parts if isinstance(p, dict)).strip()
    usage = payload.get("usageMetadata") or {}
    p_tok = int(usage.get("promptTokenCount") or 0)
    o_tok = int(usage.get("candidatesTokenCount") or 0) + int(usage.get("thoughtsTokenCount") or 0)
    est_usd = estimate_model_cost_usd(use_model, p_tok, o_tok)
    record_paid_api_usage(db, est_usd, p_tok, o_tok, secrets=secrets)
    return {
        "ok": True,
        "text": text,
        "model": use_model,
        "provider": "gemini_paid_api",
        "prompt_tokens": p_tok,
        "output_tokens": o_tok,
        "estimated_usd": est_usd,
    }
