"""Pure SVG gauge/ring renderers and Liquid Glass button helpers for the Cockpit UI."""

from __future__ import annotations

import html
from typing import Any

from .cockpit_i18n import ICONS, _pick_lang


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


def _bar_color(pool_id: str, pct: float) -> str:
    if pool_id in ("gdrive_bus", "storage_drive"):
        return "var(--info)"
    if pct >= 40.0:
        return "var(--ok)"
    if pct >= 15.0:
        return "var(--warn)"
    return "var(--danger)"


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
