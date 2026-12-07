#!/usr/bin/env python3
"""Deterministic 0-token driver for native macOS Gemini.app via `agent-desktop`.

Replaces 25+ LLM GUI exploration turns (~980K tokens) with 1 deterministic shell call
(<20K tokens total orchestration overhead).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

_REF_RE = re.compile(r"@s[a-z0-9]+:e\d+")
_STOP_LABELS = ("停止回答", "停止生成", "Stop responding", "Stop")
_SEND_LABELS = ("发送", "Send", "提交", "Submit")
_COPY_LABELS = ("复制", "Copy response", "Copy")


def _run_ad(args: list[str], timeout: float = 12.0) -> tuple[bool, Any, str]:
    """Run an `agent-desktop` command and parse JSON output safely."""
    bin_path = shutil.which("agent-desktop")
    if not bin_path:
        return False, None, "agent-desktop CLI not found in PATH"
    try:
        proc = subprocess.run([bin_path, *args], capture_output=True, text=True, timeout=timeout)
    except (subprocess.SubprocessError, OSError) as exc:
        return False, None, str(exc)
    raw = (proc.stdout or "").strip()
    if "{" in raw:
        try:
            data = json.loads(raw[raw.index("{") :])
            if isinstance(data, dict):
                if data.get("ok") is False:
                    err = (data.get("error") or {}).get("message") or raw[:200]
                    return False, data, str(err)
                return proc.returncode == 0, data, ""
        except json.JSONDecodeError:
            pass
    return proc.returncode == 0, raw, (proc.stderr or raw)[:240]


def _walk_nodes(obj: Any) -> list[dict[str, Any]]:
    """Flatten nested AX tree dicts/lists into a simple list of node dicts."""
    out: list[dict[str, Any]] = []
    if isinstance(obj, dict):
        if any(k in obj for k in ("ref_id", "ref", "id", "role", "name", "title", "label")):
            out.append(obj)
        for v in obj.values():
            if isinstance(v, (dict, list)):
                out.extend(_walk_nodes(v))
    elif isinstance(obj, list):
        for item in obj:
            out.extend(_walk_nodes(item))
    return out


def _node_ref(node: dict[str, Any]) -> str:
    for k in ("ref_id", "ref", "id"):
        v = str(node.get(k) or "").strip()
        if _REF_RE.fullmatch(v):
            return v
    return ""


def _node_text(node: dict[str, Any]) -> str:
    parts = [str(node.get(k) or "") for k in ("name", "title", "label", "description", "placeholder")]
    return " ".join(p for p in parts if p).strip()


def _find_button_refs(app: str, labels: tuple[str, ...]) -> list[str]:
    refs: list[str] = []
    for lbl in labels:
        ok, data, _ = _run_ad(["find", "--app", app, "--role", "button", "--name", lbl], timeout=6.0)
        if not ok or data is None:
            continue
        for node in _walk_nodes(data):
            r = _node_ref(node)
            if r and r not in refs:
                refs.append(r)
        if refs:
            return refs
    return refs


def _find_input_ref(snapshot_data: Any) -> str:
    nodes = _walk_nodes(snapshot_data)
    fallback = ""
    for node in nodes:
        role = str(node.get("role") or "").lower()
        ref = _node_ref(node)
        if not ref:
            continue
        if any(r in role for r in ("textarea", "textfield", "textbox", "combobox")):
            txt = _node_text(node).lower()
            if any(k in txt for k in ("输入", "问", "ask", "gemini", "prompt", "message")):
                return ref
            fallback = ref
    return fallback


def _find_copy_refs_in_snapshot(snapshot_data: Any) -> list[str]:
    refs: list[str] = []
    for node in _walk_nodes(snapshot_data):
        role = str(node.get("role") or "").lower()
        if "button" not in role:
            continue
        ref = _node_ref(node)
        if not ref or ref in refs:
            continue
        txt = _node_text(node).lower()
        if any(k in txt for k in ("复制", "copy")):
            refs.append(ref)
    return refs


def _has_visible_window(app: str) -> bool:
    ok_w, data_w, _ = _run_ad(["list-windows", "--app", app], timeout=5.0)
    return bool(ok_w and _walk_nodes(data_w))


def _pbpaste() -> str:
    try:
        proc = subprocess.run(["pbpaste"], capture_output=True, text=True, timeout=4.0)
        return proc.stdout if proc.returncode == 0 else ""
    except (subprocess.SubprocessError, OSError):
        return ""


def _pbcopy(text: str) -> None:
    try:
        subprocess.run(["pbcopy"], input=text, text=True, capture_output=True, timeout=4.0)
    except (subprocess.SubprocessError, OSError):
        pass


def ask_gemini_desktop(
    prompt: str,
    *,
    app: str = "Gemini",
    out_path: Path | None = None,
    deep_research: bool = False,
    timeout_sec: float = 240.0,
    poll_sec: float = 4.0,
) -> dict[str, Any]:
    """Send prompt to local Gemini.app, wait deterministically, copy response to out_path."""
    t0 = time.time()
    if sys.platform != "darwin":
        return {"ok": False, "error": "Gemini.app automation requires macOS"}
    if not shutil.which("agent-desktop"):
        return {"ok": False, "error": "agent-desktop not installed"}

    subprocess.run(["open", "-a", app], capture_output=True, timeout=6.0, check=False)
    win_ready = False
    for _ in range(10):
        ok_w, data_w, _ = _run_ad(["list-windows", "--app", app], timeout=5.0)
        if ok_w and _walk_nodes(data_w):
            win_ready = True
            break
        time.sleep(0.6)
    if not win_ready:
        return {"ok": False, "error": f"No visible {app}.app window found; open {app} and sign in first"}

    # Always start a clean New Chat so tasks never bleed into previous conversations
    new_chat_refs = _find_button_refs(app, ("New chat", "发起新对话", "新对话", "New conversation", "新建对话"))
    if new_chat_refs:
        _run_ad(["click", new_chat_refs[0]], timeout=5.0)
        time.sleep(0.8)

    if deep_research:
        dr_refs = _find_button_refs(app, ("Deep Research", "深度研究"))
        if dr_refs:
            _run_ad(["click", dr_refs[0]], timeout=5.0)
            time.sleep(0.5)

    ok_snap, snap, err_snap = _run_ad(["snapshot", "--app", app, "-i", "--compact"], timeout=10.0)
    if not ok_snap:
        return {"ok": False, "error": f"Failed to snapshot {app}: {err_snap}"}

    input_ref = _find_input_ref(snap)
    if not input_ref:
        return {"ok": False, "error": f"Prompt input field not found in {app}.app"}

    initial_copy_count = len(_find_button_refs(app, _COPY_LABELS))

    ok_set, _, err_set = _run_ad(["set-value", input_ref, prompt], timeout=10.0)
    if not ok_set:
        return {"ok": False, "error": f"Failed to set prompt value: {err_set}"}
    time.sleep(0.4)

    send_refs = _find_button_refs(app, _SEND_LABELS)
    if send_refs:
        _run_ad(["click", send_refs[-1]], timeout=6.0)
    else:
        _run_ad(["press", "Return"], timeout=6.0)

    # Pure-Python deterministic wait loop (0 LLM tokens!)
    # Phase 1: wait up to 10s for generation to start (Stop button) or finish fast (new Copy button)
    start_deadline = time.time() + 10.0
    while time.time() < start_deadline:
        if _find_button_refs(app, _STOP_LABELS):
            break
        if len(_find_button_refs(app, _COPY_LABELS)) > initial_copy_count:
            break
        time.sleep(1.0)

    # Phase 2: wait until Stop button disappears (ignore transient window-hidden states)
    deadline = t0 + max(15.0, float(timeout_sec))
    while time.time() < deadline:
        if _find_button_refs(app, _STOP_LABELS):
            time.sleep(max(2.0, float(poll_sec)))
            continue
        if not _has_visible_window(app):
            time.sleep(max(2.0, float(poll_sec)))
            continue
        break
    else:
        return {"ok": False, "error": f"Timed out after {timeout_sec:.0f}s waiting for {app}.app"}

    # Phase 3: retry locating Copy button (handles long-response toolbar mount delay)
    copy_refs: list[str] = []
    for attempt in range(8):
        time.sleep(1.2 if attempt == 0 else 1.5)
        if attempt == 2:
            subprocess.run(["open", "-a", app], capture_output=True, timeout=6.0, check=False)
        copy_refs = _find_button_refs(app, _COPY_LABELS)
        if not copy_refs:
            ok_s2, snap2, _ = _run_ad(["snapshot", "--app", app, "-i", "--compact"], timeout=10.0)
            if ok_s2:
                copy_refs = _find_copy_refs_in_snapshot(snap2)
        if copy_refs and (len(copy_refs) > initial_copy_count or attempt >= 3):
            break

    if not copy_refs:
        return {"ok": False, "error": f"Copy button not found in {app}.app after completion"}

    prev_clip = _pbpaste()
    _pbcopy("")
    ok_cp = False
    err_cp = ""
    for cp_try in range(4):
        target_ref = copy_refs[-1]
        # Try direct AX click first so we never scroll the left sidebar by mistake
        ok_cp, _, err_cp = _run_ad(["click", target_ref], timeout=6.0)
        if ok_cp:
            break
        if any(k in err_cp.lower() for k in ("offscreen", "not actionable", "visible")):
            subprocess.run(["open", "-a", app], capture_output=True, timeout=6.0, check=False)
            # Focus the main right-hand prompt field before scrolling so the left nav sidebar is never scrolled
            ok_s3, snap3, _ = _run_ad(["snapshot", "--app", app, "-i", "--compact"], timeout=8.0)
            if ok_s3:
                main_input = _find_input_ref(snap3)
                if main_input:
                    _run_ad(["focus", main_input], timeout=4.0)
            _run_ad(["scroll-to", target_ref], timeout=5.0)
            time.sleep(0.5)
            refreshed = _find_button_refs(app, _COPY_LABELS)
            if refreshed:
                copy_refs = refreshed
            continue
        break
    if not ok_cp:
        _pbcopy(prev_clip)
        return {"ok": False, "error": f"Failed to click Copy button: {err_cp}"}

    answer = ""
    for wait_s in (0.6, 0.9):
        time.sleep(wait_s)
        answer = _pbpaste().strip()
        if answer:
            break
    if not answer:
        _pbcopy(prev_clip)
        return {"ok": False, "error": "Clipboard empty after clicking Copy"}

    saved_to = ""
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(answer + "\n", encoding="utf-8")
        saved_to = str(out_path)

    return {
        "ok": True,
        "chars": len(answer),
        "elapsed_sec": round(time.time() - t0, 1),
        "out": saved_to,
        "preview": answer[:220],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="0-token deterministic driver for local Gemini.app")
    parser.add_argument("prompt", help="Prompt text to send to Gemini.app")
    parser.add_argument("--out", default="", help="Optional path to save Markdown response")
    parser.add_argument("--app", default="Gemini", help="macOS app name (default: Gemini)")
    parser.add_argument("--deep-research", action="store_true", help="Click Deep Research mode if visible")
    parser.add_argument("--timeout", type=float, default=240.0, help="Max wait seconds (default: 240)")
    args = parser.parse_args(argv)

    out_p = Path(args.out).expanduser() if args.out else None
    res = ask_gemini_desktop(
        args.prompt,
        app=args.app,
        out_path=out_p,
        deep_research=bool(args.deep_research),
        timeout_sec=float(args.timeout),
    )
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
