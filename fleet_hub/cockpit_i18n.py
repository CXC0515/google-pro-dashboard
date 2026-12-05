"""Bilingual i18n strings, SVG icons, and formatting helpers for the Pro Dashboard Cockpit."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any

GITHUB_REPO_URL = "https://github.com/CXC0515/google-pro-dashboard"

_BJT = timezone(timedelta(hours=8))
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
        "lbl_model": "Google AI Studio 付费 API 模型",
        "lbl_proxy": "本地代理地址（可选）",
        "lbl_notify": "推送通知 URL（多个逗号分隔，如 feishu://... 或 tgram://...）",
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
        "lbl_model": "AI Studio Paid API Model",
        "lbl_proxy": "HTTP Proxy URL (optional)",
        "lbl_notify": "Push Alert URLs (comma-separated, e.g. feishu://..., tgram://...)",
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


def _fmt_human_time(raw: str) -> tuple[str, str]:
    """Format ISO timestamp into 24-hour Beijing time (MM-DD HH:MM) with raw ISO tooltip."""
    text = str(raw or "").strip()
    if not text:
        return "-", ""
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        dt = dt.replace(tzinfo=_BJT) if dt.tzinfo is None else dt.astimezone(_BJT)
        return dt.strftime("%m-%d %H:%M"), text
    except ValueError:
        return text[:16].replace("T", " "), text


def _no_mid_dot(text: str) -> str:
    """Strip U+00B7 middle dots to maintain clean UI typography."""
    return str(text or "").replace(" \u00b7 ", " / ").replace("\u00b7", " ").strip()


def _clean_badge(text: str) -> str:
    return _no_mid_dot(_LEADING_EMOJI_RE.sub("", str(text or "")).strip())


def _pick_lang(item: dict[str, Any], key: str, is_en: bool) -> str:
    if is_en:
        en_val = item.get(f"{key}_en")
        if en_val is not None and str(en_val) != "":
            return _no_mid_dot(str(en_val))
    return _no_mid_dot(str(item.get(key) or ""))


def _fmt_tok(n: int | float) -> str:
    val = float(n or 0)
    if val >= 1_000_000_000:
        return f"{val / 1_000_000_000:.2f}B"
    if val >= 1_000_000:
        return f"{val / 1_000_000:.1f}M"
    if val >= 1_000:
        return f"{val / 1_000:.1f}K"
    return str(int(val))
