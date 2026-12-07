"""Task triage & monthly quota harvester (Zero-Token rules + optional Paid Gemini API)."""

from __future__ import annotations

import json
import re
import shutil
import urllib.error
import urllib.request
from datetime import datetime
from typing import Any

from .budget_guard import check_budget_gate
from .config import RuntimeSecrets
from .db import FleetDB
from .model_catalog import estimate_model_cost_usd
from .vertex_client import probe_vertex_adc_ready, vertex_generate_content

DEFAULT_RED_ZONE_KEYWORDS = (
    "pg_dump",
    "drop table",
    "terraform apply",
    "gh workflow run",
    "git push --force",
    "production deploy",
    "正式发布",
)

DEFAULT_COLAB_KEYWORDS = ("whisper", "ocr", "sdxl", "cuda", "colab", "gpu", "批量渲染", "微调")
DEFAULT_FLOW_KEYWORDS = ("veo", "genie", "gflow", "imagen", "宣传片", "海报")
DEFAULT_GREEN_ZONE_PROJECTS = ("test", "sandbox", "playground", "study", "notes")
DEFAULT_GREEN_ZONE_KEYWORDS = ("总结", "讲解", "教程", "笔记", "科普", "翻译", "html", "例题", "练习", "summary", "tutorial", "guide", "notes")
_NON_GREEN_CODE_KEYWORDS = ("重构", "refactor", "delete", "删除", "清理", "cleanup", "重命名", "批量", "migrate", "迁移", "deploy", "部署")


def load_custom_rules(rules_path: str = "") -> dict[str, tuple[str, ...]]:
    """Load optional local keyword overrides from rules.local.json without hardcoding private workflows."""
    from pathlib import Path

    candidates = [Path(rules_path).expanduser()] if rules_path else [
        Path.home() / ".config" / "google-pro-dashboard" / "rules.local.json",
    ]
    data: dict[str, Any] = {}
    for p in candidates:
        if p.exists() and p.is_file():
            try:
                loaded = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    data = loaded
                    break
            except (OSError, json.JSONDecodeError):
                pass

    def _merge(defaults: tuple[str, ...], key: str) -> tuple[str, ...]:
        extra = data.get(key)
        if isinstance(extra, list):
            merged = list(defaults)
            for item in extra:
                s = str(item).strip().lower()
                if s and s not in merged:
                    merged.append(s)
            return tuple(merged)
        return defaults

    return {
        "red_zone": _merge(DEFAULT_RED_ZONE_KEYWORDS, "red_zone_keywords"),
        "colab": _merge(DEFAULT_COLAB_KEYWORDS, "colab_keywords"),
        "flow": _merge(DEFAULT_FLOW_KEYWORDS, "flow_keywords"),
    }


RED_ZONE_KEYWORDS = DEFAULT_RED_ZONE_KEYWORDS
COLAB_KEYWORDS = DEFAULT_COLAB_KEYWORDS
FLOW_KEYWORDS = DEFAULT_FLOW_KEYWORDS


def detect_red_zone_warnings(raw_markdown: str, rules_path: str = "") -> list[str]:
    lowered = raw_markdown.lower()
    keywords = load_custom_rules(rules_path)["red_zone"]
    return [kw for kw in keywords if kw in lowered]


def extract_context_guardrails(context_md: str) -> list[str]:
    lines: list[str] = []
    for line in context_md.splitlines():
        s = line.strip()
        if re.match(r"^(\d+\.|-)\s+\*\*", s) and any(
            k in s for k in ("红线", "禁", "规范", "迁移", "同改", "本地化", "CI", "dev-external")
        ):
            lines.append(s)
    return lines[:8]


