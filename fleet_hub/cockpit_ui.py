"""macOS System Monitor x iOS 27 Liquid Glass Cockpit UI (zero external deps, dual-theme, bilingual ZH/EN)."""

from __future__ import annotations

import html
import json
import re
from typing import Any

from . import __version__
from .config import RuntimeSecrets, redact_path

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
        "nav_approval": "任务审批",
        "nav_system": "系统与项目",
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
        "nav_approval": "Approvals",
        "nav_system": "System & Projects",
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


_CSS_BLOCK = """
:root {
  --ink: #1d1d1f;
  --muted: #6e6e73;
  --card: rgba(255, 255, 255, .55);
  --card-hover: rgba(255, 255, 255, .68);
  --hi: rgba(255, 255, 255, .95);
  --hi-weak: rgba(255, 255, 255, .35);
  --track: rgba(60, 60, 67, .12);
  --hairline: rgba(60, 60, 67, .11);
  --pill-bg: rgba(120, 120, 128, .12);
  --pill-bg-hover: rgba(120, 120, 128, .20);
  --code-bg: rgba(120, 120, 128, .10);
  --shadow-card: 0 20px 40px -24px rgba(16, 30, 60, .28), 0 2px 6px -2px rgba(16, 30, 60, .12);
  --shadow-card-hover: 0 24px 46px -22px rgba(16, 30, 60, .34), 0 4px 10px -2px rgba(16, 30, 60, .14);
  --shadow-float: 0 18px 36px -14px rgba(16, 30, 60, .30);
  --ok: #34C759;
  --warn: #FF9F0A;
  --danger: #FF3B30;
  --info: #0A84FF;
  --accent: #0A84FF;
  --purple: #AF52DE;
  --lg-fg: var(--ink);
  --lg-selection-tint: rgba(255, 255, 255, .64);
  --dialog-bg: rgba(248, 250, 255, .88);
  --input-bg: rgba(255, 255, 255, .68);
  --wallpaper-base: #eef4fa;
  --wallpaper-grad:
    radial-gradient(62% 58% at 14% 12%, #dceaf7 0%, transparent 70%),
    radial-gradient(56% 52% at 86% 14%, #f7f5f1 0%, transparent 68%),
    radial-gradient(58% 60% at 78% 84%, #e5def7 0%, transparent 70%),
    radial-gradient(54% 56% at 18% 82%, #d8f1ea 0%, transparent 68%),
    linear-gradient(155deg, #eef4fa 0%, #f6f4f0 48%, #e8eff8 100%);
}

[data-theme="dark"] {
  --ink: #f5f5f7;
  --muted: #98989d;
  --card: rgba(28, 32, 46, .46);
  --card-hover: rgba(36, 41, 58, .58);
  --hi: rgba(255, 255, 255, .28);
  --hi-weak: rgba(255, 255, 255, .08);
  --track: rgba(235, 235, 245, .12);
  --hairline: rgba(235, 235, 245, .10);
  --pill-bg: rgba(255, 255, 255, .09);
  --pill-bg-hover: rgba(255, 255, 255, .16);
  --code-bg: rgba(255, 255, 255, .08);
  --shadow-card: 0 22px 46px -22px rgba(0, 0, 0, .68), 0 2px 8px -2px rgba(0, 0, 0, .42);
  --shadow-card-hover: 0 28px 54px -20px rgba(0, 0, 0, .78), 0 6px 14px -2px rgba(0, 0, 0, .50);
  --shadow-float: 0 20px 44px -12px rgba(0, 0, 0, .72);
  --ok: #30D158;
  --warn: #FF9F0A;
  --danger: #FF453A;
  --info: #409CFF;
  --accent: #409CFF;
  --purple: #BF5AF2;
  --lg-fg: var(--ink);
  --lg-selection-tint: rgba(255, 255, 255, .16);
  --dialog-bg: rgba(26, 30, 44, .86);
  --input-bg: rgba(255, 255, 255, .07);
  --wallpaper-base: #0a1020;
  --wallpaper-grad:
    radial-gradient(58% 54% at 15% 15%, #0f3a46 0%, transparent 70%),
    radial-gradient(60% 56% at 84% 18%, #1b1f4a 0%, transparent 70%),
    radial-gradient(52% 52% at 72% 82%, rgba(120, 32, 92, .34) 0%, transparent 68%),
    radial-gradient(54% 58% at 22% 84%, #0d2b3e 0%, transparent 70%),
    linear-gradient(155deg, #0a1020 0%, #0c1428 52%, #111834 100%);
}

@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --ink: #f5f5f7;
    --muted: #98989d;
    --card: rgba(28, 32, 46, .46);
    --card-hover: rgba(36, 41, 58, .58);
    --hi: rgba(255, 255, 255, .28);
    --hi-weak: rgba(255, 255, 255, .08);
    --track: rgba(235, 235, 245, .12);
    --hairline: rgba(235, 235, 245, .10);
    --pill-bg: rgba(255, 255, 255, .09);
    --pill-bg-hover: rgba(255, 255, 255, .16);
    --code-bg: rgba(255, 255, 255, .08);
    --shadow-card: 0 22px 46px -22px rgba(0, 0, 0, .68), 0 2px 8px -2px rgba(0, 0, 0, .42);
    --shadow-card-hover: 0 28px 54px -20px rgba(0, 0, 0, .78), 0 6px 14px -2px rgba(0, 0, 0, .50);
    --shadow-float: 0 20px 44px -12px rgba(0, 0, 0, .72);
    --ok: #30D158;
    --warn: #FF9F0A;
    --danger: #FF453A;
    --info: #409CFF;
    --accent: #409CFF;
    --purple: #BF5AF2;
    --lg-fg: var(--ink);
    --lg-selection-tint: rgba(255, 255, 255, .16);
    --dialog-bg: rgba(26, 30, 44, .86);
    --input-bg: rgba(255, 255, 255, .07);
    --wallpaper-base: #0a1020;
    --wallpaper-grad:
      radial-gradient(58% 54% at 15% 15%, #0f3a46 0%, transparent 70%),
      radial-gradient(60% 56% at 84% 18%, #1b1f4a 0%, transparent 70%),
      radial-gradient(52% 52% at 72% 82%, rgba(120, 32, 92, .34) 0%, transparent 68%),
      radial-gradient(54% 58% at 22% 84%, #0d2b3e 0%, transparent 70%),
      linear-gradient(155deg, #0a1020 0%, #0c1428 52%, #111834 100%);
  }
}

*, *::before, *::after { box-sizing: border-box; }

html {
  margin: 0;
  padding: 0;
  min-height: 100%;
  background: var(--wallpaper-base);
}

body {
  margin: 0;
  padding: 12px 0 0;
  min-height: 100vh;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "PingFang SC", "Helvetica Neue", system-ui, sans-serif;
  font-size: 13px;
  line-height: 1.45;
  color: var(--ink);
  background: transparent;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

body::before {
  content: "";
  position: fixed;
  inset: 0;
  z-index: -1;
  background: var(--wallpaper-grad);
  pointer-events: none;
}

.num { font-variant-numeric: tabular-nums; letter-spacing: -.01em; }
button, input, a { font: inherit; color: inherit; }
button { cursor: pointer; }
.ico { width: 18px; height: 18px; flex-shrink: 0; }

:focus-visible,
.lg-surface:focus-visible,
.lg-content button:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 3px;
}

.lg-surface,
.lg-surface[data-lg-theme="dark"] {
  --lg-fg: var(--ink);
  color: var(--ink);
}

#wakeGlass,
#wakeGlass[data-lg-profile],
#wakeGlass[data-lg-theme="dark"] {
  --lg-fg: #ffffff;
  --lg-tint: rgba(10, 132, 255, .64);
  color: #ffffff;
}

/* Topbar */
.topbar {
  position: sticky;
  top: 12px;
  z-index: 40;
  width: min(1240px, calc(100% - 32px));
  height: 60px;
  margin: 0 auto;
  padding: 8px;
  border-radius: 30px;
}

html:not(.lg-on) .topbar {
  background: var(--card);
  -webkit-backdrop-filter: blur(28px) saturate(190%);
  backdrop-filter: blur(28px) saturate(190%);
  box-shadow: var(--shadow-card);
  border: 1px solid var(--hi-weak);
}

.topbar-inner {
  height: 44px;
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  gap: 12px;
  padding: 0 6px;
}

.brand { display: flex; align-items: center; gap: 10px; min-width: 0; }
.brand-dot {
  width: 8px;
  height: 8px;
  border-radius: 999px;
  flex-shrink: 0;
  background: linear-gradient(135deg, #34C759 0%, #0A84FF 100%);
  box-shadow: 0 0 10px rgba(10, 132, 255, .45);
}
.brand-title { margin: 0; font-size: 15px; font-weight: 600; letter-spacing: -.015em; white-space: nowrap; }

.nav-seg { width: min(376px, 100%); height: 44px; justify-self: center; }
.nav-seg.lg-segmented [data-value] {
  min-height: 36px;
  padding: 0 14px;
  font-size: 13px;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  white-space: nowrap;
  border: 0;
  background: transparent;
  border-radius: 999px;
  color: var(--ink);
}

.nav-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: 999px;
  background: var(--accent);
  color: #ffffff;
  font-size: 12px;
  font-weight: 600;
  line-height: 1;
}

.toolbar { display: flex; align-items: center; justify-content: flex-end; gap: 6px; }
.lg-press-wrap { display: inline-flex; align-items: center; justify-content: center; }

.icon-btn {
  width: 36px;
  height: 36px;
  border-radius: 999px;
  border: 0;
  background: transparent;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  text-decoration: none;
  transition: background-color 160ms ease;
}
.icon-btn:hover { background: var(--pill-bg); }
.icon-btn[data-active="1"] { background: var(--pill-bg); color: var(--accent); }

@keyframes spinOnce {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
svg.spinning { animation: spinOnce 650ms cubic-bezier(.25, .8, .25, 1) infinite; }

.lang-seg { width: 86px; height: 40px; }
.lang-seg.lg-segmented [data-value] {
  min-height: 32px;
  padding: 0 8px;
  font-size: 12px;
  font-weight: 600;
  border: 0;
  background: transparent;
  border-radius: 999px;
  color: var(--ink);
}

html:not(.lg-on) .lg-segmented {
  display: flex;
  gap: 2px;
  padding: 4px;
  border-radius: 999px;
  background: var(--pill-bg);
  border: 1px solid var(--hi-weak);
}
html:not(.lg-on) .lg-segmented [data-value] { flex: 1; border: 0; background: transparent; border-radius: 999px; color: var(--ink); }
html:not(.lg-on) .lg-segmented [data-value][aria-pressed="true"] { background: var(--lg-selection-tint); font-weight: 600; }

.ico-sun { display: none; }
.ico-moon { display: block; }
[data-theme="dark"] .ico-sun { display: block; }
[data-theme="dark"] .ico-moon { display: none; }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) .ico-sun { display: block; }
  :root:not([data-theme="light"]) .ico-moon { display: none; }
}

/* Main & Views */
.wrap { width: min(1240px, calc(100% - 32px)); margin: 16px auto 18px; }
.banner {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  margin-bottom: 14px;
  border-radius: 16px;
  background: var(--card);
  -webkit-backdrop-filter: blur(24px) saturate(180%);
  backdrop-filter: blur(24px) saturate(180%);
  box-shadow: var(--shadow-card);
  font-size: 13px;
}
.banner.ok { color: var(--ok); }
.banner.err { color: var(--danger); }

.view { display: none; }
.view.is-active { display: block; animation: viewEnter 220ms cubic-bezier(.2, .8, .2, 1); }
@keyframes viewEnter {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

/* Cards */
.card {
  position: relative;
  border-radius: 26px;
  padding: 20px;
  background: var(--card);
  -webkit-backdrop-filter: blur(32px) saturate(200%);
  backdrop-filter: blur(32px) saturate(200%);
  box-shadow: var(--shadow-card);
  transition: transform 200ms cubic-bezier(.2, .8, .2, 1), box-shadow 200ms ease, background-color 200ms ease;
}
.card::before {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
  padding: 1px;
  background: linear-gradient(135deg, var(--hi) 0%, transparent 40%, transparent 65%, var(--hi-weak) 100%);
  -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  -webkit-mask-composite: xor;
  mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  mask-composite: exclude;
  pointer-events: none;
}
.card.widget:hover, .card.ticket:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-card-hover);
  background: var(--card-hover);
}

.card-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 12px; }
.card-kicker { font-size: 12px; font-weight: 600; letter-spacing: .04em; text-transform: uppercase; color: var(--muted); }
.card-title { margin: 0; font-size: 15px; font-weight: 600; }

.status-pill, .source-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 24px;
  padding: 0 10px;
  border-radius: 999px;
  background: var(--pill-bg);
  font-size: 12px;
  font-weight: 500;
  color: var(--ink);
  white-space: nowrap;
}
.source-badge.live { color: var(--ok); }
.source-badge.warn, .source-badge.stale { color: var(--warn); background: color-mix(in srgb, var(--warn) 14%, transparent); }
.source-badge.danger { color: var(--danger); background: color-mix(in srgb, var(--danger) 14%, transparent); }
.source-badge.muted, .source-badge.local { color: var(--muted); }

.dot { width: 7px; height: 7px; border-radius: 999px; flex-shrink: 0; }
.dot.ok { background: var(--ok); box-shadow: 0 0 8px color-mix(in srgb, var(--ok) 65%, transparent); }
.dot.info { background: var(--info); }
.dot.warn { background: var(--warn); }
.dot.danger { background: var(--danger); }
.dot.off { background: transparent; border: 1.5px solid var(--muted); }

/* Hero Bento */
.hero { display: grid; grid-template-columns: 2fr 1fr; gap: 16px; align-items: stretch; }
.gauges-card { display: flex; flex-direction: column; justify-content: space-between; }
.gauges-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; align-items: start; }
.gauge-unit { display: flex; flex-direction: column; align-items: center; gap: 8px; }
.gauge-svg { width: 140px; height: 140px; overflow: visible; }
.gauge-arc { stroke-dashoffset: var(--off); animation: arcReveal 900ms cubic-bezier(.2, .8, .2, 1) backwards; }
@keyframes arcReveal {
  from { stroke-dashoffset: var(--circ); }
  to { stroke-dashoffset: var(--off); }
}
[data-theme="dark"] .gauge-arc { filter: drop-shadow(0 0 8px var(--glow, rgba(10, 132, 255, .35))); }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) .gauge-arc { filter: drop-shadow(0 0 8px var(--glow, rgba(10, 132, 255, .35))); }
}

.gauge-meta { display: flex; flex-direction: column; align-items: center; gap: 6px; width: 100%; max-width: 220px; }
.gauge-model { font-size: 15px; font-weight: 600; letter-spacing: -.01em; text-align: center; }
.quota-windows { display: flex; flex-direction: column; gap: 4px; width: 100%; }
.quota-win {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  height: 24px;
  padding: 0 10px;
  border-radius: 999px;
  background: var(--pill-bg);
  font-size: 12px;
}
.quota-win-lbl { color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.quota-win-val { font-weight: 600; flex-shrink: 0; }

/* Verdict + ROI Card */
.verdict-card { display: flex; flex-direction: column; justify-content: space-between; gap: 12px; }
.verdict-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.verdict-headline { margin: 0; font-size: 22px; font-weight: 600; line-height: 1.24; letter-spacing: -.02em; }
.verdict-reason { margin: 0; font-size: 13px; color: var(--muted); }
.chip-row { display: flex; flex-wrap: wrap; gap: 8px; }
.model-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  padding: 0 10px;
  border: 0;
  border-radius: 14px;
  background: var(--pill-bg);
  font-size: 12px;
  transition: background-color 150ms ease;
}
.model-chip:hover { background: var(--pill-bg-hover); }
.model-chip .chip-lbl { color: var(--muted); }
.model-chip code { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 12px; font-weight: 500; }
.model-chip .ico { width: 14px; height: 14px; color: var(--muted); }

.roi-block { display: flex; flex-direction: column; gap: 8px; padding-bottom: 8px; }
.roi-numbers { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
.roi-main { font-size: 30px; font-weight: 600; line-height: 1.05; letter-spacing: -.025em; }
.roi-cost { font-size: 15px; color: var(--muted); margin-left: 4px; }
.roi-mult { font-size: 22px; font-weight: 600; color: var(--ok); }
.energy-track { position: relative; height: 10px; border-radius: 999px; background: var(--track); overflow: visible; }
.energy-fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #34C759 0%, #5CE6B0 100%); box-shadow: 0 0 10px rgba(52, 199, 89, .32); }
.energy-tick { position: absolute; left: 33.33%; top: -3px; bottom: -3px; width: 2px; border-radius: 2px; background: var(--ink); opacity: .35; }
.energy-tick-lbl { position: absolute; left: 33.33%; top: 13px; transform: translateX(-50%); font-size: 12px; color: var(--muted); line-height: 1; }

.verdict-actions { display: flex; justify-content: flex-end; }
.wake-glass { display: inline-flex; height: 40px; border-radius: 20px; }
html:not(.lg-on) .wake-glass {
  background: rgba(10, 132, 255, .86);
  -webkit-backdrop-filter: blur(18px) saturate(180%);
  backdrop-filter: blur(18px) saturate(180%);
}

.btn, .btn-ghost {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: 34px;
  padding: 0 12px;
  border: 0;
  border-radius: 14px;
  background: var(--pill-bg);
  font-size: 12px;
  font-weight: 500;
  color: var(--ink);
  text-decoration: none;
  transition: background-color 150ms ease;
  white-space: nowrap;
}
.btn:hover, .btn-ghost:hover { background: var(--pill-bg-hover); }
.btn.primary, .btn-primary.solid {
  background: var(--accent);
  color: #ffffff;
  font-weight: 600;
}
.btn.primary:hover, .btn-primary.solid:hover { filter: brightness(1.06); }
.btn-primary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: 40px;
  padding: 0 18px;
  border: 0;
  border-radius: 20px;
  background: transparent;
  color: #ffffff;
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
}

/* Widgets Strip */
.widgets {
  margin-top: 16px;
  display: grid;
  grid-template-columns: repeat(var(--n, 4), minmax(0, 1fr));
  gap: 16px;
}
.widget {
  padding: 18px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 12px;
  min-height: 154px;
}
.w-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.w-id { display: flex; align-items: center; gap: 10px; min-width: 0; }
.w-right { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
.w-icon {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.w-icon.colab { background: rgba(48, 209, 88, .16); color: var(--ok); }
.w-icon.gcp { background: rgba(10, 132, 255, .16); color: var(--info); }
.w-icon.drive { background: rgba(90, 200, 250, .18); color: #32ADE6; }
.w-icon.studio { background: rgba(191, 90, 242, .16); color: var(--purple); }
.w-icon.flow { background: rgba(255, 159, 10, .16); color: var(--warn); }

.w-name { font-size: 13px; font-weight: 500; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.sync-btn {
  width: 28px;
  height: 28px;
  border: 0;
  border-radius: 999px;
  background: var(--pill-bg);
  color: var(--ink);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: background-color 150ms ease;
}
.sync-btn:hover { background: var(--pill-bg-hover); }
.sync-btn .ico { width: 15px; height: 15px; }

.w-body { display: flex; flex-direction: column; gap: 4px; min-width: 0; margin-bottom: auto; }
.w-body-split { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: auto; }
.w-body-split .w-body { margin-bottom: 0; }
.w-val { font-size: clamp(20px, 2vw, 26px); font-weight: 600; line-height: 1.15; letter-spacing: -.02em; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.w-sub { font-size: 12px; color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.w-bar { height: 6px; border-radius: 999px; background: var(--track); overflow: hidden; margin-top: auto; }
.w-bar-fill { height: 100%; border-radius: 999px; }
.ring-svg { width: 44px; height: 44px; flex-shrink: 0; }

/* Status Dock */
.dock { margin-top: 16px; height: 52px; border-radius: 26px; padding: 0 16px; }
html:not(.lg-on) .dock {
  background: var(--card);
  -webkit-backdrop-filter: blur(24px) saturate(180%);
  backdrop-filter: blur(24px) saturate(180%);
  box-shadow: var(--shadow-card);
  border: 1px solid var(--hi-weak);
}
.dock-inner { height: 52px; display: flex; align-items: center; justify-content: space-between; gap: 14px; }
.dock-pills { display: flex; align-items: center; gap: 18px; overflow-x: auto; scrollbar-width: none; }
.dock-pills::-webkit-scrollbar { display: none; }
.dock-pill { display: inline-flex; align-items: center; gap: 7px; font-size: 12px; font-weight: 500; white-space: nowrap; }
.dock-ver { color: var(--muted); }
.dock-right { display: flex; align-items: center; gap: 12px; flex-shrink: 0; }
.app-ver { font-size: 12px; color: var(--muted); }
.inline-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--accent);
  text-decoration: none;
}
.inline-link .ico { width: 14px; height: 14px; }

/* View 2 & View 3 */
.stack { display: flex; flex-direction: column; gap: 16px; }
.tickets-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
.ticket { display: flex; flex-direction: column; gap: 12px; }
.ticket-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.ticket-id { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 12px; font-weight: 600; color: var(--muted); }
.ticket-title { margin: 0; font-size: 15px; font-weight: 600; }
.ticket-meta { margin: 0; font-size: 12px; color: var(--muted); display: flex; flex-wrap: wrap; gap: 8px; }
.ticket-meta code, .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 12px; }

details.diff-box { border-radius: 14px; background: var(--code-bg); padding: 10px 12px; }
details.diff-box summary { cursor: pointer; font-size: 12px; font-weight: 500; color: var(--muted); user-select: none; }
details.diff-box pre {
  margin: 10px 0 0;
  max-height: 220px;
  overflow: auto;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 12px;
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-word;
}
.ticket-actions { display: flex; flex-wrap: wrap; align-items: center; justify-content: flex-end; gap: 8px; margin-top: auto; }
.revise-form { display: inline-flex; align-items: center; gap: 6px; margin: 0; }
.revise-form input {
  height: 34px;
  padding: 0 10px;
  border-radius: 12px;
  border: 1px solid var(--hairline);
  background: var(--input-bg);
  font-size: 12px;
  width: 160px;
}

.empty-card { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px; padding: 44px 20px; text-align: center; }
.empty-icon { width: 48px; height: 48px; border-radius: 999px; background: rgba(52, 199, 89, .14); color: var(--ok); display: inline-flex; align-items: center; justify-content: center; }
.empty-icon .ico { width: 24px; height: 24px; }

.table-wrap { overflow-x: auto; max-height: 360px; }
table { width: 100%; border-collapse: collapse; font-size: 13px; text-align: left; }
thead th {
  position: sticky;
  top: 0;
  padding: 10px 12px;
  font-size: 12px;
  font-weight: 600;
  color: var(--muted);
  border-bottom: 1px solid var(--hairline);
  background: transparent;
  white-space: nowrap;
}
tbody th, tbody td { padding: 11px 12px; border-bottom: 1px solid var(--hairline); vertical-align: middle; font-weight: 400; }
tbody tr:last-child th, tbody tr:last-child td { border-bottom: 0; }
tbody code { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 12px; }

.sys-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; align-items: start; }
.sys-left { display: flex; flex-direction: column; gap: 16px; }
.pending-list, .advice-list { display: flex; flex-direction: column; gap: 10px; }
.pending-row, .advice-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 11px 14px;
  border-radius: 14px;
  background: var(--pill-bg);
  flex-wrap: wrap;
}
.pending-left, .advice-text { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; min-width: 0; flex: 1; }
.pending-left code, .adv-cmds code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 12px;
  padding: 3px 8px;
  border-radius: 8px;
  background: var(--code-bg);
}
.adv-cmds { display: inline-flex; align-items: center; gap: 6px; flex-wrap: wrap; }

/* Settings Dialog */
dialog#settingsModal {
  border: 0;
  padding: 22px;
  width: min(600px, calc(100% - 32px));
  max-height: calc(100vh - 48px);
  overflow-y: auto;
  border-radius: 26px;
  background: var(--dialog-bg);
  -webkit-backdrop-filter: blur(36px) saturate(200%);
  backdrop-filter: blur(36px) saturate(200%);
  color: var(--ink);
  box-shadow: var(--shadow-float);
}
dialog#settingsModal::backdrop { background: rgba(8, 12, 24, .42); -webkit-backdrop-filter: blur(6px); backdrop-filter: blur(6px); }
.dlg-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
.dlg-desc { font-size: 12px; color: var(--muted); margin-bottom: 12px; }
.presets { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; font-size: 12px; color: var(--muted); }
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.field { display: flex; flex-direction: column; gap: 5px; }
.field.full { grid-column: 1 / -1; }
.field label { font-size: 12px; color: var(--muted); font-weight: 500; }
.field input { height: 36px; padding: 0 11px; border-radius: 12px; border: 1px solid var(--hairline); background: var(--input-bg); font-size: 13px; }
.notify-row { display: flex; align-items: center; gap: 8px; }
.dlg-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; }

/* Floating Star & Update Prompts + Toast */
.star-prompt, .update-prompt {
  position: fixed;
  top:62px;
  right: 20px;
  z-index: 70;
  width: min(360px, calc(100vw - 32px));
  padding: 16px 18px;
  border-radius: 22px;
  background: var(--dialog-bg);
  -webkit-backdrop-filter: blur(32px) saturate(200%);
  backdrop-filter: blur(32px) saturate(200%);
  box-shadow: var(--shadow-float);
  border: 1px solid var(--hi-weak);
  opacity: 0;
  transform: translateY(-8px) scale(.98);
  pointer-events: none;
  transition: opacity 200ms ease, transform 200ms ease;
}
.star-prompt.show, .update-prompt.show { opacity: 1; transform: translateY(0) scale(1); pointer-events: auto; }
.star-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 6px; }
.star-title-wrap { display: flex; align-items: center; gap: 8px; font-size: 13px; }
.star-badge-icon, .update-badge-icon { color: var(--warn); display: inline-flex; }
.update-badge-icon { color: var(--accent); }
.update-ver-pill { font-size: 12px; padding: 2px 8px; border-radius: 999px; background: var(--pill-bg); color: var(--muted); }
.star-close { border: 0; background: transparent; padding: 4px; border-radius: 999px; color: var(--muted); display: inline-flex; }
.star-desc { font-size: 12px; color: var(--muted); margin-bottom: 12px; line-height: 1.45; }
.star-actions { display: flex; align-items: center; justify-content: flex-end; gap: 8px; }
.star-cta, .update-cta { background: var(--accent); color: #ffffff; font-weight: 600; }

.toast {
  position: fixed;
  left: 50%;
  bottom: 24px;
  transform: translate(-50%, 16px);
  opacity: 0;
  pointer-events: none;
  z-index: 80;
  padding: 10px 18px;
  border-radius: 999px;
  background: var(--dialog-bg);
  -webkit-backdrop-filter: blur(24px) saturate(180%);
  backdrop-filter: blur(24px) saturate(180%);
  box-shadow: var(--shadow-float);
  border: 1px solid var(--hi-weak);
  font-size: 13px;
  font-weight: 500;
  transition: opacity 180ms ease, transform 180ms ease;
}
.toast.show { opacity: 1; transform: translate(-50%, 0); }
.toast.err { color: var(--danger); }

@media (max-width: 1100px) {
  .hero { grid-template-columns: 1fr; }
  .widgets { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .tickets-grid { grid-template-columns: 1fr; }
  .sys-grid { grid-template-columns: 1fr; }
}
@media (max-width: 680px) {
  .topbar { height: auto; border-radius: 24px; }
  .topbar-inner { height: auto; grid-template-columns: auto 1fr; gap: 8px; padding: 4px; }
  .brand-title { display: none; }
  .nav-seg { grid-column: 1 / -1; grid-row: 2; width: 100%; }
  .toolbar { grid-column: 2; grid-row: 1; }
  .widgets, .gauges-grid, .form-grid { grid-template-columns: 1fr; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: .001ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: .001ms !important;
  }
}
"""

