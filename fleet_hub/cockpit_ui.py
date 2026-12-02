"""macOS System Monitor x iOS 27 Liquid Glass Cockpit UI (zero external deps, dual-theme, bilingual ZH/EN)."""

from __future__ import annotations

import html
import json
import re
import urllib.parse
from datetime import datetime, timedelta, timezone
from typing import Any

from . import __version__
from .config import RuntimeSecrets, redact_path

_BJT = timezone(timedelta(hours=8))


def _fmt_human_time(raw: str) -> tuple[str, str]:
    """Format ISO timestamp into 24-hour Beijing time (MM-DD HH:MM) with raw ISO tooltip."""
    text = str(raw or "").strip()
    if not text:
        return "-", ""
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=_BJT)
        else:
            dt = dt.astimezone(_BJT)
        return dt.strftime("%m-%d %H:%M"), text
    except ValueError:
        return text[:16].replace("T", " "), text


def _lg_blue_btn(label_html: str, *, sm: bool = True, id_attr: str = "", btn_type: str = "submit") -> str:
    """Render a native Liquid Glass primary blue button (reusing the wakeGlass glass engine)."""
    size_cls = " sm" if sm else ""
    id_part = f' id="{html.escape(id_attr)}"' if id_attr else ""
    return (
        f'<span class="lg-press-wrap">'
        f'<span class="lg-blue-glass{size_cls}"{id_part}>'
        f'<span class="lg-content"><button type="{btn_type}" class="btn-primary-glass">{label_html}</button></span>'
        f"</span></span>"
    )

GITHUB_REPO_URL = "https://github.com/CXC0515/google-pro-dashboard"

_LEADING_EMOJI_RE = re.compile(r"^[\s🟢🟡🟠🔵⚪⚡🔄📋⚙️✅🤖📱🔥📊🧩🗂️🔗🕶️🔓🌐✏️🔑⚖️⭐☆★🎉✨]+")
_VERSION_RE = re.compile(r"v\d+\.\d+(?:\.\d+)?")

ICONS: dict[str, str] = {
    "bolt": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>',
    "refresh": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/><path d="M16 16h5v5"/></svg>',
    "eye_off": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9.88 9.88a3 3 0 1 0 4.24 4.24"/><path d="M10.73 5.08A10.43 10.43 0 0 1 12 5c7 0 10 7 10 7a13.16 13.16 0 0 1-1.67 2.68"/><path d="M6.61 6.61A13.526 13.526 0 0 0 2 12s3 7 10 7a9.74 9.74 0 0 0 5.39-1.61"/><line x1="2" y1="2" x2="22" y2="22"/></svg>',
    "eye": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>',
    "sliders": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="2" y1="14" x2="6" y2="14"/><line x1="10" y1="8" x2="14" y2="8"/><line x1="18" y1="16" x2="22" y2="16"/></svg>',
    "copy": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
    "arrow_up_right": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="7" y1="17" x2="17" y2="7"/><polyline points="7 7 17 7 17 17"/></svg>',
    "check": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>',
    "close": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>',
    "bell": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>',
    "sun": '<svg class="ico ico-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>',
    "moon": '<svg class="ico ico-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>',
    "star": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>',
    "sparkle": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2z"/></svg>',
    "download": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>',
    "cpu": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M15 2v2"/><path d="M15 20v2"/><path d="M2 15h2"/><path d="M2 9h2"/><path d="M20 15h2"/><path d="M20 9h2"/><path d="M9 2v2"/><path d="M9 20v2"/></svg>',
    "dollar": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2v20"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>',
    "cloud": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/></svg>',
    "clock": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
    "flow": '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg>',
}

STRINGS: dict[str, dict[str, str]] = {
    "zh": {
        "page_title": "Google AI Pro Dashboard",
        "brand_short": "Pro Dashboard",
        "nav_overview": "总览",
        "nav_roi": "回本与调度",
        "nav_approval": "任务审批",
        "nav_system": "系统与项目",
        "sec_roi_chart": "近 14 天回本趋势曲线",
        "sec_dispatch": "算力调度台",
        "roi_empty": "尚未采集到 agy-lens 历史消耗记录",
        "runtime_fallback": "Antigravity 2.0 原生控制面",
        "live_tag": "实时",
        "roi_kicker": "7d 回本",
        "dock_notify": "推送通知",
        "btn_refresh": "刷新遥测",
        "btn_wakeup": "唤醒 5h 池",
        "copy_model_tip": "点击复制模型 ID",
        "btn_settings": "校准设置",
        "btn_test_push": "测试推送",
        "btn_privacy_on": "脱敏模式",
        "btn_privacy_off": "已脱敏",
        "btn_theme_title": "切换明暗主题",
        "sec_gauges": "Antigravity",
        "sec_routing": "当下决策",
        "lbl_rec_coding": "编码",
        "lbl_rec_triage": "分诊",
        "sec_advisor": "算力调度参谋",
        "advisor_empty": "各算力池处于均衡状态",
        "sec_pools": "外部与云端算力池",
        "sec_pending": "可激活",
        "pending_clear": "全部可选算力池已接入",
        "sec_awaiting": "待审批工单",
        "awaiting_clear": "没有待审批的工单",
        "diff_verify": "查看变更与单测",
        "btn_approve": "批准合入",
        "btn_revise": "退回修改",
        "placeholder_revise": "修改意见（可选）",
        "sec_history": "任务历史",
        "sec_matrix": "AI-Projects 项目矩阵",
        "th_id": "ID",
        "th_proj": "项目",
        "th_title": "标题",
        "th_status": "状态",
        "th_updated": "更新",
        "th_path": "路径",
        "th_summary": "摘要",
        "sync_gcp": "同步 GCP 赠金",
        "gcp_credits": "账单页",
        "grants_summary": "GCP 生效赠金",
        "modal_title": "设置与赠金额度校准",
        "modal_desc": "保存至本机 secrets.env（权限 600）。密钥框留空表示保持原值不变。",
        "preset_label": "月度赠金预设：",
        "lbl_budget": "Cloud / Gemini API 本月赠金总额 (USD)",
        "lbl_rem_quick": "按 GCP 账单当前剩余美元快速校准（可选）",
        "lbl_ext_used": "外部已消耗金额 (USD)",
        "lbl_flow_cap": "Flow 月度基础积分",
        "lbl_colab_cap": "Colab 月度 CU 基数",
        "lbl_model": "默认分诊模型",
        "lbl_proxy": "本地代理地址（可选）",
        "lbl_notify": "推送通知 URL（多个逗号分隔，如 tgram://... 或 bark://...）",
        "lbl_api_key": "Gemini Paid API Key（留空保持不变）",
        "lbl_tg_token": "Telegram Bot Token（留空保持不变）",
        "lbl_tg_chat": "Telegram Chat ID（留空保持不变）",
        "btn_save": "保存配置",
        "btn_cancel": "取消",
        "no_rows": "暂无记录",
        "copy_cmd": "复制",
        "copied": "已复制",
        "copy_err": "复制失败，请手动复制",
        "run_now": "执行",
        "github_repo": "GitHub",
        "star_prompt_title": "觉得 Google AI Pro Dashboard 好用吗？",
        "star_prompt_desc": "给 GitHub 仓库点亮一颗 Star 支持开源迭代，点完有惊喜散花",
        "star_cta": "一键点亮 Star",
        "star_starring": "正在点亮…",
        "star_open_gh": "前往 GitHub 点 Star",
        "star_dismiss": "暂不",
        "star_thanks_title": "感谢你的 Star 支持！",
        "star_thanks_desc": "祝你高效用好双 5h 池与全部 Pro 算力额度！",
        "btn_check_update": "检查更新",
        "upd_checking": "检查中…",
        "upd_title": "发现 GitHub 新版本",
        "upd_later": "暂不",
        "upd_now": "立即自动更新",
        "upd_updating": "正在更新…",
        "upd_restarting": "正在重启驾驶舱…",
        "upd_view_diff": "查看变更",
        "upd_latest": "已是最新",
        "upd_offline": "检查更新失败（无法连接 GitHub）",
        "upd_behind": "领先本地 {n} 个提交",
    },
    "en": {
        "page_title": "Google AI Pro Dashboard",
        "brand_short": "Pro Dashboard",
        "nav_overview": "Overview",
        "nav_roi": "ROI & Dispatch",
        "nav_approval": "Approvals",
        "nav_system": "System & Projects",
        "sec_roi_chart": "14-Day ROI & Spend Curve",
        "sec_dispatch": "Compute Dispatch Deck",
        "roi_empty": "No agy-lens daily usage history yet",
        "runtime_fallback": "Antigravity 2.0 Native Control Plane",
        "live_tag": "Live",
        "roi_kicker": "7d ROI",
        "dock_notify": "Alerts",
        "btn_refresh": "Refresh Telemetry",
        "btn_wakeup": "Wake 5h Pool",
        "copy_model_tip": "Click to copy model ID",
        "btn_settings": "Calibrate",
        "btn_test_push": "Test Alert",
        "btn_privacy_on": "Privacy Mode",
        "btn_privacy_off": "Masked",
        "btn_theme_title": "Toggle color theme",
        "sec_gauges": "Antigravity",
        "sec_routing": "Routing Move",
        "lbl_rec_coding": "Code",
        "lbl_rec_triage": "Triage",
        "sec_advisor": "Pro Burn Advisor",
        "advisor_empty": "All quota pools are balanced",
        "sec_pools": "Cloud & External Quota Pools",
        "sec_pending": "Ready to Activate",
        "pending_clear": "All optional quota pools connected",
        "sec_awaiting": "Pending Approvals",
        "awaiting_clear": "No tasks awaiting approval",
        "diff_verify": "View diff & tests",
        "btn_approve": "Approve & Merge",
        "btn_revise": "Request Revision",
        "placeholder_revise": "Revision notes (optional)",
        "sec_history": "Task History",
        "sec_matrix": "AI-Projects Matrix",
        "th_id": "ID",
        "th_proj": "Project",
        "th_title": "Title",
        "th_status": "Status",
        "th_updated": "Updated",
        "th_path": "Path",
        "th_summary": "Summary",
        "sync_gcp": "Sync GCP Credits",
        "gcp_credits": "Billing",
        "grants_summary": "Active GCP Grants",
        "modal_title": "Settings & Credit Calibration",
        "modal_desc": "Saved locally to secrets.env (chmod 600). Leave secret inputs blank to keep existing values.",
        "preset_label": "Monthly credit presets:",
        "lbl_budget": "Monthly Cloud / Gemini Credit Budget (USD)",
        "lbl_rem_quick": "Quick-calibrate from GCP Remaining Balance USD (optional)",
        "lbl_ext_used": "External Used USD",
        "lbl_flow_cap": "Flow Monthly Baseline Credits",
        "lbl_colab_cap": "Colab Monthly Baseline CU",
        "lbl_model": "Triage Model",
        "lbl_proxy": "HTTP Proxy URL (optional)",
        "lbl_notify": "Push Alert URLs (comma-separated, e.g. tgram://..., bark://...)",
        "lbl_api_key": "Gemini Paid API Key (leave blank to keep)",
        "lbl_tg_token": "Telegram Bot Token (leave blank to keep)",
        "lbl_tg_chat": "Telegram Chat ID (leave blank to keep)",
        "btn_save": "Save",
        "btn_cancel": "Cancel",
        "no_rows": "No records yet",
        "copy_cmd": "Copy",
        "copied": "Copied",
        "copy_err": "Copy failed",
        "run_now": "Run",
        "github_repo": "GitHub",
        "star_prompt_title": "Enjoying Google AI Pro Dashboard?",
        "star_prompt_desc": "Give us a star on GitHub to help the project grow!",
        "star_cta": "Star on GitHub",
        "star_starring": "Starring…",
        "star_open_gh": "Open GitHub",
        "star_dismiss": "Dismiss",
        "star_thanks_title": "Thanks for the star!",
        "star_thanks_desc": "May your dual 5h and Pro pools never go to waste.",
        "btn_check_update": "Check Updates",
        "upd_checking": "Checking…",
        "upd_title": "Update Available",
        "upd_later": "Later",
        "upd_now": "Update Now",
        "upd_updating": "Updating…",
        "upd_restarting": "Restarting cockpit…",
        "upd_view_diff": "View Changes",
        "upd_latest": "Already up to date",
        "upd_offline": "Update check failed (GitHub unreachable)",
        "upd_behind": "{n} new commit(s) on main",
    },
}

_EXT_POOL_ORDER: dict[str, int] = {
    "colab_cu": 0,
    "paid_gemini_api": 1,
    "gdrive_bus": 2,
    "storage_drive": 2,
    "ai_studio_daily": 3,
    "flow_credits": 4,
}


def _no_mid_dot(text: str) -> str:
    """Strip U+00B7 middle dots to maintain clean UI typography."""
    return str(text or "").replace(" \u00b7 ", " / ").replace("\u00b7", " ").strip()