def rule_based_triage(
    project: str,
    title: str,
    raw_markdown: str,
    context_md: str,
    rules_path: str = "",
) -> dict[str, Any]:
    """Deterministic zero-token classifier and brief compiler."""
    rules = load_custom_rules(rules_path)
    lowered = f"{title}\n{raw_markdown}".lower()
    if any(k in lowered for k in rules["colab"]):
        pool = "colab_cu"
    elif any(k in lowered for k in rules["flow"]):
        pool = "flow_credits"
    else:
        pool = "agy_core"

    red_hits = detect_red_zone_warnings(raw_markdown, rules_path=rules_path)
    if red_hits:
        zone = "RED"
    elif (
        project.strip().lower() in DEFAULT_GREEN_ZONE_PROJECTS
        or any(k in lowered for k in DEFAULT_GREEN_ZONE_KEYWORDS)
    ) and not any(k in lowered for k in _NON_GREEN_CODE_KEYWORDS):
        zone = "GREEN"
    else:
        zone = "YELLOW"
    guardrails = extract_context_guardrails(context_md)

    return {
        "mode": "zero_token_rules",
        "pool": pool,
        "zone": zone,
        "red_zone_hits": red_hits,
        "summary": title,
        "guardrails": guardrails,
        "estimated_usd": 0.0,
    }


def paid_api_triage(
    project: str,
    title: str,
    raw_markdown: str,
    context_md: str,
    secrets: RuntimeSecrets,
) -> dict[str, Any]:
    """Call Paid Gemini API to classify, assess red-zones, and produce an execution brief."""
    prompt = (
        "你是个人研发军团的参谋分诊官。请只输出 JSON，字段："
        '{"pool":"agy_core|colab_cu|flow_credits|ai_studio_daily",'
        '"zone":"GREEN|YELLOW|RED",'
        '"summary":"不超过80字的中文执行摘要",'
        '"red_zone_hits":["触发的红线关键词"],'
        '"guardrails":["需注入给执行Agent的项目约束"]}\n\n'
        f"项目：{project}\n标题：{title}\n\n"
        f"--- CONTEXT.md 节选 ---\n{context_md[:2500]}\n\n"
        f"--- INBOX 需求 ---\n{raw_markdown[:3500]}"
    )
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{secrets.gemini_triage_model}:generateContent?key={secrets.gemini_paid_api_key}"
    )
    body = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
        }
    ).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        text = payload["candidates"][0]["content"]["parts"][0]["text"]
        usage = payload.get("usageMetadata", {})
        p_tok = int(usage.get("promptTokenCount", 0) or 0)
        o_tok = int(usage.get("candidatesTokenCount", 0) or 0)
        real_usd = estimate_model_cost_usd(secrets.gemini_triage_model, p_tok, o_tok)
        parsed = json.loads(text)
        parsed["mode"] = f"paid_api:{secrets.gemini_triage_model}"
        parsed["estimated_usd"] = real_usd
        parsed["prompt_tokens"] = p_tok
        parsed["output_tokens"] = o_tok
        return parsed
    except (urllib.error.URLError, KeyError, json.JSONDecodeError, TimeoutError):
        fallback = rule_based_triage(project, title, raw_markdown, context_md)
        fallback["mode"] = "zero_token_rules_fallback"
        return fallback


def vertex_api_triage(
    project: str,
    title: str,
    raw_markdown: str,
    context_md: str,
    secrets: RuntimeSecrets,
) -> dict[str, Any]:
    """Call Vertex AI Gemini via ADC (draws from monthly GCP credits without AI Studio prepay gate)."""
    prompt = (
        "你是个人研发军团的参谋分诊官。请只输出 JSON，字段："
        '{"pool":"agy_core|colab_cu|flow_credits|ai_studio_daily",'
        '"zone":"GREEN|YELLOW|RED",'
        '"summary":"不超过80字的中文执行摘要",'
        '"red_zone_hits":["触发的红线关键词"],'
        '"guardrails":["需注入给执行Agent的项目约束"]}\n\n'
        f"项目：{project}\n标题：{title}\n\n"
        f"--- CONTEXT.md 节选 ---\n{context_md[:2500]}\n\n"
        f"--- INBOX 需求 ---\n{raw_markdown[:3500]}"
    )
    res = vertex_generate_content(prompt, secrets=secrets, json_mode=True, temperature=0.1, timeout=20.0)
    if res.get("ok") and res.get("text"):
        try:
            parsed = json.loads(str(res["text"]))
            if isinstance(parsed, dict):
                parsed["mode"] = f"vertex_adc:{res.get('model')}"
                parsed["estimated_usd"] = float(res.get("estimated_usd") or 0.0)
                parsed["prompt_tokens"] = int(res.get("prompt_tokens") or 0)
                parsed["output_tokens"] = int(res.get("output_tokens") or 0)
                return parsed
        except json.JSONDecodeError:
            pass
    fallback = rule_based_triage(project, title, raw_markdown, context_md)
    fallback["mode"] = "zero_token_rules_fallback"
    return fallback