_JS_TEMPLATE = """
const LOCAL_PAID_USD = __LOCAL_PAID_USD__;
const COPIED_LABEL = __COPIED_LABEL__;
const COPY_LABEL = __COPY_LABEL__;
const COPY_ERR_LABEL = __COPY_ERR_LABEL__;
const CSRF_TOKEN = __CSRF_TOKEN__;
const GITHUB_REPO_URL = __GITHUB_REPO_URL__;
const APP_VERSION = __APP_VERSION__;
const STAR_I18N = __STAR_I18N__;
const UPDATE_I18N = __UPDATE_I18N__;
const PAGE_LANG = __PAGE_LANG__;

const VALID_VIEWS = ['overview', 'approval', 'system'];
function getActiveViewFromHash() {
  const h = (window.location.hash || '').replace('#', '');
  return VALID_VIEWS.includes(h) ? h : 'overview';
}
window.switchView = function (view) {
  const target = VALID_VIEWS.includes(view) ? view : 'overview';
  VALID_VIEWS.forEach((v) => {
    const panel = document.getElementById('view-' + v);
    const tab = document.getElementById('tab-' + v);
    const active = v === target;
    if (panel) panel.classList.toggle('is-active', active);
    if (tab) {
      tab.setAttribute('aria-selected', String(active));
      tab.setAttribute('aria-pressed', String(active));
    }
  });
  const targetHash = '#' + target;
  if (window.location.hash !== targetHash) {
    history.replaceState(null, '', window.location.pathname + window.location.search + targetHash);
  }
};
window.switchView(getActiveViewFromHash());
window.addEventListener('hashchange', () => window.switchView(getActiveViewFromHash()));

document.getElementById('navSeg')?.addEventListener('click', (ev) => {
  if (window.__lgOn) return;
  const btn = ev.target.closest('[data-value]');
  if (btn) window.switchView(btn.dataset.value);
});
document.getElementById('lgLangSeg')?.addEventListener('click', (ev) => {
  if (window.__lgOn) return;
  const btn = ev.target.closest('[data-value]');
  const root = document.getElementById('lgLangSeg');
  if (btn && root) {
    const priv = root.dataset.privacy || '0';
    window.location.href = '/?privacy=' + encodeURIComponent(priv) + '&lang=' + encodeURIComponent(btn.dataset.value) + window.location.hash;
  }
});

function _sysScheme() {
  return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}
function _applyScheme(override) {
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (override === 'light' || override === 'dark') {
    if (meta) meta.content = override;
    document.documentElement.setAttribute('data-theme', override);
  } else {
    if (meta) meta.content = 'light dark';
    document.documentElement.removeAttribute('data-theme');
  }
}
function toggleTheme() {
  let stored = null;
  try { stored = localStorage.getItem('color-scheme') || localStorage.getItem('fleet_theme'); } catch (e) {}
  const current = (stored === 'light' || stored === 'dark') ? stored : _sysScheme();
  const target = current === 'dark' ? 'light' : 'dark';
  try {
    localStorage.setItem('color-scheme', target);
    localStorage.removeItem('fleet_theme');
  } catch (e) {}
  _applyScheme(target);
  window.dispatchEvent(new CustomEvent('fleet-theme-change', { detail: { theme: target } }));
}
window.addEventListener('storage', (ev) => {
  if (ev.key === 'color-scheme') _applyScheme(ev.newValue);
});

function openSettingsModal() {
  const d = document.getElementById('settingsModal');
  if (d && !d.open && typeof d.showModal === 'function') d.showModal();
}
(function wireDialogLightDismiss() {
  const dlg = document.getElementById('settingsModal');
  if (!dlg) return;
  if (!('closedBy' in HTMLDialogElement.prototype)) {
    dlg.addEventListener('click', (event) => {
      if (event.target !== dlg) return;
      const rect = dlg.getBoundingClientRect();
      const inside = (
        rect.top <= event.clientY &&
        event.clientY <= rect.top + rect.height &&
        rect.left <= event.clientX &&
        event.clientX <= rect.left + rect.width
      );
      if (!inside) dlg.close();
    });
  }
})();

function setBudgetPreset(val) {
  document.getElementById('inp_budget').value = String(val);
  syncExternalFromRemaining();
}
function syncExternalFromRemaining() {
  const b = parseFloat(document.getElementById('inp_budget').value || '0');
  const remRaw = document.getElementById('inp_rem_quick').value;
  if (remRaw === '' || isNaN(b) || b <= 0) return;
  const rem = parseFloat(remRaw);
  if (isNaN(rem)) return;
  const ext = Math.max(0, b - rem - LOCAL_PAID_USD);
  document.getElementById('inp_ext').value = ext.toFixed(2);
}

let _toastTimer = null;
function showToast(text, ok) {
  const el = document.getElementById('toast');
  if (!el) return;
  el.textContent = text;
  el.className = 'toast show ' + (ok ? 'ok' : 'err');
  if (_toastTimer) clearTimeout(_toastTimer);
  _toastTimer = setTimeout(() => { el.classList.remove('show'); }, 4500);
}
(function restoreFlashToast() {
  try {
    const raw = sessionStorage.getItem('fleet_flash');
    if (raw) {
      sessionStorage.removeItem('fleet_flash');
      const f = JSON.parse(raw);
      if (f && f.text) showToast(f.text, !!f.ok);
    }
  } catch (e) {}
})();

function _writeClipboard(text, onOk) {
  const onFallback = () => {
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      const ok = document.execCommand('copy');
      document.body.removeChild(ta);
      if (ok) onOk(); else showToast(COPY_ERR_LABEL, false);
    } catch (e) {
      showToast(COPY_ERR_LABEL, false);
    }
  };
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(onOk).catch(onFallback);
  } else {
    onFallback();
  }
}
function copyText(btn, text) {
  recordStarEngagement();
  _writeClipboard(text, () => {
    const orig = btn.innerHTML;
    btn.textContent = COPIED_LABEL;
    setTimeout(() => { btn.innerHTML = orig; }, 1500);
  });
}
function copyModelId(text) {
  if (!text) return;
  recordStarEngagement();
  _writeClipboard(text, () => showToast(COPIED_LABEL + ': ' + text, true));
}

async function sendTestAlert(btn, endpoint) {
  recordStarEngagement();
  const orig = btn.innerHTML;
  btn.disabled = true;
  try {
    const resp = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ csrf: CSRF_TOKEN }),
    });
    const data = await resp.json().catch(() => ({ ok: resp.ok, message: resp.statusText }));
    showToast(data.message || (data.ok ? 'OK' : 'Error'), !!data.ok);
  } catch (err) {
    showToast(String(err), false);
  } finally {
    btn.disabled = false;
    btn.innerHTML = orig;
  }
}

document.querySelectorAll('form[data-async="1"]').forEach((form) => {
  form.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    recordStarEngagement();
    const btn = form.querySelector('button[type="submit"]');
    const origHtml = btn ? btn.innerHTML : '';
    if (btn) {
      btn.disabled = true;
      const ico = btn.querySelector('svg');
      if (ico) ico.classList.add('spinning');
    }
    try {
      const payload = {};
      new FormData(form).forEach((v, k) => { payload[k] = v; });
      const resp = await fetch(form.action, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await resp.json().catch(() => ({ ok: resp.ok, message: resp.statusText }));
      const msgText = data.message || (data.ok ? 'Done' : 'Error');
      showToast(msgText, !!data.ok);
      if (data.ok) {
        try { sessionStorage.setItem('fleet_flash', JSON.stringify({ text: msgText, ok: true })); } catch (e) {}
        setTimeout(() => { window.location.reload(); }, 350);
      } else if (btn) {
        btn.disabled = false;
        btn.innerHTML = origHtml;
      }
    } catch (err) {
      showToast(String(err), false);
      if (btn) { btn.disabled = false; btn.innerHTML = origHtml; }
    }
  });
});

document.addEventListener('keydown', (ev) => {
  if (ev.metaKey || ev.ctrlKey || ev.altKey) return;
  const tgt = ev.target;
  if (tgt && (['INPUT', 'TEXTAREA', 'SELECT'].includes(tgt.tagName) || tgt.isContentEditable)) return;
  const dlg = document.getElementById('settingsModal');
  if (dlg && dlg.open) return;
  if (ev.key === 'r' || ev.key === 'R') {
    const btn = document.getElementById('btnRefresh');
    if (btn) btn.click();
  } else if (ev.key === 's' || ev.key === 'S') {
    openSettingsModal();
  }
});

const STAR_DISMISSED_KEY = 'pro:star-v2:dismissed';
const STAR_DONE_KEY = 'pro:star-v2:starred';
const STAR_ACTIONS_KEY = 'pro:star-v2:actions';
const STAR_SESSIONS_KEY = 'pro:star-v2:sessions';
const STAR_LAST_SESSION_KEY = 'pro:star-v2:last_session_ts';
let _starAutoHideTimer = null;
let _confettiState = null;

function _starStorageGet(key) {
  try { return localStorage.getItem(key) === '1'; } catch (e) { return false; }
}
function _starStorageSet(key, val) {
  try {
    if (val) localStorage.setItem(key, '1');
    else localStorage.removeItem(key);
    return true;
  } catch (e) {
    return false;
  }
}
function _starGetInt(key) {
  try {
    const n = parseInt(localStorage.getItem(key) || '0', 10);
    return Number.isFinite(n) ? n : 0;
  } catch (e) {
    return 0;
  }
}
function _starSetInt(key, val) {
  try { localStorage.setItem(key, String(val)); return true; } catch (e) { return false; }
}
function recordStarEngagement() {
  _starSetInt(STAR_ACTIONS_KEY, _starGetInt(STAR_ACTIONS_KEY) + 1);
}
function _canPersistStar() {
  try {
    const probe = '__pro_star_probe__';
    localStorage.setItem(probe, '1');
    localStorage.removeItem(probe);
    return true;
  } catch (e) {
    return false;
  }
}
const _settingsForm = document.querySelector('#settingsModal form');
if (_settingsForm) {
  _settingsForm.addEventListener('submit', () => recordStarEngagement());
}

function _ensureConfettiCanvas() {
  const w = window.innerWidth || 1280;
  const h = window.innerHeight || 720;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  if (_confettiState && document.body.contains(_confettiState.canvas)) {
    return _confettiState;
  }
  const canvas = document.createElement('canvas');
  canvas.setAttribute('aria-hidden', 'true');
  canvas.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none;z-index:9999;';
  canvas.width = Math.floor(w * dpr);
  canvas.height = Math.floor(h * dpr);
  document.body.appendChild(canvas);
  const ctx = canvas.getContext('2d');
  if (!ctx) { canvas.remove(); return null; }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  const state = { canvas, ctx, w, h, particles: [], rafId: 0, lastTs: 0, onResize: null };
  state.onResize = () => {
    const nw = window.innerWidth || 1280;
    const nh = window.innerHeight || 720;
    const ndpr = Math.min(window.devicePixelRatio || 1, 2);
    state.w = nw;
    state.h = nh;
    canvas.width = Math.floor(nw * ndpr);
    canvas.height = Math.floor(nh * ndpr);
    ctx.setTransform(ndpr, 0, 0, ndpr, 0, 0);
  };
  window.addEventListener('resize', state.onResize, { passive: true });
  _confettiState = state;
  return state;
}

function _spawnConfettiBurst(opts) {
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const state = _ensureConfettiCanvas();
  if (!state) return;

  const count = opts.particleCount || 80;
  const angleDeg = opts.angle !== undefined ? opts.angle : 90;
  const spreadDeg = opts.spread !== undefined ? opts.spread : 360;
  const startVel = opts.startVelocity || 45;
  const decay = opts.decay || 0.91;
  const gravity = (opts.gravity !== undefined ? opts.gravity : 1.0) * 3.0;
  const drift = opts.drift || 0;
  const ticks = opts.ticks || 200;
  const baseScalar = opts.scalar || 1.15;
  const shapes = opts.shapes || ['square', 'circle', 'star', 'streamer'];
  const palette = opts.colors || ['#f59e0b', '#fbbf24', '#10b981', '#34d399', '#3b82f6', '#60a5fa', '#ec4899', '#a855f7', '#f97316', '#ffffff'];

  const ox = opts.ox !== undefined ? opts.ox : state.w * (opts.x !== undefined ? opts.x : 0.5);
  const oy = opts.oy !== undefined ? opts.oy : state.h * (opts.y !== undefined ? opts.y : 0.5);
  const radAngle = angleDeg * (Math.PI / 180);
  const radSpread = spreadDeg * (Math.PI / 180);

  for (let i = 0; i < count; i++) {
    const scalar = baseScalar * (0.85 + Math.random() * 0.65);
    state.particles.push({
      x: ox,
      y: oy,
      wobble: Math.random() * 10,
      wobbleSpeed: Math.min(0.12, Math.random() * 0.1 + 0.05),
      velocity: startVel * 0.5 + Math.random() * startVel,
      angle2D: -radAngle + (0.5 * radSpread - Math.random() * radSpread),
      tiltAngle: (Math.random() * 0.5 + 0.25) * Math.PI,
      tiltSpeed: 0.08 + Math.random() * 0.06,
      color: palette[i % palette.length],
      shape: shapes[Math.floor(Math.random() * shapes.length)],
      tick: 0,
      totalTicks: ticks,
      decay,
      drift,
      gravity,
      scalar,
      ovalScalar: 0.65,
      random: Math.random() + 2,
      tiltSin: 0,
      tiltCos: 0,
      wobbleX: ox,
      wobbleY: oy,
    });
  }

  if (state.rafId) return;
  state.lastTs = performance.now();

  const drawStar = (c, rInner, rOuter) => {
    c.beginPath();
    let rot = (Math.PI / 2) * 3;
    const step = Math.PI / 5;
    for (let i = 0; i < 5; i++) {
      c.lineTo(Math.cos(rot) * rOuter, Math.sin(rot) * rOuter);
      rot += step;
      c.lineTo(Math.cos(rot) * rInner, Math.sin(rot) * rInner);
      rot += step;
    }
    c.closePath();
    c.fill();
  };

  const stepFrame = (now) => {
    const dt = Math.min(2.2, Math.max(0.25, (now - state.lastTs) / 16.6667));
    state.lastTs = now;
    const ctx = state.ctx;
    ctx.clearRect(0, 0, state.w, state.h);

    const alive = [];
    for (const p of state.particles) {
      p.tick += dt;
      if (p.tick >= p.totalTicks) continue;

      p.x += (Math.cos(p.angle2D) * p.velocity + p.drift) * dt;
      p.y += (Math.sin(p.angle2D) * p.velocity + p.gravity) * dt;
      p.velocity *= Math.pow(p.decay, dt);
      p.wobble += p.wobbleSpeed * dt;
      p.wobbleX = p.x + 11 * p.scalar * Math.cos(p.wobble);
      p.wobbleY = p.y + 11 * p.scalar * Math.sin(p.wobble);
      p.tiltAngle += p.tiltSpeed * dt;
      p.tiltSin = Math.sin(p.tiltAngle);
      p.tiltCos = Math.cos(p.tiltAngle);
      p.random = Math.random() + 2;

      const progress = p.tick / p.totalTicks;
      const alpha = progress > 0.58 ? Math.max(0, 1 - Math.pow((progress - 0.58) / 0.42, 1.4)) : 1;

      const x1 = p.x + p.random * p.tiltCos;
      const y1 = p.y + p.random * p.tiltSin;
      const x2 = p.wobbleX + p.random * p.tiltCos;
      const y2 = p.wobbleY + p.random * p.tiltSin;

      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.fillStyle = p.color;
      ctx.strokeStyle = p.color;

      if (p.shape === 'circle') {
        ctx.beginPath();
        const rx = Math.max(1.5, Math.abs(x2 - x1) * p.ovalScalar);
        const ry = Math.max(1.5, Math.abs(y2 - y1) * p.ovalScalar);
        ctx.ellipse(p.x, p.y, rx, ry, (Math.PI / 10) * p.wobble, 0, Math.PI * 2);
        ctx.fill();
      } else if (p.shape === 'star') {
        ctx.translate(p.x, p.y);
        ctx.rotate(p.tiltAngle);
        ctx.scale(1, Math.max(0.35, Math.abs(p.tiltCos)));
        drawStar(ctx, 4.5 * p.scalar, 9.5 * p.scalar);
      } else if (p.shape === 'streamer') {
        ctx.beginPath();
        ctx.lineWidth = Math.max(2, 2.8 * p.scalar);
        ctx.lineCap = 'round';
        ctx.moveTo(p.x, p.y);
        const mx = (p.x + p.wobbleX) * 0.5 + p.tiltSin * 7 * p.scalar;
        const my = (p.y + p.wobbleY) * 0.5 + p.tiltCos * 7 * p.scalar;
        ctx.quadraticCurveTo(mx, my, p.wobbleX + (p.wobbleX - p.x), p.wobbleY + (p.wobbleY - p.y));
        ctx.stroke();
      } else {
        ctx.beginPath();
        ctx.moveTo(Math.floor(p.x), Math.floor(p.y));
        ctx.lineTo(Math.floor(p.wobbleX), Math.floor(y1));
        ctx.lineTo(Math.floor(x2), Math.floor(y2));
        ctx.lineTo(Math.floor(x1), Math.floor(p.wobbleY));
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();
      alive.push(p);
    }
    state.particles = alive;
    if (alive.length > 0) {
      state.rafId = requestAnimationFrame(stepFrame);
    } else {
      window.removeEventListener('resize', state.onResize);
      state.canvas.remove();
      _confettiState = null;
    }
  };
  state.rafId = requestAnimationFrame(stepFrame);
}

function celebrateConfetti(anchorEl) {
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const w = window.innerWidth || 1280;
  const h = window.innerHeight || 720;
  let ox = w * 0.84;
  let oy = h * 0.16;
  if (anchorEl && typeof anchorEl.getBoundingClientRect === 'function') {
    const rect = anchorEl.getBoundingClientRect();
    if (rect.width > 0 || rect.height > 0) {
      ox = rect.left + rect.width * 0.5;
      oy = rect.top + rect.height * 0.45;
    }
  }
  _spawnConfettiBurst({
    ox, oy, particleCount: 180, angle: 90, spread: 360,
    startVelocity: 54, decay: 0.912, gravity: 1.05, ticks: 230, scalar: 1.28,
  });
  setTimeout(() => {
    _spawnConfettiBurst({
      x: 0.08, y: 0.68, particleCount: 70, angle: 58, spread: 64,
      startVelocity: 64, decay: 0.91, gravity: 1.0, drift: 0.2, ticks: 220, scalar: 1.22,
    });
    _spawnConfettiBurst({
      x: 0.92, y: 0.68, particleCount: 70, angle: 122, spread: 64,
      startVelocity: 64, decay: 0.91, gravity: 1.0, drift: -0.2, ticks: 220, scalar: 1.22,
    });
  }, 150);
  setTimeout(() => {
    _spawnConfettiBurst({
      ox, oy, particleCount: 45, angle: 90, spread: 360,
      startVelocity: 36, decay: 0.915, gravity: 0.85, ticks: 210, scalar: 1.38,
      shapes: ['star', 'circle'], colors: ['#fbbf24', '#fde047', '#f59e0b', '#fffbeb'],
    });
  }, 320);
}

function dismissStarPrompt(persist = true) {
  if (_starAutoHideTimer) { clearTimeout(_starAutoHideTimer); _starAutoHideTimer = null; }
  const box = document.getElementById('starPrompt');
  if (box) box.classList.remove('show');
  if (persist) {
    _starStorageSet(STAR_DISMISSED_KEY, true);
    fetch('/api/github-star-dismiss', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ csrf: CSRF_TOKEN }),
    }).catch(() => undefined);
  }
}

function resetStarPrompt() {
  if (_starAutoHideTimer) { clearTimeout(_starAutoHideTimer); _starAutoHideTimer = null; }
  const box = document.getElementById('starPrompt');
  const icon = document.getElementById('starPromptIcon');
  const title = document.getElementById('starPromptTitle');
  const desc = document.getElementById('starPromptDesc');
  const actions = document.getElementById('starPromptActions');
  if (box) box.classList.remove('is-thanks');
  if (icon) icon.innerHTML = STAR_I18N.starIcon;
  if (title) title.textContent = STAR_I18N.promptTitle;
  if (desc) desc.textContent = STAR_I18N.promptDesc;
  if (actions) {
    actions.innerHTML = '';
    const dismissBtn = document.createElement('button');
    dismissBtn.type = 'button';
    dismissBtn.className = 'btn ghost';
    dismissBtn.textContent = STAR_I18N.dismiss;
    dismissBtn.onclick = () => dismissStarPrompt(true);
    const ctaBtn = document.createElement('button');
    ctaBtn.type = 'button';
    ctaBtn.className = 'btn star-cta';
    ctaBtn.id = 'starActionBtn';
    ctaBtn.textContent = STAR_I18N.cta;
    ctaBtn.onclick = () => starInPlace();
    actions.append(dismissBtn, ctaBtn);
  }
}

function showThanksInPlace() {
  if (_starAutoHideTimer) clearTimeout(_starAutoHideTimer);
  const box = document.getElementById('starPrompt');
  const icon = document.getElementById('starPromptIcon');
  const title = document.getElementById('starPromptTitle');
  const desc = document.getElementById('starPromptDesc');
  const actions = document.getElementById('starPromptActions');
  if (box) { box.classList.add('show'); box.classList.add('is-thanks'); }
  if (icon) icon.innerHTML = STAR_I18N.sparkleIcon;
  if (title) title.textContent = STAR_I18N.thanksTitle;
  if (desc) desc.textContent = STAR_I18N.thanksDesc;
  if (actions) {
    actions.innerHTML = '';
    const link = document.createElement('a');
    link.className = 'btn ghost';
    link.href = GITHUB_REPO_URL;
    link.target = '_blank';
    link.rel = 'noreferrer';
    link.textContent = 'GitHub';
    actions.appendChild(link);
  }
  _starAutoHideTimer = setTimeout(() => dismissStarPrompt(false), 5000);
}

async function starInPlace() {
  const box = document.getElementById('starPrompt');
  const btn = document.getElementById('starActionBtn');
  if (btn) { btn.disabled = true; btn.textContent = STAR_I18N.starring; }
  try {
    const resp = await fetch('/api/github-star', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ csrf: CSRF_TOKEN }),
    });
    const data = await resp.json().catch(() => ({ ok: false, fallback_url: GITHUB_REPO_URL }));
    if (data.ok && data.starred) {
      _starStorageSet(STAR_DONE_KEY, true);
      _starStorageSet(STAR_DISMISSED_KEY, true);
      showThanksInPlace();
      celebrateConfetti(box);
      return;
    }
    const targetUrl = data.fallback_url || GITHUB_REPO_URL;
    const canPopup = !navigator.userActivation || navigator.userActivation.isActive !== false;
    const opened = canPopup ? window.open(targetUrl, '_blank', 'noopener,noreferrer') : null;
    if (opened) {
      _starStorageSet(STAR_DISMISSED_KEY, true);
      showThanksInPlace();
      celebrateConfetti(box);
      return;
    }
    if (btn) {
      btn.disabled = false;
      btn.textContent = STAR_I18N.openGh;
      btn.onclick = () => {
        window.open(targetUrl, '_blank', 'noopener,noreferrer');
        _starStorageSet(STAR_DISMISSED_KEY, true);
        showThanksInPlace();
        celebrateConfetti(box);
      };
    }
  } catch (err) {
    if (btn) {
      btn.disabled = false;
      btn.textContent = STAR_I18N.openGh;
      btn.onclick = () => {
        window.open(GITHUB_REPO_URL, '_blank', 'noopener,noreferrer');
        _starStorageSet(STAR_DISMISSED_KEY, true);
        showThanksInPlace();
        celebrateConfetti(box);
      };
    }
  }
}

function isMatureEnough(info) {
  const m = (info && info.maturity) || {};
  const ageHours = Number(m.age_hours || 0);
  const taskCount = Number(m.task_count || 0);
  const totalOps = Math.max(Number(m.server_ops || 0), _starGetInt(STAR_ACTIONS_KEY));
  const sessions = _starGetInt(STAR_SESSIONS_KEY);
  return (ageHours >= 0.25 && totalOps >= 5)
    || (ageHours >= 24 && (sessions >= 3 || taskCount >= 2 || totalOps >= 2))
    || (taskCount >= 3 && sessions >= 2);
}

function waitForVisibleAttention() {
  return new Promise((resolve) => {
    let calmTimer = null;
    let seenSignal = false;
    let done = false;
    const signals = ['pointermove', 'pointerdown', 'wheel', 'keydown', 'touchstart'];
    const isViewClear = () => {
      if (document.visibilityState !== 'visible' || !document.hasFocus()) return false;
      const dlg = document.getElementById('settingsModal');
      if (dlg && dlg.open) return false;
      const upd = document.getElementById('updatePrompt');
      if (upd && upd.classList.contains('show')) return false;
      const toast = document.getElementById('toast');
      if (toast && toast.classList.contains('show')) return false;
      return true;
    };
    const cleanup = () => {
      if (calmTimer) clearTimeout(calmTimer);
      signals.forEach((ev) => window.removeEventListener(ev, onSignal, true));
      document.removeEventListener('visibilitychange', scheduleCheck);
      window.removeEventListener('focus', scheduleCheck);
    };
    const scheduleCheck = () => {
      if (done) return;
      if (calmTimer) clearTimeout(calmTimer);
      if (!seenSignal || !isViewClear()) {
        if (seenSignal && document.visibilityState === 'visible' && document.hasFocus()) {
          calmTimer = setTimeout(scheduleCheck, 600);
        }
        return;
      }
      calmTimer = setTimeout(() => {
        if (done) return;
        if (!isViewClear()) {
          scheduleCheck();
          return;
        }
        done = true;
        cleanup();
        resolve();
      }, 1200);
    };
    const onSignal = () => {
      seenSignal = true;
      scheduleCheck();
    };
    signals.forEach((ev) => window.addEventListener(ev, onSignal, { capture: true, passive: true }));
    document.addEventListener('visibilitychange', scheduleCheck);
    window.addEventListener('focus', scheduleCheck);
  });
}

(function initStarPrompt() {
  const canPersist = _canPersistStar();
  if (canPersist) {
    const nowMs = Date.now();
    const lastMs = _starGetInt(STAR_LAST_SESSION_KEY);
    if (!lastMs || (nowMs - lastMs) > 30 * 60 * 1000) {
      _starSetInt(STAR_SESSIONS_KEY, _starGetInt(STAR_SESSIONS_KEY) + 1);
      _starSetInt(STAR_LAST_SESSION_KEY, nowMs);
    }
  }

  const params = new URLSearchParams(window.location.search || '');
  if (params.get('star_preview') === '1') {
    setTimeout(() => {
      resetStarPrompt();
      const box = document.getElementById('starPrompt');
      if (box) box.classList.add('show');
    }, 600);
    return;
  }

  fetch('/api/github-star')
    .then((r) => (r.ok ? r.json() : null))
    .then(async (info) => {
      if (!info) return;
      if (info.starred === true) {
        _starStorageSet(STAR_DONE_KEY, true);
        _starStorageSet(STAR_DISMISSED_KEY, true);
        return;
      }
      if (info.maturity && info.maturity.dismissed) {
        _starStorageSet(STAR_DISMISSED_KEY, true);
        return;
      }
      if (!canPersist || _starStorageGet(STAR_DISMISSED_KEY)) return;
      if (!isMatureEnough(info)) return;
      await waitForVisibleAttention();
      if (_starStorageGet(STAR_DISMISSED_KEY) || _starStorageGet(STAR_DONE_KEY)) return;
      resetStarPrompt();
      const box = document.getElementById('starPrompt');
      if (box) box.classList.add('show');
    })
    .catch(() => undefined);
})();

let _activeUpdateRef = '';
function _updDismissKey(ref) {
  return 'pro:update-dismissed:' + String(ref || 'latest');
}
function dismissUpdatePrompt(persist = true) {
  const box = document.getElementById('updatePrompt');
  if (box) box.classList.remove('show');
  if (persist && _activeUpdateRef) {
    try { localStorage.setItem(_updDismissKey(_activeUpdateRef), '1'); } catch (e) {}
  }
}
function showUpdatePrompt(info) {
  const box = document.getElementById('updatePrompt');
  const pill = document.getElementById('updateVerPill');
  const desc = document.getElementById('updatePromptDesc');
  const diffLink = document.getElementById('updateDiffLink');
  const btn = document.getElementById('updateActionBtn');
  if (!box || !info) return;

  _activeUpdateRef = String(info.target_ref || info.remote_short_sha || '');
  const localLabel = 'v' + String(info.local_version || APP_VERSION);
  if (pill) {
    if (info.channel === 'release' && info.release_tag) {
      pill.textContent = localLabel + ' -> ' + info.release_tag;
    } else if (info.behind_count) {
      pill.textContent = UPDATE_I18N.behind.replace('{n}', String(info.behind_count));
    } else {
      pill.textContent = _activeUpdateRef || 'main';
    }
  }
  const summary = info.release_summary || info.commit_message || '';
  const blockMsg = PAGE_LANG === 'en' ? (info.block_reason_en || info.block_reason || '') : (info.block_reason || '');
  if (desc) {
    if (!info.can_auto_update && blockMsg) {
      desc.textContent = (summary ? summary + ' — ' : '') + blockMsg;
    } else {
      desc.textContent = summary || GITHUB_REPO_URL;
    }
  }
  if (diffLink) {
    diffLink.href = info.compare_url || GITHUB_REPO_URL;
  }
  if (btn) {
    btn.style.display = info.can_auto_update ? 'inline-flex' : 'none';
    btn.disabled = false;
    btn.textContent = UPDATE_I18N.now;
  }
  const starBox = document.getElementById('starPrompt');
  if (starBox) starBox.classList.remove('show');
  box.classList.add('show');
}

async function checkForUpdates(force = true) {
  const btn = document.getElementById('btnCheckUpdate');
  const origHtml = btn ? btn.innerHTML : '';
  if (btn) {
    btn.disabled = true;
    const lbl = btn.querySelector('span');
    if (lbl) lbl.textContent = UPDATE_I18N.checking;
  }
  try {
    const resp = await fetch('/api/update-status' + (force ? '?force=1' : ''));
    const info = await resp.json().catch(() => null);
    if (!info || !info.ok) {
      showToast(UPDATE_I18N.offline, false);
      return;
    }
    if (info.update_available) {
      try { localStorage.removeItem(_updDismissKey(info.target_ref || info.remote_short_sha)); } catch (e) {}
      showUpdatePrompt(info);
    } else {
      showToast(UPDATE_I18N.latest + ' (v' + String(info.local_version || APP_VERSION) + ')', true);
    }
  } catch (err) {
    showToast(UPDATE_I18N.offline, false);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = origHtml;
    }
  }
}

async function _pollHealthAndReload(msgText) {
  for (let i = 0; i < 20; i++) {
    await new Promise((r) => setTimeout(r, 800));
    try {
      const r = await fetch('/api/health', { cache: 'no-store' });
      if (r.ok) {
        try { sessionStorage.setItem('fleet_flash', JSON.stringify({ text: msgText, ok: true })); } catch (e) {}
        window.location.reload();
        return;
      }
    } catch (e) {}
  }
  window.location.reload();
}

async function runSelfUpdate() {
  const btn = document.getElementById('updateActionBtn');
  if (btn) { btn.disabled = true; btn.textContent = UPDATE_I18N.updating; }
  try {
    const resp = await fetch('/api/self-update', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ csrf: CSRF_TOKEN }),
    });
    const data = await resp.json().catch(() => ({ ok: resp.ok, message: resp.statusText }));
    const msgText = data.message || (data.ok ? 'Updated' : 'Update failed');
    if (data.ok && data.restarting) {
      if (btn) btn.textContent = UPDATE_I18N.restarting;
      showToast(msgText, true);
      setTimeout(() => { _pollHealthAndReload(msgText); }, 900);
      return;
    }
    showToast(msgText, !!data.ok);
    if (data.ok) {
      dismissUpdatePrompt(false);
    } else if (btn) {
      btn.disabled = false;
      btn.textContent = UPDATE_I18N.now;
    }
  } catch (err) {
    showToast(String(err), false);
    if (btn) { btn.disabled = false; btn.textContent = UPDATE_I18N.now; }
  }
}

(function initUpdateCheck() {
  const params = new URLSearchParams(window.location.search || '');
  if (params.get('update_preview') === '1') {
    setTimeout(() => {
      showUpdatePrompt({
        ok: true,
        update_available: true,
        channel: 'release',
        target_ref: 'v3.1.0',
        release_tag: 'v3.1.0',
        release_summary: PAGE_LANG === 'en' ? 'iOS 27 Liquid Glass cockpit & one-click GitHub self-update.' : 'iOS 27 Liquid Glass 驾驶舱与一键自动更新上线。',
        compare_url: GITHUB_REPO_URL + '/releases',
        local_version: APP_VERSION,
        can_auto_update: true,
      });
    }, 450);
    return;
  }
  fetch('/api/update-status')
    .then((r) => (r.ok ? r.json() : null))
    .then((info) => {
      if (!info || !info.ok || !info.update_available) return;
      const ref = String(info.target_ref || info.remote_short_sha || '');
      try {
        if (ref && localStorage.getItem(_updDismissKey(ref)) === '1') return;
      } catch (e) {}
      showUpdatePrompt(info);
    })
    .catch(() => undefined);
})();
"""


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
    capabilities: dict[str, Any] | None = None,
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

        wakeup_html = (
            f'<div class="verdict-actions">'
            f'<form method="POST" action="/api/wakeup" data-async="1" style="margin:0">'
            f"{state_inputs}"
            f'<span class="lg-press-wrap"><div id="wakeGlass" class="wake-glass"><div class="lg-content">'
            f'<button class="btn-primary" type="submit">{ICONS["bolt"]} <span>{html.escape(t["btn_wakeup"])}</span></button>'
            f"</div></div></span></form></div>"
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
            sync_inline = (
                f'<form method="POST" action="/api/sync-gcp-credits" data-async="1" style="margin:0">'
                f"{state_inputs}"
                f'<button type="submit" class="btn primary">{ICONS["refresh"]} {html.escape(t["sync_gcp"])}</button></form>'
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
    if awaiting:
        ticket_cards: list[str] = []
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
                      <button class="btn primary" type="submit">{ICONS['check']} {html.escape(t['btn_approve'])}</button>
                    </form>
                  </div>
                </article>
                """
            )
        approvals_html = f'<div class="tickets-grid">{"".join(ticket_cards)}</div>'
    else:
        approvals_html = (
            f'<article class="card empty-card">'
            f'<span class="empty-icon" aria-hidden="true">{ICONS["check"]}</span>'
            f'<div class="card-title">{html.escape(t["awaiting_clear"])}</div>'
            f"</article>"
        )

    history_rows = "".join(
        f"<tr><th><code>{html.escape(str(tk['task_id']))}</code></th>"
        f"<td>{html.escape(str(tk['project']))}</td>"
        f"<td>{html.escape(_no_mid_dot(str(tk['title'])))}</td>"
        f"<td><span class='source-badge muted'>{html.escape(_no_mid_dot(str(tk['status'])))}</span></td>"
        f"<td class='num'>{html.escape(str(tk['updated_at']))}</td></tr>"
        for tk in others[:12]
    )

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
        _JS_TEMPLATE.replace("__LOCAL_PAID_USD__", f"{paid_local_used:.6f}")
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
    nav_badge_html = f'<span class="nav-badge num">{len(awaiting)}</span>' if awaiting else ""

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
{_CSS_BLOCK}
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

  <section id="view-approval" class="view" role="tabpanel" aria-labelledby="tab-approval">
    <div class="stack">
      {approvals_html}
      <section class="card">
        <div class="card-head">
          <h2 class="card-title">{html.escape(t['sec_history'])}</h2>
          <span class="status-pill num">{len(others)}</span>
        </div>
        <div class="table-wrap" tabindex="0" role="region" aria-label="{html.escape(t['sec_history'])}">
          <table>
            <thead><tr><th>{html.escape(t['th_id'])}</th><th>{html.escape(t['th_proj'])}</th><th>{html.escape(t['th_title'])}</th><th>{html.escape(t['th_status'])}</th><th>{html.escape(t['th_updated'])}</th></tr></thead>
            <tbody>{history_rows or f'<tr><td colspan="5">{html.escape(t["no_rows"])}</td></tr>'}</tbody>
          </table>
        </div>
      </section>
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
      <button type="submit" class="btn primary">{html.escape(t['btn_save'])}</button>
    </div>
  </form>
</dialog>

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

const initView = ['overview', 'approval', 'system'].includes(window.location.hash.replace('#', ''))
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

const wakeGlass = wakeEl ? mountGlass(wakeEl, {{
  preset: 'button',
  theme: initTheme,
  lightAngle: 225,
  reflection: 0.8,
  radius: 20,
  edgeWidth: 9,
  displacement: 5,
  blur: 1.25,
}}) : null;

const pressHandles = Array.from(document.querySelectorAll('.lg-press-wrap')).map((el) =>
  mountPressMotion(el, {{ travelPx: 2.5 }})
);

window.__lgOn = true;
document.documentElement.classList.add('lg-on');

function syncGlassTheme(nextTheme) {{
  const theme = nextTheme === 'dark' || nextTheme === 'light' ? nextTheme : resolveTheme();
  if (topbarGlass) topbarGlass.update({{ theme }});
  if (dockGlass) dockGlass.update({{ theme }});
  if (wakeGlass) wakeGlass.update({{ theme }});
  if (navSeg) navSeg.updateGlass({{ theme }});
  if (langSeg) langSeg.updateGlass({{ theme }});
}}

window.addEventListener('fleet-theme-change', (ev) => syncGlassTheme(ev.detail && ev.detail.theme));
if (window.matchMedia) {{
  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => syncGlassTheme());
}}
window.addEventListener('hashchange', () => {{
  const h = window.location.hash.replace('#', '');
  if (navSeg && ['overview', 'approval', 'system'].includes(h)) {{
    navSeg.select(h, {{ notify: false }});
  }}
}});
window.addEventListener('beforeunload', () => {{
  if (topbarGlass) topbarGlass.destroy();
  if (dockGlass) dockGlass.destroy();
  if (wakeGlass) wakeGlass.destroy();
  if (navSeg) navSeg.destroy();
  if (langSeg) langSeg.destroy();
  pressHandles.forEach((p) => p.destroy());
}});
</script>
</body>
</html>"""