def _clean_badge(text: str) -> str:
    return _no_mid_dot(_LEADING_EMOJI_RE.sub("", str(text or "")).strip())


def _bar_color(pool_id: str, pct: float) -> str:
    if pool_id in ("gdrive_bus", "storage_drive"):
        return "var(--info)"
    if pct >= 40.0:
        return "var(--ok)"
    if pct >= 15.0:
        return "var(--warn)"
    return "var(--danger)"


def _pick_lang(item: dict[str, Any], key: str, is_en: bool) -> str:
    if is_en:
        en_val = item.get(f"{key}_en")
        if en_val is not None and str(en_val) != "":
            return _no_mid_dot(str(en_val))
    return _no_mid_dot(str(item.get(key) or ""))


def _concentric_gauge_svg(
    pool_id: str,
    pct_outer: float | None,
    pct_inner: float | None,
) -> str:
    """Render a 140x140 dual-ring concentric SVG gauge (outer=5h, inner=7d weekly)."""
    r_o = 60.0
    c_o = 2.0 * 3.14159265 * r_o
    r_i = 46.0
    c_i = 2.0 * 3.14159265 * r_i

    is_claude = "claude" in pool_id
    grad_id = "gradClaude" if is_claude else "gradGemini"
    c_start, c_end = ("#BF5AF2", "#FF9F0A") if is_claude else ("#0A84FF", "#64D2FF")
    glow = "rgba(191, 90, 242, .35)" if is_claude else "rgba(10, 132, 255, .36)"

    defs = (
        f'<defs><linearGradient id="{grad_id}" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="{c_start}"/><stop offset="100%" stop-color="{c_end}"/>'
        f"</linearGradient></defs>"
    )

    if pct_outer is None and pct_inner is None:
        return (
            f'<svg class="gauge-svg" viewBox="0 0 140 140" aria-hidden="true">'
            f'<circle cx="70" cy="70" r="{r_o:.0f}" fill="none" stroke="var(--track)" stroke-width="10" stroke-dasharray="5 5"/>'
            f'<circle cx="70" cy="70" r="{r_i:.0f}" fill="none" stroke="var(--track)" stroke-width="8" stroke-dasharray="5 5"/>'
            '<text x="70" y="75" text-anchor="middle" fill="var(--muted)" font-size="22" font-weight="600" class="num">--</text>'
            "</svg>"
        )

    po = max(0.0, min(100.0, float(pct_outer if pct_outer is not None else pct_inner or 0.0)))
    off_o = c_o * (1.0 - po / 100.0)
    stroke_o = f"url(#{grad_id})" if po >= 40.0 else ("var(--warn)" if po >= 15.0 else "var(--danger)")

    inner_svg = ""
    sub_svg = ""
    if pct_inner is not None:
        pi = max(0.0, min(100.0, float(pct_inner)))
        off_i = c_i * (1.0 - pi / 100.0)
        stroke_i = f"url(#{grad_id})" if pi >= 40.0 else ("var(--warn)" if pi >= 15.0 else "var(--danger)")
        inner_svg = (
            f'<circle cx="70" cy="70" r="{r_i:.0f}" fill="none" stroke="var(--track)" stroke-width="8"/>'
            f'<circle class="gauge-arc" cx="70" cy="70" r="{r_i:.0f}" fill="none" stroke="{stroke_i}" stroke-width="8" '
            f'stroke-linecap="round" stroke-dasharray="{c_i:.2f}" stroke-dashoffset="{off_i:.2f}" '
            f'transform="rotate(-90 70 70)" opacity=".78" style="--circ:{c_i:.2f};--off:{off_i:.2f};"/>'
        )
        sub_svg = (
            f'<text x="70" y="89" text-anchor="middle" fill="var(--muted)" font-size="12" font-weight="500" class="num">'
            f"W {pi:.0f}%</text>"
        )

    center_y = "69" if pct_inner is not None else "78"
    return (
        f'<svg class="gauge-svg" viewBox="0 0 140 140" style="--glow:{glow};" aria-hidden="true">'
        f"{defs}"
        f'<circle cx="70" cy="70" r="{r_o:.0f}" fill="none" stroke="var(--track)" stroke-width="10"/>'
        f'<circle class="gauge-arc" cx="70" cy="70" r="{r_o:.0f}" fill="none" stroke="{stroke_o}" stroke-width="10" '
        f'stroke-linecap="round" stroke-dasharray="{c_o:.2f}" stroke-dashoffset="{off_o:.2f}" '
        f'transform="rotate(-90 70 70)" style="--circ:{c_o:.2f};--off:{off_o:.2f};"/>'
        f"{inner_svg}"
        f'<text x="70" y="{center_y}" text-anchor="middle" fill="var(--ink)" font-size="30" font-weight="600" letter-spacing="-0.03em" class="num">{po:.0f}%</text>'
        f"{sub_svg}"
        "</svg>"
    )


def _ring_meter_svg(pct: float | None, color: str) -> str:
    """Render a compact 44x44 luminous ring meter for widget cards."""
    r = 18.0
    c = 2.0 * 3.14159265 * r
    if pct is None:
        off_idle = c * 0.60
        return (
            '<svg class="ring-svg" viewBox="0 0 44 44" aria-hidden="true">'
            f'<circle cx="22" cy="22" r="{r:.0f}" fill="none" stroke="var(--track)" stroke-width="4"/>'
            f'<circle cx="22" cy="22" r="{r:.0f}" fill="none" stroke="var(--purple)" stroke-width="4" '
            f'stroke-linecap="round" stroke-dasharray="{c:.1f}" stroke-dashoffset="{off_idle:.1f}" transform="rotate(-90 22 22)"/>'
            '<text x="22" y="26" text-anchor="middle" fill="var(--ink)" font-size="12" font-weight="600" class="num">24h</text>'
            "</svg>"
        )
    p = max(0.0, min(100.0, float(pct)))
    off = c * (1.0 - p / 100.0)
    return (
        '<svg class="ring-svg" viewBox="0 0 44 44" aria-hidden="true">'
        f'<circle cx="22" cy="22" r="{r:.0f}" fill="none" stroke="var(--track)" stroke-width="4"/>'
        f'<circle cx="22" cy="22" r="{r:.0f}" fill="none" stroke="{color}" stroke-width="4" '
        f'stroke-linecap="round" stroke-dasharray="{c:.1f}" stroke-dashoffset="{off:.1f}" transform="rotate(-90 22 22)"/>'
        f'<text x="22" y="26" text-anchor="middle" fill="var(--ink)" font-size="12" font-weight="600" class="num">{p:.0f}%</text>'
        "</svg>"
    )


from pathlib import Path

_STATIC_DIR = Path(__file__).resolve().parent / "static"


def _fmt_tok(n: int | float) -> str:
    val = float(n or 0)
    if val >= 1_000_000_000:
        return f"{val / 1_000_000_000:.2f}B"
    if val >= 1_000_000:
        return f"{val / 1_000_000:.1f}M"
    if val >= 1_000:
        return f"{val / 1_000:.1f}K"
    return str(int(val))


def _render_heatmap_html(heatmap: list[dict[str, Any]], is_en: bool) -> str:
    """Render a 13-week (91-day) PowerTools/GitHub-style token activity heatmap."""
    if not heatmap:
        return ""
    max_tok = max((int(d.get("tokens") or 0) for d in heatmap), default=0)
    cells: list[str] = []
    for d in heatmap[-91:]:
        tok = int(d.get("tokens") or 0)
        calls = int(d.get("calls") or 0)
        dt = str(d.get("date") or "")
        if tok <= 0 or max_tok <= 0:
            lvl = ""
        else:
            ratio = tok / max_tok
            lvl = " l4" if ratio >= 0.72 else (" l3" if ratio >= 0.42 else (" l2" if ratio >= 0.16 else " l1"))
        tip = f"{dt} | {_fmt_tok(tok)} tokens | {calls} {'calls' if is_en else '次调用'}"
        cells.append(f'<span class="hm-cell{lvl}" title="{html.escape(tip)}"></span>')
    day_lbls = ("Mon", "", "Wed", "", "Fri", "", "") if is_en else ("一", "", "三", "", "五", "", "")
    day_spans = "".join(f"<span>{d}</span>" for d in day_lbls)
    less_lbl = "Less" if is_en else "少"
    more_lbl = "More" if is_en else "多"
    return (
        f'<div class="hm-wrap">'
        f'<div class="hm-grid-outer">'
        f'<div class="hm-days">{day_spans}</div>'
        f'<div class="hm-grid">{"".join(cells)}</div>'
        f"</div>"
        f'<div class="hm-legend"><span>{less_lbl}</span>'
        f'<span class="hm-cell"></span><span class="hm-cell l1"></span><span class="hm-cell l2"></span><span class="hm-cell l3"></span><span class="hm-cell l4"></span>'
        f"<span>{more_lbl}</span></div></div>"
    )


def _render_hourly_heatmap_html(hourly: list[dict[str, Any]], is_en: bool) -> str:
    """Render a wide 24-hour (00:00-23:00) today activity intensity strip."""
    by_hr = {int(x.get("hour") or 0): x for x in hourly if isinstance(x, dict)}
    max_tok = max((int(by_hr.get(h, {}).get("tokens") or 0) for h in range(24)), default=0)
    cols: list[str] = []
    axis: list[str] = []
    for h in range(24):
        item = by_hr.get(h) or {}
        tok = int(item.get("tokens") or 0)
        calls = int(item.get("calls") or 0)
        if tok <= 0 or max_tok <= 0:
            lvl = "l0"
            pct_h = 0.0
        else:
            ratio = tok / max_tok
            pct_h = max(14.0, min(100.0, ratio * 100.0))
            lvl = "l4" if ratio >= 0.72 else ("l3" if ratio >= 0.42 else ("l2" if ratio >= 0.18 else "l1"))
        tip = f"{h:02d}:00 | {_fmt_tok(tok)} tokens | {calls} {'calls' if is_en else '次调用'}"
        cols.append(
            f'<div class="hm-hcol" title="{html.escape(tip)}">'
            f'<div class="hm-hfill {lvl}" style="height:{pct_h:.0f}%;"></div></div>'
        )
        axis.append(f'<span class="num">{h:02d}</span>' if h in (0, 3, 6, 9, 12, 15, 18, 21, 23) else "<span></span>")
    return (
        f'<div class="hm-hourly-wrap">'
        f'<div class="hm-hourly-bars">{"".join(cols)}</div>'
        f'<div class="hm-hourly-axis">{"".join(axis)}</div>'
        f"</div>"
    )


def _render_model_breakdown_html(by_model: list[dict[str, Any]], privacy: bool, is_en: bool) -> str:
    if not by_model:
        return f'<div class="verdict-reason">{"No model data yet" if is_en else "暂无模型消耗明细"}</div>'
    total_tok = sum(int(m.get("tokens") or 0) for m in by_model) or 1
    colors = ("var(--info)", "var(--purple)", "var(--ok)", "var(--warn)", "#32ADE6")
    rows: list[str] = []
    for idx, m in enumerate(by_model[:5]):
        tok = int(m.get("tokens") or 0)
        pct = min(100.0, (tok / total_tok) * 100.0)
        cost_txt = "$••" if privacy else f"${float(m.get('est_usd') or 0.0):,.1f}"
        clr = colors[idx % len(colors)]
        rows.append(
            f'<div class="model-row">'
            f'<div class="model-row-top">'
            f'<span class="model-row-name">{html.escape(str(m.get("name") or ""))}</span>'
            f'<span class="num" style="color:var(--muted);flex-shrink:0;">{_fmt_tok(tok)} ({cost_txt})</span>'
            f"</div>"
            f'<div class="model-row-bar"><div class="model-row-fill" style="width:{pct:.1f}%;background:{clr};"></div></div>'
            f"</div>"
        )
    return f'<div class="model-list">{"".join(rows)}</div>'