def triage_task(
    db: FleetDB,
    project: str,
    title: str,
    raw_markdown: str,
    context_md: str,
    secrets: RuntimeSecrets,
) -> dict[str, Any]:
    result: dict[str, Any] | None = None
    if secrets.paid_api_enabled or probe_vertex_adc_ready(secrets).get("ready"):
        gate_ok, _gate_msg, _gate_meta = check_budget_gate(db, secrets, prompt_chars=len(raw_markdown) + len(context_md))
        if not gate_ok:
            fb = rule_based_triage(project, title, raw_markdown, context_md)
            fb["mode"] = "budget_gate_zero_token_fallback"
            return fb
    if secrets.paid_api_enabled:
        result = paid_api_triage(project, title, raw_markdown, context_md, secrets)
    elif probe_vertex_adc_ready(secrets).get("ready"):
        result = vertex_api_triage(project, title, raw_markdown, context_md, secrets)

    if result is not None:
        if result.get("estimated_usd", 0) > 0 or result.get("prompt_tokens", 0) > 0:
            db.increment_quota("paid_gemini_api", float(result.get("estimated_usd", 0)))
            calls = int(db.get_meta("paid_api_calls", "0") or 0) + 1
            p_tok = int(db.get_meta("paid_api_prompt_tokens", "0") or 0) + int(result.get("prompt_tokens", 0))
            o_tok = int(db.get_meta("paid_api_output_tokens", "0") or 0) + int(result.get("output_tokens", 0))
            db.set_meta("paid_api_calls", str(calls))
            db.set_meta("paid_api_prompt_tokens", str(p_tok))
            db.set_meta("paid_api_output_tokens", str(o_tok))
        return result
    return rule_based_triage(project, title, raw_markdown, context_md)


def check_monthly_harvesters(db: FleetDB, secrets: RuntimeSecrets) -> list[str]:
    """Check day-of-month triggers only when real quota/CLI tools are configured."""
    now = datetime.now()
    day = now.day
    month = now.strftime("%Y-%m")
    alerts: list[str] = []
    ledger = {row["pool"]: row for row in db.get_quota_ledger(month)}

    gflow_ready = bool(shutil.which("gflow") or shutil.which("gflow-cli"))
    if day >= 22 and gflow_ready:
        flow = ledger.get("flow_credits", {})
        if flow.get("last_harvester_run") != f"{month}-22":
            db.mark_harvester_run("flow_credits", f"{month}-22", month)
            msg = "每月22日 Flow 积分清零哨兵：gflow-cli 已就绪，请检查本月剩余 Flow 积分并启动批量素材渲染。"
            db.add_event("harvester", "FLOW_QUOTA_HARVEST_DUE", msg)
            alerts.append(msg)

    if day >= 24 and secrets.paid_api_monthly_usd > 0:
        api = ledger.get("paid_gemini_api", {})
        total_used = float(api.get("used_units", 0)) + float(secrets.paid_api_external_used_usd)
        remaining = max(0.0, float(secrets.paid_api_monthly_usd) - total_used)
        min_alert = max(2.0, float(secrets.paid_api_monthly_usd) * 0.4)
        if remaining >= min_alert and api.get("last_harvester_run") != f"{month}-24":
            db.mark_harvester_run("paid_gemini_api", f"{month}-24", month)
            msg = (
                f"每月24日 GCP 赠金盘点：记录尚余约 ${remaining:.2f}（Pro 赠金可跨月累积最长 12 个月），"
                "建议优先留给轻量 VPS、Cloud Storage 或高价值 API 任务，并核对最早到期批次。"
            )
            db.add_event("harvester", "API_QUOTA_HARVEST_DUE", msg)
            alerts.append(msg)

    return alerts