def _render_roi_chart_svg(
    daily: list[dict[str, Any]],
    plan_cost: float,
    privacy: bool,
    is_en: bool,
) -> str:
    """Render a zero-dependency 14-day cumulative ROI & daily spend SVG chart."""
    if not daily:
        return ""
    w, h = 760.0, 220.0
    pad_l, pad_r, pad_t, pad_b = 54.0, 20.0, 20.0, 32.0
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b

    cum_vals: list[float] = []
    day_vals: list[float] = []
    running = 0.0
    for item in daily:
        v = max(0.0, float(item.get("est_usd") or 0.0))
        running += v
        day_vals.append(v)
        cum_vals.append(running)

    max_y = max(plan_cost * 1.25, max(cum_vals, default=0.0) * 1.12, 10.0)
    n = len(daily)
    step_x = plot_w / max(1, n - 1) if n > 1 else plot_w
    bar_w = max(8.0, min(22.0, (plot_w / max(1, n)) * 0.45))

    def _xy(i: int, val: float) -> tuple[float, float]:
        x = pad_l + (i * step_x if n > 1 else plot_w * 0.5)
        y = pad_t + plot_h * (1.0 - min(1.0, val / max_y))
        return x, y

    pts = [_xy(i, v) for i, v in enumerate(cum_vals)]
    line_d = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
    area_d = f"{line_d} L{pts[-1][0]:.1f},{pad_t + plot_h:.1f} L{pts[0][0]:.1f},{pad_t + plot_h:.1f} Z"

    bars_svg = []
    for i, dv in enumerate(day_vals):
        bx = pts[i][0] - bar_w / 2.0
        bh = max(0.0, plot_h * (dv / max_y))
        by = pad_t + plot_h - bh
        bars_svg.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="4" '
            f'fill="var(--info)" opacity="0.22"/>'
        )

    be_y = pad_t + plot_h * (1.0 - min(1.0, plan_cost / max_y))
    be_lbl = "1× $••" if privacy else f"1× ${plan_cost:g}"
    y_top_lbl = "$••" if privacy else f"${max_y:,.0f}"
    y_mid_lbl = "$••" if privacy else f"${max_y * 0.5:,.0f}"

    x_labels = []
    label_step = max(1, n // 6)
    for i, item in enumerate(daily):
        if i == 0 or i == n - 1 or i % label_step == 0:
            x_labels.append(
                f'<text x="{pts[i][0]:.1f}" y="{h - 8:.1f}" text-anchor="middle" fill="var(--muted)" font-size="12" class="num">'
                f'{html.escape(str(item.get("date") or ""))}</text>'
            )

    dots_svg = "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="var(--ok)" stroke="var(--card)" stroke-width="1.5"/>'
        for x, y in pts
    )
    end_x, end_y = pts[-1]
    end_lbl = "$••.••" if privacy else f"${cum_vals[-1]:,.1f}"
    legend = "累计等价价值 (折线) / 单日消耗 (柱)" if not is_en else "Cumulative ROI (line) / Daily spend (bars)"

    return (
        f'<svg class="roi-chart-svg" viewBox="0 0 {w:.0f} {h:.0f}" role="img" aria-label="{html.escape(legend)}">'
        f'<defs><linearGradient id="roiAreaGrad" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="#34C759" stop-opacity="0.34"/>'
        f'<stop offset="100%" stop-color="#0A84FF" stop-opacity="0.02"/>'
        f"</linearGradient></defs>"
        f'<line x1="{pad_l:.1f}" y1="{pad_t:.1f}" x2="{w - pad_r:.1f}" y2="{pad_t:.1f}" stroke="var(--hairline)" stroke-width="1"/>'
        f'<line x1="{pad_l:.1f}" y1="{pad_t + plot_h * 0.5:.1f}" x2="{w - pad_r:.1f}" y2="{pad_t + plot_h * 0.5:.1f}" stroke="var(--hairline)" stroke-width="1"/>'
        f'<line x1="{pad_l:.1f}" y1="{pad_t + plot_h:.1f}" x2="{w - pad_r:.1f}" y2="{pad_t + plot_h:.1f}" stroke="var(--hairline)" stroke-width="1"/>'
        f'<line x1="{pad_l:.1f}" y1="{be_y:.1f}" x2="{w - pad_r:.1f}" y2="{be_y:.1f}" stroke="var(--warn)" stroke-width="1.5" stroke-dasharray="5 4"/>'
        f'<text x="{w - pad_r:.1f}" y="{max(pad_t + 12, be_y - 6):.1f}" text-anchor="end" fill="var(--warn)" font-size="12" font-weight="600" class="num">{html.escape(be_lbl)}</text>'
        f'<text x="{pad_l - 8:.1f}" y="{pad_t + 4:.1f}" text-anchor="end" fill="var(--muted)" font-size="12" class="num">{html.escape(y_top_lbl)}</text>'
        f'<text x="{pad_l - 8:.1f}" y="{pad_t + plot_h * 0.5 + 4:.1f}" text-anchor="end" fill="var(--muted)" font-size="12" class="num">{html.escape(y_mid_lbl)}</text>'
        f'<text x="{pad_l - 8:.1f}" y="{pad_t + plot_h + 4:.1f}" text-anchor="end" fill="var(--muted)" font-size="12" class="num">$0</text>'
        f'{"".join(bars_svg)}'
        f'<path d="{area_d}" fill="url(#roiAreaGrad)"/>'
        f'<path d="{line_d}" fill="none" stroke="var(--ok)" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
        f"{dots_svg}"
        f'<text x="{min(w - pad_r - 4, end_x):.1f}" y="{max(pad_t + 14, end_y - 10):.1f}" text-anchor="end" fill="var(--ink)" font-size="12" font-weight="600" class="num">{html.escape(end_lbl)}</text>'
        f'{"".join(x_labels)}'
        f"</svg>"
    )


def _load_static_asset(filename: str) -> str:
    """Hot-reload static CSS/JS directly from disk so UI edits need no daemon restart."""
    return (_STATIC_DIR / filename).read_text(encoding="utf-8")


def _render_gauge_panel(pool: dict[str, Any], is_en: bool) -> str:
    pool_id = str(pool.get("pool") or "")
    title = _pick_lang(pool, "title", is_en)
    windows = [w for w in (pool.get("windows") or []) if isinstance(w, dict)] if isinstance(pool.get("windows"), list) else []

    p_5h = pool.get("pct_5h")
    p_wk = pool.get("pct_weekly")

    if len(windows) >= 2:
        w0, w1 = windows[0], windows[1]
        p0 = max(0.0, min(100.0, float(w0.get("pct") or 0.0)))
        p1 = max(0.0, min(100.0, float(w1.get("pct") or 0.0)))
        svg = _concentric_gauge_svg(pool_id, p0, p1)
        win_rows = "".join(
            f'<div class="quota-win" title="{html.escape(_pick_lang(w, "reset", is_en))}">'
            f'<span class="quota-win-lbl">{html.escape(_pick_lang(w, "label", is_en))}</span>'
            f'<span class="quota-win-val num">{max(0.0, min(100.0, float(w.get("pct") or 0.0))):.1f}%</span>'
            f"</div>"
            for w in windows[:2]
        )
        meta_body = f'<div class="quota-windows">{win_rows}</div>'
    else:
        pct = pool.get("pct")
        po = float(p_5h) if isinstance(p_5h, (int, float)) else (float(pct) if isinstance(pct, (int, float)) else None)
        pi = float(p_wk) if isinstance(p_wk, (int, float)) else None
        svg = _concentric_gauge_svg(pool_id, po, pi)
        sub_txt = _pick_lang(pool, "kicker", is_en) or _pick_lang(pool, "detail", is_en) or _pick_lang(pool, "primary", is_en)
        meta_body = (
            f'<div class="quota-windows">'
            f'<div class="quota-win"><span class="quota-win-lbl">{html.escape(sub_txt[:28])}</span>'
            f'<span class="quota-win-val num">{html.escape(_pick_lang(pool, "primary", is_en)[:14])}</span></div>'
            f"</div>"
        )

    return (
        f'<div class="gauge-unit">'
        f"{svg}"
        f'<div class="gauge-meta">'
        f'<div class="gauge-model">{html.escape(title)}</div>'
        f"{meta_body}"
        f"</div>"
        f"</div>"
    )


def _widget_icon(pool_id: str) -> tuple[str, str]:
    if pool_id == "colab_cu":
        return "colab", ICONS["cpu"]
    if pool_id == "paid_gemini_api":
        return "gcp", ICONS["dollar"]
    if pool_id in ("gdrive_bus", "storage_drive"):
        return "drive", ICONS["cloud"]
    if pool_id == "ai_studio_daily":
        return "studio", ICONS["clock"]
    return "flow", ICONS["flow"]


def render_cockpit_page(
    *,
    runtime: RuntimeSecrets,
    csrf_token: str,
    awaiting: list[dict[str, Any]],
    others: list[dict[str, Any]],
    pools: list[dict[str, Any]],
    advisor: list[dict[str, Any]],
    bridges: list[dict[str, Any]],
    repos: list[dict[str, Any]],
    routing: dict[str, Any] | None = None,
    lens: dict[str, Any] | None = None,
    powertools: dict[str, Any] | None = None,
    capabilities: dict[str, Any] | None = None,
    delivery_files: dict[str, list[str]] | None = None,
    task_deliveries: dict[str, str] | None = None,
    turbo_enabled: bool = False,
    msg: str = "",
    ok_flag: str = "",
    privacy: bool = False,
    lang: str = "zh",
) -> str:
    """Render the macOS System Monitor x iOS 27 Liquid Glass Cockpit HTML page."""
    is_en = lang == "en"
    use_lang = "en" if is_en else "zh"
    t = STRINGS[use_lang]
    next_privacy = "0" if privacy else "1"
    priv_val = "1" if privacy else "0"

    state_inputs = (
        f'<input type="hidden" name="csrf" value="{html.escape(csrf_token)}" />'
        f'<input type="hidden" name="lang" value="{use_lang}" />'
        f'<input type="hidden" name="privacy" value="{priv_val}" />'
    )

    banner_html = ""
    if msg:
        cls = "banner ok" if ok_flag == "1" else "banner err"
        icon = ICONS["check"] if ok_flag == "1" else "!"
        banner_html = f'<div class="{cls}">{icon}<span>{html.escape(_no_mid_dot(msg))}</span></div>'

    caps = capabilities or {}
    wakeup_ready = bool(caps.get("wakeup_cli", True))
    gcp_sync_ready = bool(caps.get("gcp_sync_cli", True))

    agy_bridge = next((b for b in bridges if b.get("id") == "antigravity"), None)
    runtime_tag = t["runtime_fallback"]
    if agy_bridge:
        st_txt = _clean_badge(_pick_lang(agy_bridge, "status", is_en))
        runtime_tag = f"Antigravity 2.0 {st_txt}".strip() if st_txt else "Antigravity 2.0"

    # Split primary Antigravity gauges vs external widgets
    agy_pools = [p for p in pools if str(p.get("pool") or "") in ("agy_gemini_weekly", "agy_claude_5h")]
    agy_pools.sort(key=lambda p: 0 if p.get("pool") == "agy_gemini_weekly" else 1)
    ext_pools = [p for p in pools if str(p.get("pool") or "") not in ("agy_gemini_weekly", "agy_claude_5h")]
    ext_pools.sort(key=lambda p: _EXT_POOL_ORDER.get(str(p.get("pool") or ""), 99))

    if agy_pools:
        gauges_html = "".join(_render_gauge_panel(p, is_en) for p in agy_pools)
    else:
        gauges_html = (
            f'<div class="gauge-unit">{_concentric_gauge_svg("agy_gemini_weekly", None, None)}'
            f'<div class="gauge-meta"><div class="gauge-model">{html.escape(t["runtime_fallback"])}</div></div></div>'
        )

    pt_resets: dict[str, str] = {}
    for p in agy_pools:
        pmeta = p.get("meta") if isinstance(p.get("meta"), dict) else {}
        wwk = pmeta.get("window_weekly") if isinstance(pmeta.get("window_weekly"), dict) else {}
        rt = str(wwk.get("reset_time") or "").strip()
        if rt:
            if p.get("pool") == "agy_gemini_weekly":
                pt_resets["gemini"] = rt
            elif p.get("pool") == "agy_claude_5h":
                pt_resets["claude"] = rt

    # Routing Verdict & 7d ROI Energy Card
    plan_cost = max(1.0, float(runtime.plan_monthly_usd or 19.99))
    d7_usd = float(lens.get("d7_usd") or 0.0) if isinstance(lens, dict) else 0.0
    if d7_usd > 0:
        roi_x = d7_usd / plan_cost
        fill_pct = min(100.0, (roi_x / 3.0) * 100.0)
        d7_str = "$••.••" if privacy else (f"${d7_usd:,.1f}" if d7_usd < 100 else f"${d7_usd:,.0f}")
        cost_str = "$••.••" if privacy else f"${plan_cost:g}"
        roi_block_html = (
            f'<div class="roi-block" title="Agy-Lens 7d API-equivalent value">'
            f'<div class="roi-numbers">'
            f'<div><span class="roi-main num">{html.escape(d7_str)}</span>'
            f'<span class="roi-cost num">/ {html.escape(cost_str)}</span></div>'
            f'<span class="roi-mult num">{roi_x:.2f}×</span>'
            f"</div>"
            f'<div class="energy-track">'
            f'<div class="energy-fill" style="width:{fill_pct:.1f}%"></div>'
            f'<span class="energy-tick" aria-hidden="true"></span>'
            f'<span class="energy-tick-lbl num">1×</span>'
            f"</div>"
            f"</div>"
        )
    else:
        roi_block_html = ""

    if isinstance(routing, dict) and routing:
        mode = str(routing.get("mode") or "balanced")
        headline = _no_mid_dot(str(routing.get("headline_en" if is_en else "headline_zh") or ""))
        reason = _no_mid_dot(str(routing.get("reason_en" if is_en else "reason_zh") or ""))
        rec_code = str(routing.get("recommended_coding_model") or "")
        rec_triage = str(routing.get("recommended_triage_model") or "")
        dot_cls = "warn" if mode == "5h_harvest" else ("danger" if mode == "conserve_weekly" else "ok")
        mode_label = {
            "5h_harvest": "5h Harvest" if is_en else "5h 滚动收割",
            "conserve_weekly": "Conserve Weekly" if is_en else "周池保卫模式",
            "balanced": "Balanced" if is_en else "双池均衡",
        }.get(mode, mode)

        chips_list: list[str] = []
        if rec_code:
            chips_list.append(
                f'<button type="button" class="model-chip" onclick="copyModelId({html.escape(json.dumps(rec_code))})" title="{html.escape(t["copy_model_tip"])}">'
                f'<span class="chip-lbl">{html.escape(t["lbl_rec_coding"])}</span>'
                f"<code>{html.escape(rec_code)}</code>{ICONS['copy']}</button>"
            )
        if rec_triage:
            chips_list.append(
                f'<button type="button" class="model-chip" onclick="copyModelId({html.escape(json.dumps(rec_triage))})" title="{html.escape(t["copy_model_tip"])}">'
                f'<span class="chip-lbl">{html.escape(t["lbl_rec_triage"])}</span>'
                f"<code>{html.escape(rec_triage)}</code>{ICONS['copy']}</button>"
            )
        chips_html = f'<div class="chip-row">{"".join(chips_list)}</div>' if chips_list else ""

        wake_btn_html = _lg_blue_btn(
            f'{ICONS["bolt"]} <span>{html.escape(t["btn_wakeup"])}</span>',
            sm=False,
            id_attr="wakeGlass",
        )
        wakeup_html = (
            f'<div class="verdict-actions">'
            f'<form method="POST" action="/api/wakeup" data-async="1" style="margin:0">'
            f"{state_inputs}{wake_btn_html}</form></div>"
            if wakeup_ready and bool(routing.get("wakeup_recommended"))
            else ""
        )
        fallback_reason = f'<p class="verdict-reason">{html.escape(reason)}</p>' if not roi_block_html and reason else ""

        verdict_card_html = f"""
        <section class="card verdict-card">
          <div class="verdict-top">
            <span class="status-pill"><span class="dot {dot_cls}"></span><span>{html.escape(mode_label)}</span></span>
            <span class="card-kicker">{html.escape(t['roi_kicker'])}</span>
          </div>
          <h2 class="verdict-headline">{html.escape(headline)}</h2>
          {chips_html}
          {roi_block_html or fallback_reason}
          {wakeup_html}
        </section>
        """
    else:
        verdict_card_html = f"""
        <section class="card verdict-card">
          <div class="verdict-top">
            <span class="status-pill"><span class="dot ok"></span><span>{html.escape(t['sec_routing'])}</span></span>
            <span class="card-kicker">{html.escape(t['roi_kicker'])}</span>
          </div>
          <p class="verdict-reason">{html.escape(t['advisor_empty'])}</p>
          {roi_block_html}
        </section>
        """

    # External Compute Widgets (Row 2) vs Pending Optional Pools (View 3)
    short_names = {
        "colab_cu": "Colab GPU",
        "paid_gemini_api": "GCP Credits" if is_en else "GCP 赠金",
        "flow_credits": "Flow",
        "gdrive_bus": "Drive Storage" if is_en else "云盘存储",
        "storage_drive": "Drive Storage" if is_en else "云盘存储",
        "ai_studio_daily": "AI Studio",
    }
    activate_hints = {
        "colab_cu": "colab usage",
        "flow_credits": "gflow auth login",
        "paid_gemini_api": "pro gcp-login",
    }

    paid_local_used = 0.0
    grants_card_html = ""
    gcp_console_link = ""
    active_ext: list[dict[str, Any]] = []
    pending_rows: list[str] = []

    for p in ext_pools:
        pool_id = str(p.get("pool") or "")
        pct = p.get("pct")
        tone = str(p.get("badge_tone", "muted"))
        p_title = _pick_lang(p, "title", is_en)
        p_badge = _clean_badge(_pick_lang(p, "badge", is_en))
        p_primary = _pick_lang(p, "primary", is_en)
        p_detail = _pick_lang(p, "detail", is_en)

        if pool_id == "paid_gemini_api":
            gcp_console_link = f'<a class="inline-link" href="https://console.cloud.google.com/billing/credits" target="_blank" rel="noreferrer">{html.escape(t["gcp_credits"])} {ICONS["arrow_up_right"]}</a>'
            paid_meta = p.get("meta") or {}
            g_cur = str(paid_meta.get("currency_symbol") or "$")
            fx = float(paid_meta.get("fx_units_per_usd") or 1.0) or 1.0
            paid_local_used = float(paid_meta.get("local_used_usd") or 0.0)
            grants = paid_meta.get("grants") or []
            if isinstance(grants, list) and grants:
                def _fmt_grant_usd(g_obj: dict[str, Any], key: str) -> str:
                    if privacy:
                        return "$••.••"
                    usd_key = f"{key}_usd"
                    v_usd = float(g_obj[usd_key]) if g_obj.get(usd_key) is not None else round(float(g_obj.get(key, 0)) / fx, 2)
                    if g_cur == "$":
                        return f"${v_usd:,.2f}"
                    v_nat = float(g_obj.get(key, 0))
                    nat_txt = f"{g_cur}{v_nat:,.0f}" if g_cur in ("¥", "₩") and abs(v_nat - round(v_nat)) < 1e-6 else f"{g_cur}{v_nat:,.2f}"
                    return f"${v_usd:,.2f} ({nat_txt})"

                def _fmt_used_usd(g_obj: dict[str, Any]) -> str:
                    if privacy:
                        return "-$••.••"
                    u_val = float(g_obj["used_usd"]) if g_obj.get("used_usd") is not None else round(float(g_obj.get("used", 0)) / fx, 2)
                    return f"-${u_val:,.2f}"

                g_rows = "".join(
                    f"<tr><th class='num'>{html.escape(_fmt_grant_usd(g, 'remaining'))} / {html.escape(_fmt_grant_usd(g, 'original'))}</th>"
                    f"<td class='num'>{html.escape(_fmt_used_usd(g))}</td>"
                    f"<td class='num'>{html.escape(str(g.get('end_date') or '-'))}</td></tr>"
                    for g in grants
                )
                grants_card_html = (
                    f'<section class="card">'
                    f'<div class="card-head"><h2 class="card-title">{html.escape(t["grants_summary"])}</h2>'
                    f'<div class="w-right">{gcp_console_link}<span class="status-pill num">{len(grants)}</span></div></div>'
                    f'<div class="table-wrap" tabindex="0" role="region" aria-label="{html.escape(t["grants_summary"])}">'
                    f'<table><thead><tr><th>{"剩余 / 总额" if not is_en else "Rem / Orig"}</th><th>{"已扣" if not is_en else "Used"}</th><th>{"到期日" if not is_en else "Expires"}</th></tr></thead>'
                    f"<tbody>{g_rows}</tbody></table></div></section>"
                )

        is_pending = (
            pool_id in ("colab_cu", "flow_credits", "paid_gemini_api")
            and pct is None
            and tone in ("muted", "local")
            and any(k in p_badge or k in p_primary for k in ("暂未", "未获取", "待登录", "未配置", "offline", "Login Needed", "Not configured", "Unavailable"))
        )
        if is_pending:
            hint_cmd = activate_hints.get(pool_id, "pro doctor")
            sync_gcp_glass_btn = _lg_blue_btn(
                f'{ICONS["refresh"]} <span>{html.escape(t["sync_gcp"])}</span>',
                sm=True,
            )
            sync_inline = (
                f'<form method="POST" action="/api/sync-gcp-credits" data-async="1" style="margin:0">'
                f"{state_inputs}{sync_gcp_glass_btn}</form>"
                if pool_id == "paid_gemini_api" and gcp_sync_ready
                else ""
            )
            pending_rows.append(
                f'<div class="pending-row" title="{html.escape(p_detail)}">'
                f'<div class="pending-left"><strong>{html.escape(short_names.get(pool_id, p_title))}</strong>'
                f"<code>{html.escape(hint_cmd)}</code></div>"
                f'<div class="adv-cmds">'
                f'<button type="button" class="btn ghost" onclick="copyText(this, {html.escape(json.dumps(hint_cmd))})">{ICONS["copy"]} {html.escape(t["copy_cmd"])}</button>'
                f"{sync_inline}</div></div>"
            )
        else:
            active_ext.append(p)

    has_studio_widget = any(str(p.get("pool") or "") == "ai_studio_daily" for p in active_ext)
    widget_cards: list[str] = []
    for idx, p in enumerate(active_ext):
        pool_id = str(p.get("pool") or "")
        pct = p.get("pct")
        tone = html.escape(str(p.get("badge_tone", "muted")))
        w_label = short_names.get(pool_id) or _pick_lang(p, "title", is_en)
        p_badge = _clean_badge(_pick_lang(p, "badge", is_en))
        p_primary = _pick_lang(p, "primary", is_en)
        p_detail = _pick_lang(p, "detail", is_en)
        w_val_txt = p_primary
        short_detail = p_detail[:42] + ("…" if len(p_detail) > 42 else "")
        if pool_id == "paid_gemini_api":
            p_meta = p.get("meta") or {}
            if p_meta.get("remaining_usd") is not None:
                rem_u = float(p_meta["remaining_usd"])
                bud_u = float(p_meta.get("budget_usd") or 0.0)
                w_val_txt = "$••.••" if privacy else f"${rem_u:,.2f}"
                if bud_u > 0:
                    short_detail = (
                        f"总额 ${bud_u:,.2f}" if not is_en else f"of ${bud_u:,.2f}"
                    ) if not privacy else ("总额 $••.••" if not is_en else "of $••.••")
            else:
                w_val_txt = re.sub(r"^(?:剩余\s*|≈\s*)+", "", p_primary).strip()
        elif pool_id == "ai_studio_daily":
            m_cd = re.search(r"\d+h\s*\d+m", p_primary)
            if m_cd:
                w_val_txt = m_cd.group(0)
                short_detail = "距每日重置" if not is_en else "Daily reset"
        elif pool_id in ("gdrive_bus", "storage_drive"):
            sizes = re.findall(r"\d+(?:\.\d+)?\s*[KMGT]B", p_primary)
            if len(sizes) >= 2:
                w_val_txt = sizes[0]
                m_used = re.search(r"(?:已用\s*\d+%|used\s*\d+%|\d+%\s*used)", p_primary, re.IGNORECASE)
                used_part = f" ({m_used.group(0)})" if m_used else ""
                short_detail = f"共 {sizes[1]}{used_part}" if not is_en else f"of {sizes[1]}{used_part}"
            elif len(sizes) == 1:
                w_val_txt = sizes[0]
        elif pool_id == "colab_cu":
            short_detail = p_detail.split(" / ")[0].strip() or short_detail
        elif pool_id == "flow_credits":
            parts = [s.strip() for s in p_detail.split(" / ") if s.strip()]
            non_email = [s for s in parts if "@" not in s]
            if non_email:
                short_detail = non_email[0]
        icon_cls, icon_svg = _widget_icon(pool_id)
        color = _bar_color(pool_id, float(pct)) if isinstance(pct, (int, float)) else "var(--info)"

        right_bits: list[str] = []
        if tone in ("stale", "warn", "danger") and p_badge:
            right_bits.append(f'<span class="source-badge {tone}">{html.escape(p_badge[:18])}</span>')
        if pool_id == "paid_gemini_api" and gcp_sync_ready:
            right_bits.append(
                f'<form method="POST" action="/api/sync-gcp-credits" data-async="1" style="margin:0">'
                f"{state_inputs}"
                f'<span class="lg-press-wrap"><button type="submit" class="sync-btn" title="{html.escape(t["sync_gcp"])}" aria-label="{html.escape(t["sync_gcp"])}">{ICONS["refresh"]}</button></span>'
                f"</form>"
            )
        right_html = f'<div class="w-right">{"".join(right_bits)}</div>' if right_bits else ""

        use_ring = (pool_id == "ai_studio_daily") or (not has_studio_widget and idx == len(active_ext) - 1)
        if use_ring:
            ring_svg = _ring_meter_svg(float(pct) if isinstance(pct, (int, float)) else None, color)
            body_html = (
                f'<div class="w-body-split">'
                f'<div class="w-body"><div class="w-val num">{html.escape(w_val_txt)}</div>'
                f'<div class="w-sub">{html.escape(short_detail)}</div></div>'
                f"{ring_svg}</div>"
            )
        else:
            pv = max(0.0, min(100.0, float(pct))) if isinstance(pct, (int, float)) else 0.0
            body_html = (
                f'<div class="w-body"><div class="w-val num">{html.escape(w_val_txt)}</div>'
                f'<div class="w-sub">{html.escape(short_detail)}</div></div>'
                f'<div class="w-bar"><div class="w-bar-fill" style="width:{pv:.1f}%;background:{color};"></div></div>'
            )

        widget_cards.append(
            f'<article class="card widget" title="{html.escape(p_detail)}">'
            f'<div class="w-head"><div class="w-id"><span class="w-icon {icon_cls}" aria-hidden="true">{icon_svg}</span>'
            f'<span class="w-name">{html.escape(w_label)}</span></div>{right_html}</div>'
            f"{body_html}</article>"
        )

    if not widget_cards:
        widget_cards.append(
            f'<article class="card widget">'
            f'<div class="w-head"><div class="w-id"><span class="w-icon studio" aria-hidden="true">{ICONS["clock"]}</span>'
            f'<span class="w-name">AI Studio</span></div></div>'
            f'<div class="w-body-split"><div class="w-body"><div class="w-val num">24h</div>'
            f'<div class="w-sub">{html.escape(t["runtime_fallback"])}</div></div>{_ring_meter_svg(None, "var(--purple)")}</div></article>'
        )

    grid_cols = max(1, min(5, len(widget_cards)))
    widgets_section_html = (
        f'<section id="widgetsGrid" class="widgets waterline-strip" style="--n:{grid_cols};" aria-label="{html.escape(t["sec_pools"])}">'
        f'{"".join(widget_cards)}</section>'
    )

    # Bottom Single-Line Status Dock
    stack_order = {"antigravity": 0, "agy_lens": 1, "agent_desktop": 2, "apprise": 3}
    ordered_bridges = sorted(bridges, key=lambda b: stack_order.get(str(b.get("id") or ""), 99))
    dock_pills: list[str] = []
    for b in ordered_bridges:
        b_id = str(b.get("id") or "")
        tone = str(b.get("tone", "muted"))
        dot_cls = "ok" if tone == "live" else ("warn" if tone in ("warn", "stale") else "off")
        b_name = t["dock_notify"] if b_id == "apprise" else _pick_lang(b, "name", is_en)
        b_status = _clean_badge(_pick_lang(b, "status", is_en))
        b_detail = _pick_lang(b, "detail", is_en)
        ver_match = _VERSION_RE.search(b_status)
        ver_span = f'<span class="dock-ver num">{html.escape(ver_match.group(0))}</span>' if ver_match else ""
        tip_prefix = "Apprise — " if b_id == "apprise" else ""
        dock_pills.append(
            f'<span class="dock-pill" title="{html.escape(tip_prefix + (b_detail or b_status))}">'
            f'<span class="dot {dot_cls}"></span><span>{html.escape(b_name)}</span>{ver_span}</span>'
        )
    if not dock_pills:
        dock_pills.append(
            f'<span class="dock-pill"><span class="dot ok"></span><span>{html.escape(runtime_tag)}</span></span>'
        )

    # View 2: Approvals & Task History
    deliv_map = delivery_files or {}
    red_pending = [tk for tk in others if str(tk.get("status") or "") == "BLOCKED_RED_ZONE"]
    ticket_cards: list[str] = []

    for tk in red_pending:
        rtid = str(tk.get("task_id") or "")
        raw_preview = str(tk.get("raw_markdown") or "").strip()[:360]
        approve_exec_btn = _lg_blue_btn(
            f'{ICONS["bolt"]} <span>{html.escape("批准并执行" if not is_en else "Approve & Run")}</span>',
            sm=True,
        )
        ticket_cards.append(
            f"""
            <article class="card ticket ticket-red">
              <div class="ticket-head">
                <span class="ticket-id">{html.escape(rtid)}</span>
                <div class="w-right">
                  <span class="source-badge err">{html.escape('高危开工审批' if not is_en else 'High-Risk Pre-Approval')}</span>
                  <span class="status-pill">{html.escape(str(tk['project']))}</span>
                </div>
              </div>
              <h3 class="ticket-title">{html.escape(_no_mid_dot(str(tk['title'])))}</h3>
              <p class="verdict-reason">{html.escape(_no_mid_dot(raw_preview))}</p>
              <div class="ticket-actions">
                <form method="POST" action="/api/archive-task" data-async="1" style="margin:0;">
                  {state_inputs}
                  <input type="hidden" name="task_id" value="{html.escape(rtid)}" />
                  <span class="lg-press-wrap"><button class="btn ghost dispatch-arch-btn" type="submit">{html.escape('驳回归档' if not is_en else 'Reject & Archive')}</button></span>
                </form>
                <form method="POST" action="/api/dispatch-task" data-async="1" class="dispatch-row-form">
                  {state_inputs}
                  <input type="hidden" name="task_id" value="{html.escape(rtid)}" />
                  <input type="hidden" name="approve_red" value="1" />
                  <select name="model" class="dispatch-model-sel" aria-label="{html.escape('模型档位' if not is_en else 'Model tier')}">
                    <option value="auto">Auto</option>
                    <option value="pro">Pro</option>
                    <option value="flash">Flash</option>
                  </select>
                  {approve_exec_btn}
                </form>
              </div>
            </article>
            """
        )

    for tk in awaiting:
        wt_disp = redact_path(str(tk.get("worktree_path") or ""), privacy=privacy)
        ticket_cards.append(
            f"""
            <article class="card ticket">
              <div class="ticket-head">
                <span class="ticket-id">{html.escape(str(tk['task_id']))}</span>
                <div class="w-right">
                  <span class="source-badge stale">{html.escape(_no_mid_dot(str(tk['pool'])))}</span>
                  <span class="status-pill">{html.escape(str(tk['project']))}</span>
                </div>
              </div>
              <h3 class="ticket-title">{html.escape(_no_mid_dot(str(tk['title'])))}</h3>
              <p class="ticket-meta">
                <code>{html.escape(str(tk['branch_name']))}</code>
                <code>{html.escape(str(tk['head_sha'])[:8])}</code>
                <code>{html.escape(wt_disp)}</code>
              </p>
              <details class="diff-box">
                <summary>{html.escape(t['diff_verify'])}</summary>
                <pre>{html.escape(str(tk.get('diff_stat') or ''))}\n\n--- VERIFY ---\n{html.escape(str(tk.get('verify_output') or ''))}</pre>
              </details>
              <div class="ticket-actions">
                <form method="POST" action="/api/revise" class="revise-form">
                  {state_inputs}
                  <input type="hidden" name="task_id" value="{html.escape(str(tk['task_id']))}" />
                  <input type="text" name="note" placeholder="{html.escape(t['placeholder_revise'])}" />
                  <button class="btn ghost" type="submit">{html.escape(t['btn_revise'])}</button>
                </form>
                <form method="POST" action="/api/approve" style="margin:0;">
                  {state_inputs}
                  <input type="hidden" name="task_id" value="{html.escape(str(tk['task_id']))}" />
                  {_lg_blue_btn(f"{ICONS['check']} <span>{html.escape(t['btn_approve'])}</span>", sm=True)}
                </form>
              </div>
            </article>
            """
        )

    if ticket_cards:
        approvals_html = f'<div class="tickets-grid">{"".join(ticket_cards)}</div>'
    else:
        approvals_html = (
            f'<article class="card empty-card">'
            f'<span class="empty-icon" aria-hidden="true">{ICONS["check"]}</span>'
            f'<div class="card-title">{html.escape(t["awaiting_clear"])}</div>'
            f"</article>"
        )

    active_others = [tk for tk in others if str(tk.get("status") or "") not in ("ARCHIVED", "BLOCKED_RED_ZONE")]
    archived_others = [tk for tk in others if str(tk.get("status") or "") == "ARCHIVED"]

    history_row_list: list[str] = []
    for tk in active_others[:12]:
        st = str(tk.get("status") or "")
        tid = str(tk.get("task_id") or "")
        proj = str(tk.get("project") or "")
        zone = str(tk.get("zone") or "YELLOW").upper()
        if zone not in ("GREEN", "YELLOW", "RED"):
            zone = "YELLOW"
        ts_disp, ts_raw = _fmt_human_time(str(tk.get("updated_at") or ""))
        st_cls = "live" if st in ("RUNNING", "DONE", "MERGED") else ("stale" if st in ("READY", "REVISION_REQUESTED", "NEEDS_INPUT") else "muted")
        st_map_zh = {"DONE": "已完成", "RUNNING": "执行中", "NEEDS_INPUT": "待确认", "MERGED": "已合入"}
        st_map_en = {"DONE": "Done", "RUNNING": "Running", "NEEDS_INPUT": "Needs Input", "MERGED": "Merged"}
        st_label = (st_map_en if is_en else st_map_zh).get(st, _no_mid_dot(st))
        st_tip = ("请在 Antigravity 侧边栏确认权限弹窗" if not is_en else "Confirm permission in Antigravity sidebar") if st == "NEEDS_INPUT" else ""
        zone_sel = (
            f'<select class="zone-sel zone-{zone.lower()}" data-zone-task="{html.escape(tid)}" aria-label="{html.escape("危险级" if not is_en else "Risk level")}">'
            f'<option value="GREEN"{" selected" if zone == "GREEN" else ""}>{html.escape("低" if not is_en else "Low")}</option>'
            f'<option value="YELLOW"{" selected" if zone == "YELLOW" else ""}>{html.escape("中" if not is_en else "Med")}</option>'
            f'<option value="RED"{" selected" if zone == "RED" else ""}>{html.escape("高" if not is_en else "High")}</option>'
            f"</select>"
        )
        exact_f = (task_deliveries or {}).get(tid, "")
        proj_deliveries = deliv_map.get(proj) or []
        chosen_f = exact_f or (proj_deliveries[0] if task_deliveries is None and proj_deliveries else "")
        preview_btn = ""
        if chosen_f:
            preview_url = f"/api/delivery/{urllib.parse.quote(proj)}/{urllib.parse.quote(chosen_f)}"
            preview_btn = (
                f'<span class="lg-press-wrap"><a class="btn ghost dispatch-arch-btn" href="{html.escape(preview_url)}" target="_blank" rel="noreferrer" '
                f'title="{html.escape(chosen_f)}">{html.escape("预览产物" if not is_en else "Preview")} {ICONS["arrow_up_right"]}</a></span>'
            )
        archive_form = (
            f'<form method="POST" action="/api/archive-task" data-async="1" class="dispatch-row-form">'
            f"{state_inputs}"
            f'<input type="hidden" name="task_id" value="{html.escape(tid)}" />'
            f'<span class="lg-press-wrap"><button type="submit" class="btn ghost dispatch-arch-btn">{html.escape("归档" if not is_en else "Archive")}</button></span>'
            f"</form>"
        )
        if st in ("READY", "REVISION_REQUESTED", "FAILED"):
            run_glass_btn = _lg_blue_btn(html.escape("一键执行" if not is_en else "Run Now"), sm=True)
            action_cell = (
                f'<div class="dispatch-cell-actions">'
                f'<form method="POST" action="/api/dispatch-task" data-async="1" class="dispatch-row-form">'
                f"{state_inputs}"
                f'<input type="hidden" name="task_id" value="{html.escape(tid)}" />'
                f'<select name="model" class="dispatch-model-sel" aria-label="{html.escape("模型档位" if not is_en else "Model tier")}">'
                f'<option value="auto">Auto</option>'
                f'<option value="flash">Flash</option>'
                f'<option value="pro">Pro</option></select>'
                f"{run_glass_btn}"
                f"</form>"
                f"{preview_btn}"
                f"{archive_form}"
                f"</div>"
            )
        elif st == "NEEDS_INPUT":
            focus_btn = _lg_blue_btn(html.escape("去 Antigravity 确认" if not is_en else "Open Antigravity"), sm=True)
            action_cell = (
                f'<div class="dispatch-cell-actions">'
                f'<form method="POST" action="/api/focus-antigravity" data-async="1" class="dispatch-row-form">'
                f"{state_inputs}{focus_btn}</form>"
                f"{preview_btn}"
                f"{archive_form}"
                f"</div>"
            )
        else:
            action_cell = f'<div class="dispatch-cell-actions">{preview_btn}{archive_form}</div>'
        history_row_list.append(
            f"<tr><th><code>{html.escape(tid)}</code></th>"
            f"<td>{html.escape(proj)}</td>"
            f"<td>{html.escape(_no_mid_dot(str(tk['title'])))}</td>"
            f"<td>{zone_sel}</td>"
            f"<td><span class='source-badge {st_cls}' title='{html.escape(st_tip)}'>{html.escape(st_label)}</span></td>"
            f"<td class='num' title='{html.escape(ts_raw)}'>{html.escape(ts_disp)}</td>"
            f"<td class='col-actions'>{action_cell}</td></tr>"
        )
    history_rows = "".join(history_row_list)

    repo_names = [str(r.get("project") or "") for r in repos if r.get("project")]
    default_proj = "test" if "test" in repo_names else (repo_names[0] if repo_names else "")
    proj_opts = "".join(
        f'<option value="{html.escape(rn)}"{" selected" if rn == default_proj else ""}>{html.escape(rn)}</option>'
        for rn in repo_names
    )
    quick_create_html = (
        f'<section class="card quick-create-card">'
        f'<form method="POST" action="/api/create-task" data-async="1" class="quick-create-form">'
        f"{state_inputs}"
        f'<select name="project" class="dispatch-model-sel" aria-label="{html.escape("目标项目" if not is_en else "Project")}">{proj_opts}</select>'
        f'<input type="text" name="title" class="quick-create-input" required placeholder="{html.escape("输入一句话需求直接派单（例：做一个 10 分钟专注番茄钟 HTML）" if not is_en else "Describe a task to queue directly into INBOX.md...")}" />'
        f'{_lg_blue_btn(html.escape("派单" if not is_en else "Queue Task"), sm=True)}'
        f"</form></section>"
        if repo_names
        else ""
    )

    turbo_pill_html = (
        f'<form method="POST" action="/api/toggle-turbo" data-async="1" style="margin:0;">'
        f"{state_inputs}"
        f'<input type="hidden" name="enabled" value="{"0" if turbo_enabled else "1"}" />'
        f'<span class="lg-press-wrap"><button type="submit" class="btn ghost turbo-pill{" is-on" if turbo_enabled else ""}" '
        f'title="{html.escape("开启后低危(绿色)任务进单将自动派发 Flash 执行" if not is_en else "Auto-dispatch low-risk GREEN tasks with Flash")}">'
        f'<span class="dot {"ok" if turbo_enabled else "off"}"></span>'
        f'<span>{html.escape(("低危自动派单: 开" if turbo_enabled else "低危自动派单: 关") if not is_en else ("Low-Risk Auto-Dispatch: ON" if turbo_enabled else "Low-Risk Auto-Dispatch: OFF"))}</span>'
        f"</button></span></form>"
    )

    if archived_others:
        arch_rows_html_list: list[str] = []
        for tk in archived_others[:20]:
            atid = str(tk.get("task_id") or "")
            ats_disp, ats_raw = _fmt_human_time(str(tk.get("updated_at") or ""))
            unarchive_form = (
                f'<div class="dispatch-cell-actions">'
                f'<form method="POST" action="/api/unarchive-task" data-async="1" class="dispatch-row-form">'
                f"{state_inputs}"
                f'<input type="hidden" name="task_id" value="{html.escape(atid)}" />'
                f'<span class="lg-press-wrap"><button type="submit" class="btn ghost dispatch-arch-btn">{html.escape("取消归档" if not is_en else "Restore")}</button></span>'
                f"</form></div>"
            )
            arch_rows_html_list.append(
                f"<tr><th><code>{html.escape(atid)}</code></th>"
                f"<td>{html.escape(str(tk['project']))}</td>"
                f"<td>{html.escape(_no_mid_dot(str(tk['title'])))}</td>"
                f"<td><span class='source-badge muted'>{html.escape('已归档' if not is_en else 'ARCHIVED')}</span></td>"
                f"<td class='num' title='{html.escape(ats_raw)}'>{html.escape(ats_disp)}</td>"
                f"<td class='col-actions'>{unarchive_form}</td></tr>"
            )
        archived_section_html = (
            f'<details class="card archive-drawer">'
            f'<summary class="archive-summary">'
            f'<span class="archive-summary-left"><span class="card-title">{html.escape("已归档任务" if not is_en else "Archived Tasks")}</span>'
            f'<span class="status-pill num">{len(archived_others)}</span></span>'
            f"</summary>"
            f'<div class="table-wrap archive-table-wrap">'
            f'<table><thead><tr><th>{html.escape(t["th_id"])}</th><th>{html.escape(t["th_proj"])}</th><th>{html.escape(t["th_title"])}</th><th>{html.escape(t["th_status"])}</th><th>{html.escape(t["th_updated"])}</th><th class="col-actions">{html.escape("操作" if not is_en else "Action")}</th></tr></thead>'
            f'<tbody>{"".join(arch_rows_html_list)}</tbody></table>'
            f"</div></details>"
        )
    else:
        archived_section_html = ""

    # View 3: System, Pending Pools, GCP Grants, Advisor & AI-Projects Matrix
    pending_body = (
        f'<div class="pending-list">{"".join(pending_rows)}</div>'
        if pending_rows
        else f'<div class="verdict-reason">{html.escape(t["pending_clear"])}</div>'
    )
    pending_card_html = (
        f'<section class="card pending-strip">'
        f'<div class="card-head"><h2 class="card-title">{html.escape(t["sec_pending"])}</h2>'
        f'<span class="status-pill num">{len(pending_rows)}</span></div>'
        f"{pending_body}</section>"
    )

    actionable_advisor = [
        item for item in advisor if item.get("kind") != "roi" and str(item.get("command") or "") != "agy-lens"
    ]
    advisor_rows: list[str] = []
    for item in actionable_advisor:
        sev = str(item.get("severity", "info"))
        dot_cls = "warn" if sev == "urgent" else ("info" if sev == "opportunity" else "ok")
        cmd_hint = str(item.get("command") or "")
        run_btn = ""
        if cmd_hint in ("pro wakeup", "ultra wakeup") and wakeup_ready:
            run_btn = (
                f'<form method="POST" action="/api/wakeup" data-async="1" style="margin:0">'
                f"{state_inputs}"
                f'<button type="submit" class="btn primary">{ICONS["bolt"]} {html.escape(t["run_now"])}</button></form>'
            )
        elif cmd_hint in ("pro sync-gcp-credits", "ultra sync-gcp-credits") and gcp_sync_ready:
            run_btn = (
                f'<form method="POST" action="/api/sync-gcp-credits" data-async="1" style="margin:0">'
                f"{state_inputs}"
                f'<button type="submit" class="btn primary">{ICONS["refresh"]} {html.escape(t["run_now"])}</button></form>'
            )

        if cmd_hint.startswith("https://"):
            cmd_html = f'<div class="adv-cmds"><a class="inline-link" href="{html.escape(cmd_hint)}" target="_blank" rel="noreferrer">{html.escape(cmd_hint)} {ICONS["arrow_up_right"]}</a></div>'
        elif cmd_hint:
            cmd_html = (
                f'<div class="adv-cmds"><code>{html.escape(cmd_hint)}</code>'
                f'<button type="button" class="btn ghost" onclick="copyText(this, {html.escape(json.dumps(cmd_hint))})">{ICONS["copy"]} {html.escape(t["copy_cmd"])}</button>'
                f"{run_btn}</div>"
            )
        else:
            cmd_html = ""

        advisor_rows.append(
            f'<div class="advice-item">'
            f'<div class="advice-text"><span class="dot {dot_cls}"></span>'
            f'<span>{html.escape(_pick_lang(item, "title", is_en))}</span></div>'
            f"{cmd_html}</div>"
        )
    advisor_body = (
        f'<div class="advice-list">{"".join(advisor_rows)}</div>'
        if advisor_rows
        else f'<div class="verdict-reason">{html.escape(t["advisor_empty"])}</div>'
    )

    repo_rows = "".join(
        f"<tr><th>{html.escape(str(r['project']))}</th>"
        f"<td><code>{html.escape(redact_path(str(r['local_path']), privacy=privacy))}</code></td>"
        f"<td>{html.escape(_no_mid_dot(str(r['summary'])))}</td>"
        f"<td class='num'>{html.escape(str(r['updated']))}</td></tr>"
        for r in repos
    )

    secret_placeholder = "已配置（留空保持不变）" if not is_en else "Configured (leave blank to keep)"
    empty_placeholder = "未设置（留空不改）" if not is_en else "Not set (optional)"
    budget_val = f"{runtime.paid_api_monthly_usd:g}" if runtime.paid_api_monthly_usd > 0 else ""

    test_alert_btn = (
        f'<button type="button" class="btn" onclick="sendTestAlert(this, \'/api/notify-test\')">{ICONS["bell"]} {html.escape(t["btn_test_push"])}</button>'
        if runtime.notify_enabled
        else ""
    )

    star_i18n_json = json.dumps(
        {
            "promptTitle": t["star_prompt_title"],
            "promptDesc": t["star_prompt_desc"],
            "cta": t["star_cta"],
            "starring": t["star_starring"],
            "openGh": t["star_open_gh"],
            "dismiss": t["star_dismiss"],
            "thanksTitle": t["star_thanks_title"],
            "thanksDesc": t["star_thanks_desc"],
            "starIcon": ICONS["star"],
            "sparkleIcon": ICONS["sparkle"],
        },
        ensure_ascii=False,
    )
    update_i18n_json = json.dumps(
        {
            "checking": t["upd_checking"],
            "now": t["upd_now"],
            "updating": t["upd_updating"],
            "restarting": t["upd_restarting"],
            "latest": t["upd_latest"],
            "offline": t["upd_offline"],
            "behind": t["upd_behind"],
        },
        ensure_ascii=False,
    )
    js_block = (
        _load_static_asset("cockpit.js").replace("__LOCAL_PAID_USD__", f"{paid_local_used:.6f}")
        .replace("__COPIED_LABEL__", json.dumps(t["copied"], ensure_ascii=False))
        .replace("__COPY_LABEL__", json.dumps(t["copy_cmd"], ensure_ascii=False))
        .replace("__COPY_ERR_LABEL__", json.dumps(t["copy_err"], ensure_ascii=False))
        .replace("__CSRF_TOKEN__", json.dumps(csrf_token))
        .replace("__GITHUB_REPO_URL__", json.dumps(GITHUB_REPO_URL))
        .replace("__APP_VERSION__", json.dumps(__version__))
        .replace("__STAR_I18N__", star_i18n_json)
        .replace("__UPDATE_I18N__", update_i18n_json)
        .replace("__PAGE_LANG__", json.dumps(use_lang))
    )

    privacy_icon = ICONS["eye_off"] if privacy else ICONS["eye"]
    privacy_label = t["btn_privacy_off"] if privacy else t["btn_privacy_on"]
    needs_input_count = sum(1 for tk in others if str(tk.get("status") or "") == "NEEDS_INPUT")
    total_pending_tickets = len(awaiting) + len(red_pending) + needs_input_count
    nav_badge_html = f'<span class="nav-badge num">{total_pending_tickets}</span>' if total_pending_tickets else ""

    return f"""<!doctype html>
<html lang="{'en' if is_en else 'zh-CN'}">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<meta name="color-scheme" content="light dark" />
<script>
(function(){{
  try {{
    var saved = localStorage.getItem('color-scheme');
    if (!saved) {{
      var legacy = localStorage.getItem('fleet_theme');
      if (legacy === 'light' || legacy === 'dark') saved = legacy;
    }}
    if (saved === 'light' || saved === 'dark') {{
      document.querySelector('meta[name="color-scheme"]').content = saved;
      document.documentElement.setAttribute('data-theme', saved);
    }}
  }} catch (e) {{}}
}})();
</script>
<title>{html.escape(t['page_title'])}</title>
<link rel="stylesheet" href="/assets/lg/liquid-glass.css">
<style>
{_load_static_asset("cockpit.css")}
</style>
</head>
<body>
<header id="lgTopbar" class="topbar">
  <div class="lg-content topbar-inner">
    <div class="brand" title="{html.escape(runtime_tag)}">
      <span class="brand-dot" aria-hidden="true"></span>
      <h1 class="brand-title">{html.escape(t['brand_short'])}</h1>
    </div>

    <div id="navSeg" class="nav-seg" role="tablist" aria-label="Primary Navigation">
      <button type="button" id="tab-overview" role="tab" aria-selected="true" aria-controls="view-overview" data-value="overview" aria-pressed="true">
        <span>{html.escape(t['nav_overview'])}</span>
      </button>
      <button type="button" id="tab-roi" role="tab" aria-selected="false" aria-controls="view-roi" data-value="roi" aria-pressed="false">
        <span>{html.escape(t['nav_roi'])}</span>
      </button>
      <button type="button" id="tab-approval" role="tab" aria-selected="false" aria-controls="view-approval" data-value="approval" aria-pressed="false">
        <span>{html.escape(t['nav_approval'])}</span>{nav_badge_html}
      </button>
      <button type="button" id="tab-system" role="tab" aria-selected="false" aria-controls="view-system" data-value="system" aria-pressed="false">
        <span>{html.escape(t['nav_system'])}</span>
      </button>
    </div>

    <div class="toolbar">
      <form method="POST" action="/api/refresh-telemetry" data-async="1" style="margin:0;display:inline-flex;">
        {state_inputs}
        <span class="lg-press-wrap"><button id="btnRefresh" class="icon-btn" type="submit" title="{html.escape(t['btn_refresh'])}" aria-label="{html.escape(t['btn_refresh'])}">{ICONS['refresh']}</button></span>
      </form>
      <span class="lg-press-wrap"><button class="icon-btn" type="button" onclick="openSettingsModal()" title="{html.escape(t['btn_settings'])}" aria-label="{html.escape(t['btn_settings'])}">{ICONS['sliders']}</button></span>
      <span class="lg-press-wrap"><a class="icon-btn" data-active="{'1' if privacy else '0'}" href="/?privacy={next_privacy}&lang={use_lang}" title="{html.escape(privacy_label)}" aria-label="{html.escape(privacy_label)}">{privacy_icon}</a></span>
      <div id="lgLangSeg" class="lang-seg" role="group" aria-label="Language" data-current="{use_lang}" data-privacy="{priv_val}">
        <button type="button" data-value="zh" aria-pressed="{'true' if use_lang == 'zh' else 'false'}">中</button>
        <button type="button" data-value="en" aria-pressed="{'true' if use_lang == 'en' else 'false'}">EN</button>
      </div>
      <span class="lg-press-wrap"><button class="icon-btn" type="button" id="themeBtn" onclick="toggleTheme()" title="{html.escape(t['btn_theme_title'])}" aria-label="{html.escape(t['btn_theme_title'])}">{ICONS['sun']}{ICONS['moon']}</button></span>
    </div>
  </div>
</header>

<main class="wrap">
  {banner_html}

  <section id="view-overview" class="view is-active" role="tabpanel" aria-labelledby="tab-overview">
    <div class="hero">
      <section class="card gauges-card">
        <div class="card-head">
          <span class="card-kicker">{html.escape(t['sec_gauges'])}</span>
          <span class="status-pill"><span class="dot ok"></span><span>{html.escape(t['live_tag'])}</span></span>
        </div>
        <div class="gauges-grid">{gauges_html}</div>
      </section>
      {verdict_card_html}
    </div>

    {widgets_section_html}

    <div id="statusDock" class="dock" role="contentinfo">
      <div class="lg-content dock-inner">
        <div class="dock-pills">{''.join(dock_pills)}</div>
        <div class="dock-right">
          <span class="app-ver num">v{html.escape(__version__)}</span>
          <span class="lg-press-wrap"><button type="button" class="btn ghost" id="btnCheckUpdate" onclick="checkForUpdates(true)">{ICONS['download']} <span>{html.escape(t['btn_check_update'])}</span></button></span>
          <a class="inline-link" href="{html.escape(GITHUB_REPO_URL)}" target="_blank" rel="noreferrer">{html.escape(t['github_repo'])} {ICONS['arrow_up_right']}</a>
        </div>
      </div>
    </div>
  </section>

  <section id="view-roi" class="view" role="tabpanel" aria-labelledby="tab-roi">
    <div class="stack">
      <div class="pt-toolbar">
        <select id="ptRangeSelect" class="pt-range-select" aria-label="{html.escape('统计时间范围' if not is_en else 'Analytics range')}">
          <option value="weeklyQuota">{html.escape('本轮周限额内用量' if not is_en else 'Current weekly quota')}</option>
          <option value="today">{html.escape('今天' if not is_en else 'Today')}</option>
          <option value="24h">{html.escape('最近 24 小时' if not is_en else 'Last 24 hours')}</option>
          <option value="week">{html.escape('本周' if not is_en else 'This week')}</option>
          <option value="30d">{html.escape('近 30 天' if not is_en else 'Last 30 days')}</option>
        </select>
        <span id="ptRangeSummary" class="pt-range-sub num"></span>
      </div>

      <div class="tok-kpi-grid">
        <article class="card tok-kpi">
          <span class="tok-kpi-lbl">{html.escape('总 Tokens' if not is_en else 'Total Tokens')}</span>
          <span class="tok-kpi-val num" id="ptKpiTokens">{_fmt_tok(int((lens or {}).get('all_tokens') or 0))}</span>
          <span class="tok-kpi-sub num" id="ptKpiTokensSub">{html.escape('输入 ' if not is_en else 'In ')}{_fmt_tok(int((lens or {}).get('input_tokens') or 0))} / {html.escape('输出 ' if not is_en else 'Out ')}{_fmt_tok(int((lens or {}).get('output_tokens') or 0))}</span>
        </article>
        <article class="card tok-kpi">
          <span class="tok-kpi-lbl">{html.escape('缓存命中率' if not is_en else 'Cache Hit Rate')}</span>
          <span class="tok-kpi-val num" id="ptKpiCache" style="color:var(--ok);">{float((lens or {}).get('cache_hit_pct') or 0.0):.1f}%</span>
          <span class="tok-kpi-sub num" id="ptKpiCacheSub">{html.escape('缓存复用 ' if not is_en else 'Cache read ')}{_fmt_tok(int((lens or {}).get('cache_read_tokens') or 0))}</span>
        </article>
        <article class="card tok-kpi">
          <span class="tok-kpi-lbl">{html.escape('请求次数' if not is_en else 'Requests')}</span>
          <span class="tok-kpi-val num" id="ptKpiReqs">{int((lens or {}).get('all_calls') or (lens or {}).get('d7_calls') or 0):,}</span>
          <span class="tok-kpi-sub num" id="ptKpiReqsSub">{html.escape('活跃 ' if not is_en else 'Active ')}{int((lens or {}).get('active_days') or 0)} {html.escape('天' if not is_en else 'days')}</span>
        </article>
        <article class="card tok-kpi">
          <span class="tok-kpi-lbl">{html.escape('API 等价费用' if not is_en else 'API-Eqv Cost')}</span>
          <span class="tok-kpi-val num" id="ptKpiCost">{html.escape('$••.••' if privacy else f'${float((lens or {}).get("d30_usd") or d7_usd):,.2f}')}</span>
          <span class="tok-kpi-sub num" id="ptKpiCostSub">{(float((lens or {}).get("d30_usd") or d7_usd) / plan_cost):.2f}× {html.escape('回本' if not is_en else 'ROI')}</span>
        </article>
      </div>

      <section class="card pt-card">
        <div class="card-head">
          <h2 class="card-title">{html.escape('用量热力图' if not is_en else 'Usage Heatmap')}</h2>
          <div class="pt-metric-tabs" id="ptMetricTabs" role="tablist">
            <button type="button" class="pt-mtab is-active" data-metric="tokens" role="tab" aria-selected="true">Token</button>
            <button type="button" class="pt-mtab" data-metric="requests" role="tab" aria-selected="false">{html.escape('请求' if not is_en else 'Requests')}</button>
            <button type="button" class="pt-mtab" data-metric="cost" role="tab" aria-selected="false">{html.escape('费用' if not is_en else 'Cost')}</button>
          </div>
        </div>
        <div id="ptHeatmap" class="pt-heat-grid" aria-label="{html.escape('用量热力图' if not is_en else 'Usage Heatmap')}"></div>
        <div id="ptHeatAxis" class="pt-heat-axis num"></div>
      </section>

      <section class="card pt-card">
        <div class="card-head">
          <h2 class="card-title">{html.escape('模型健康时间线' if not is_en else 'Model Health Timeline')}</h2>
          <span id="ptHealthOverall" class="pt-health-overall num"></span>
        </div>
        <div id="ptHealthRows" class="pt-health-rows"></div>
      </section>

      <section class="card pt-card">
        <div class="card-head">
          <h2 class="card-title">{html.escape('用量分布' if not is_en else 'Usage Distribution')}</h2>
          <span id="ptDistBadge" class="status-pill num"></span>
        </div>
        <div id="ptDistRings" class="pt-dist-rings"></div>
        <div id="ptDistTable" class="pt-dist-table"></div>
      </section>

      <section class="card">
        <div class="card-head">
          <h2 class="card-title">{html.escape(t['sec_dispatch'])}</h2>
        </div>
        <div class="dispatch-grid">
          <div class="dispatch-tile">
            <div>
              <h3>{html.escape('Colab L4 GPU 派单（强制自动停机）' if not is_en else 'Colab L4 GPU Offload (Auto-Stop)')}</h3>
              <p>{html.escape('把重型脚本、评测与批量渲染甩给 200 CU 云端显卡，跑完自动关机停表' if not is_en else 'Offload heavy scripts to 200 CU cloud L4 GPU with mandatory auto-stop')}</p>
            </div>
            <div class="dispatch-foot">
              <code>pro colab-run --gpu L4 script.py</code>
              <button type="button" class="btn ghost" onclick="copyText(this, 'pro colab-run --gpu L4 script.py')">{ICONS['copy']} {html.escape(t['copy_cmd'])}</button>
            </div>
          </div>
          <div class="dispatch-tile">
            <div>
              <h3>{html.escape('双 Google 账号一键清缓存切换' if not is_en else 'Clean Multi-Account Switch')}</h3>
              <p>{html.escape('A 号 5h 池见底切 B 号前运行，清空旧账号快照与 Cookie 不碰代码' if not is_en else 'Clear stale telemetry snapshots & cookies before switching Google accounts')}</p>
            </div>
            <div class="dispatch-foot">
              <code>pro switch-account --plan pro</code>
              <button type="button" class="btn ghost" onclick="copyText(this, 'pro switch-account --plan pro')">{ICONS['copy']} {html.escape(t['copy_cmd'])}</button>
            </div>
          </div>
          <div class="dispatch-tile">
            <div>
              <h3>{html.escape('Vertex AI 99% 拉闸应急恢复' if not is_en else 'Vertex AI Emergency Re-Enable')}</h3>
              <p>{html.escape('若月中触发 99% 预算硬停需提前恢复 Vertex AI，终端执行此命令' if not is_en else 'Manually re-enable Vertex AI if 99% budget guard paused it mid-month')}</p>
            </div>
            <div class="dispatch-foot">
              <code>gcloud services enable aiplatform.googleapis.com --project=&lt;PROJECT_ID&gt;</code>
              <button type="button" class="btn ghost" onclick="copyText(this, 'gcloud services enable aiplatform.googleapis.com --project=<PROJECT_ID>')">{ICONS['copy']} {html.escape(t['copy_cmd'])}</button>
            </div>
          </div>
          <div class="dispatch-tile">
            <div>
              <h3>{html.escape('快捷控制操作' if not is_en else 'Quick Control Actions')}</h3>
              <p>{html.escape('手动拨动 5h 重置时钟或抓取最新 GCP 生效赠金账单' if not is_en else 'Trigger 5h rolling clock or refresh live GCP billing credits')}</p>
            </div>
            <div class="dispatch-foot">
              {(f'<form method="POST" action="/api/wakeup" data-async="1" style="margin:0">{state_inputs}<button type="submit" class="btn primary">{ICONS["bolt"]} {html.escape(t["btn_wakeup"])}</button></form>' if wakeup_ready else '')}
              {(f'<form method="POST" action="/api/sync-gcp-credits" data-async="1" style="margin:0">{state_inputs}<button type="submit" class="btn">{ICONS["refresh"]} {html.escape(t["sync_gcp"])}</button></form>' if gcp_sync_ready else '')}
            </div>
          </div>
        </div>
      </section>
    </div>
  </section>

  <section id="view-approval" class="view" role="tabpanel" aria-labelledby="tab-approval">
    <div class="stack">
      {approvals_html}
      {quick_create_html}
      <section class="card">
        <div class="card-head">
          <div class="archive-summary-left">
            <h2 class="card-title">{html.escape(t['sec_history'])}</h2>
            <span class="status-pill num">{len(active_others)}</span>
          </div>
          {turbo_pill_html}
        </div>
        <div class="table-wrap" tabindex="0" role="region" aria-label="{html.escape(t['sec_history'])}">
          <table>
            <thead><tr><th>{html.escape(t['th_id'])}</th><th>{html.escape(t['th_proj'])}</th><th>{html.escape(t['th_title'])}</th><th>{html.escape('危险级' if not is_en else 'Risk')}</th><th>{html.escape(t['th_status'])}</th><th>{html.escape(t['th_updated'])}</th><th class="col-actions">{html.escape('操作' if not is_en else 'Action')}</th></tr></thead>
            <tbody>{history_rows or f'<tr><td colspan="7">{html.escape(t["no_rows"])}</td></tr>'}</tbody>
          </table>
        </div>
      </section>
      {archived_section_html}
    </div>
  </section>

  <section id="view-system" class="view" role="tabpanel" aria-labelledby="tab-system">
    <div class="stack">
      <div class="sys-grid">
        <div class="sys-left">
          {pending_card_html}
          {grants_card_html}
        </div>
        <section class="card">
          <div class="card-head">
            <h2 class="card-title">{html.escape(t['sec_advisor'])}</h2>
            <span class="status-pill num">{len(actionable_advisor)}</span>
          </div>
          {advisor_body}
        </section>
      </div>

      <section class="card">
        <div class="card-head">
          <h2 class="card-title">{html.escape(t['sec_matrix'])}</h2>
          <span class="status-pill num">{len(repos)}</span>
        </div>
        <div class="table-wrap" tabindex="0" role="region" aria-label="{html.escape(t['sec_matrix'])}">
          <table>
            <thead><tr><th>{html.escape(t['th_proj'])}</th><th>{html.escape(t['th_path'])}</th><th>{html.escape(t['th_summary'])}</th><th>{html.escape(t['th_updated'])}</th></tr></thead>
            <tbody>{repo_rows or f'<tr><td colspan="4">{html.escape(t["no_rows"])}</td></tr>'}</tbody>
          </table>
        </div>
      </section>
    </div>
  </section>
</main>

<aside id="updatePrompt" class="update-prompt" role="region" aria-label="Update Available">
  <div class="star-head">
    <div class="star-title-wrap">
      <span class="update-badge-icon">{ICONS['download']}</span>
      <strong>{html.escape(t['upd_title'])}</strong>
      <span class="update-ver-pill num" id="updateVerPill"></span>
    </div>
    <button type="button" class="star-close" onclick="dismissUpdatePrompt(true)" aria-label="Close">{ICONS['close']}</button>
  </div>
  <div class="star-desc" id="updatePromptDesc"></div>
  <div class="star-actions">
    <a class="inline-link" id="updateDiffLink" href="{html.escape(GITHUB_REPO_URL)}" target="_blank" rel="noreferrer" style="margin-right:auto;">{html.escape(t['upd_view_diff'])} {ICONS['arrow_up_right']}</a>
    <button type="button" class="btn ghost" onclick="dismissUpdatePrompt(true)">{html.escape(t['upd_later'])}</button>
    <button type="button" class="btn update-cta" id="updateActionBtn" onclick="runSelfUpdate()">{html.escape(t['upd_now'])}</button>
  </div>
</aside>

<aside id="starPrompt" class="star-prompt" role="region" aria-label="GitHub Star">
  <div class="star-head">
    <div class="star-title-wrap">
      <span class="star-badge-icon" id="starPromptIcon">{ICONS['star']}</span>
      <strong id="starPromptTitle">{html.escape(t['star_prompt_title'])}</strong>
    </div>
    <button type="button" class="star-close" onclick="dismissStarPrompt()" aria-label="Close">{ICONS['close']}</button>
  </div>
  <div class="star-desc" id="starPromptDesc">{html.escape(t['star_prompt_desc'])}</div>
  <div class="star-actions" id="starPromptActions">
    <button type="button" class="btn ghost" onclick="dismissStarPrompt()">{html.escape(t['star_dismiss'])}</button>
    <button type="button" class="btn star-cta" id="starActionBtn" onclick="starInPlace()">{html.escape(t['star_cta'])}</button>
  </div>
</aside>

<div id="toast" class="toast" role="status" aria-live="polite"></div>

<dialog id="settingsModal" closedby="any" aria-labelledby="settingsModalTitle">
  <div class="dlg-head">
    <h2 id="settingsModalTitle" class="card-title">{html.escape(t['modal_title'])}</h2>
    <button type="button" class="btn ghost" onclick="document.getElementById('settingsModal').close()" aria-label="{html.escape(t['btn_cancel'])}">{ICONS['close']}</button>
  </div>
  <div class="dlg-desc">{html.escape(t['modal_desc'])}</div>
  <div class="presets">
    <span>{html.escape(t['preset_label'])}</span>
    <button type="button" class="btn" onclick="setBudgetPreset(10)">Pro ($10)</button>
    <button type="button" class="btn" onclick="setBudgetPreset(30)">3M ($30)</button>
    <button type="button" class="btn" onclick="setBudgetPreset(100)">$100</button>
  </div>
  <form method="POST" action="/api/settings">
    {state_inputs}
    <div class="form-grid">
      <div class="field">
        <label for="inp_budget">{html.escape(t['lbl_budget'])}</label>
        <input id="inp_budget" type="number" step="0.01" min="0" name="PAID_API_MONTHLY_USD" value="{html.escape(budget_val)}" placeholder="10" />
      </div>
      <div class="field">
        <label for="inp_ext">{html.escape(t['lbl_ext_used'])}</label>
        <input id="inp_ext" type="number" step="0.01" min="0" name="PAID_API_EXTERNAL_USED_USD" value="{runtime.paid_api_external_used_usd:g}" />
      </div>
      <div class="field full">
        <label for="inp_rem_quick">{html.escape(t['lbl_rem_quick'])}</label>
        <input id="inp_rem_quick" type="number" step="0.01" min="0" placeholder="e.g. 10.00" oninput="syncExternalFromRemaining()" />
      </div>
      <div class="field">
        <label>{html.escape(t['lbl_flow_cap'])}</label>
        <input type="number" step="100" min="0" name="FLOW_MONTHLY_CREDITS" value="{runtime.flow_monthly_credits:g}" />
      </div>
      <div class="field">
        <label>{html.escape(t['lbl_colab_cap'])}</label>
        <input type="number" step="10" min="0" name="COLAB_MONTHLY_CU" value="{runtime.colab_monthly_cu:g}" />
      </div>
      <div class="field">
        <label>{html.escape(t['lbl_model'])}</label>
        <input type="text" name="GEMINI_TRIAGE_MODEL" value="{html.escape(runtime.gemini_triage_model)}" />
      </div>
      <div class="field">
        <label>{html.escape(t['lbl_proxy'])}</label>
        <input type="text" name="FLEET_PROXY" value="{html.escape(runtime.fleet_proxy)}" placeholder="http://127.0.0.1:1082" />
      </div>
      <div class="field full">
        <label>{html.escape(t['lbl_notify'])}</label>
        <div class="notify-row">
          <input type="text" name="FLEET_NOTIFY_URLS" value="{html.escape(runtime.fleet_notify_urls)}" placeholder="tgram://BOT_TOKEN/CHAT_ID" style="flex:1;" />
          {test_alert_btn}
        </div>
      </div>
      <div class="field full">
        <label>{html.escape(t['lbl_api_key'])}</label>
        <input type="password" name="GEMINI_PAID_API_KEY" value="" placeholder="{html.escape(secret_placeholder if runtime.paid_api_enabled else empty_placeholder)}" autocomplete="off" />
      </div>
      <div class="field">
        <label>{html.escape(t['lbl_tg_token'])}</label>
        <input type="password" name="TELEGRAM_BOT_TOKEN" value="" placeholder="{html.escape(secret_placeholder if runtime.telegram_bot_token else empty_placeholder)}" autocomplete="off" />
      </div>
      <div class="field">
        <label>{html.escape(t['lbl_tg_chat'])}</label>
        <input type="password" name="TELEGRAM_CHAT_ID" value="" placeholder="{html.escape(secret_placeholder if runtime.telegram_chat_id else empty_placeholder)}" autocomplete="off" />
      </div>
    </div>
    <div class="dlg-actions">
      <button type="button" class="btn ghost" onclick="document.getElementById('settingsModal').close()">{html.escape(t['btn_cancel'])}</button>
      {_lg_blue_btn(html.escape(t['btn_save']), sm=True)}
    </div>
  </form>
</dialog>

<div id="ptTooltip" class="pt-tooltip num" role="tooltip" hidden></div>
<script id="ptData" type="application/json">{json.dumps({
    "requests": list((powertools or {}).get("requests") or []),
    "resets": pt_resets,
    "planCost": plan_cost,
    "privacy": bool(privacy),
    "lang": use_lang,
    "fallback": {
        "all_tokens": int((lens or {}).get("all_tokens") or 0),
        "input_tokens": int((lens or {}).get("input_tokens") or 0),
        "output_tokens": int((lens or {}).get("output_tokens") or 0),
        "cache_read_tokens": int((lens or {}).get("cache_read_tokens") or 0),
        "cache_hit_pct": float((lens or {}).get("cache_hit_pct") or 0.0),
        "all_calls": int((lens or {}).get("all_calls") or (lens or {}).get("d7_calls") or 0),
        "d30_usd": float((lens or {}).get("d30_usd") or d7_usd or 0.0),
        "by_model": list((lens or {}).get("by_model") or []),
    },
}, ensure_ascii=False).replace("</", "<\\/")}</script>
<script>
{js_block}
</script>
<script type="module">
import {{ mountGlass }} from '/assets/lg/liquid-glass.js';
import {{ mountSegmented }} from '/assets/lg/segmented.js';
import {{ mountPressMotion }} from '/assets/lg/press-motion.js';

function resolveTheme() {{
  const attr = document.documentElement.getAttribute('data-theme');
  if (attr === 'dark' || attr === 'light') return attr;
  return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}}

const initTheme = resolveTheme();
const topbarEl = document.getElementById('lgTopbar');
const navEl = document.getElementById('navSeg');
const langEl = document.getElementById('lgLangSeg');
const dockEl = document.getElementById('statusDock');
const wakeEl = document.getElementById('wakeGlass');

const topbarGlass = topbarEl ? mountGlass(topbarEl, {{
  preset: 'toolbar',
  theme: initTheme,
  lightAngle: 225,
  reflection: 0.8,
  radius: 30,
  edgeWidth: 12,
  displacement: 7,
  blur: 1.5,
}}) : null;

const initView = ['overview', 'roi', 'approval', 'system'].includes(window.location.hash.replace('#', ''))
  ? window.location.hash.replace('#', '')
  : 'overview';

const navSeg = navEl ? mountSegmented(navEl, {{
  value: initView,
  trackRim: true,
  liftPx: 2,
  glass: {{ theme: initTheme, lightAngle: 225, reflection: 0.8, dispersion: 1.35 }},
  onChange(val) {{
    window.switchView(val);
  }},
}}) : null;

const langSeg = langEl ? mountSegmented(langEl, {{
  value: langEl.dataset.current || 'zh',
  trackRim: true,
  stretch: 0.098,
  bulge: 0.238,
  liftPx: 1.4,
  glass: {{ theme: initTheme, lightAngle: 225, reflection: 0.8, dispersion: 1.35 }},
  onChange(val) {{
    const priv = langEl.dataset.privacy || '0';
    setTimeout(() => {{
      window.location.href = `/?privacy=${{encodeURIComponent(priv)}}&lang=${{encodeURIComponent(val)}}${{window.location.hash}}`;
    }}, 170);
  }},
}}) : null;

const dockGlass = dockEl ? mountGlass(dockEl, {{
  preset: 'toolbar',
  theme: initTheme,
  lightAngle: 225,
  reflection: 0.8,
  radius: 26,
  edgeWidth: 11,
  displacement: 6,
  blur: 1.25,
}}) : null;

const blueGlassHandles = new Map();
function mountVisibleBlueGlass(themeOverride) {{
  const theme = themeOverride === 'dark' || themeOverride === 'light' ? themeOverride : resolveTheme();
  document.querySelectorAll('.lg-blue-glass').forEach((el) => {{
    if (el.offsetWidth <= 0 || el.offsetHeight <= 0) return;
    if (blueGlassHandles.has(el)) {{
      blueGlassHandles.get(el).update({{ theme }});
      return;
    }}
    const isSm = el.classList.contains('sm');
    blueGlassHandles.set(el, mountGlass(el, {{
      preset: 'button',
      theme,
      lightAngle: 225,
      reflection: 0.8,
      radius: isSm ? 16 : 20,
      edgeWidth: isSm ? 7 : 9,
      displacement: isSm ? 4 : 5,
      blur: 1.25,
    }}));
  }});
}}
mountVisibleBlueGlass(initTheme);

const pressHandles = Array.from(document.querySelectorAll('.lg-press-wrap')).map((el) =>
  mountPressMotion(el, {{ travelPx: 2.5 }})
);

window.__lgOn = true;
document.documentElement.classList.add('lg-on');

function syncGlassTheme(nextTheme) {{
  const theme = nextTheme === 'dark' || nextTheme === 'light' ? nextTheme : resolveTheme();
  if (topbarGlass) topbarGlass.update({{ theme }});
  if (dockGlass) dockGlass.update({{ theme }});
  if (navSeg) navSeg.updateGlass({{ theme }});
  if (langSeg) langSeg.updateGlass({{ theme }});
  blueGlassHandles.forEach((h) => h.update({{ theme }}));
  mountVisibleBlueGlass(theme);
}}

window.addEventListener('fleet-theme-change', (ev) => syncGlassTheme(ev.detail && ev.detail.theme));
window.addEventListener('fleet-view-change', () => requestAnimationFrame(() => mountVisibleBlueGlass()));
if (window.matchMedia) {{
  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => syncGlassTheme());
}}
window.addEventListener('hashchange', () => {{
  const h = window.location.hash.replace('#', '');
  if (navSeg && ['overview', 'roi', 'approval', 'system'].includes(h)) {{
    navSeg.select(h, {{ notify: false }});
  }}
  requestAnimationFrame(() => mountVisibleBlueGlass());
}});
window.addEventListener('beforeunload', () => {{
  if (topbarGlass) topbarGlass.destroy();
  if (dockGlass) dockGlass.destroy();
  if (navSeg) navSeg.destroy();
  if (langSeg) langSeg.destroy();
  blueGlassHandles.forEach((h) => h.destroy());
  pressHandles.forEach((p) => p.destroy());
}});
</script>
</body>
</html>"""
