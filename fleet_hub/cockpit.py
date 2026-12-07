"""Localhost-only Web Cockpit HTTP server (approvals, live telemetry, calibration settings)."""

from __future__ import annotations

import errno
import hashlib
import json
import queue
import re
import subprocess
import sys
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

LG_STATIC_DIR = Path(__file__).resolve().parent / "static" / "lg"
_SAFE_ASSET_RE = re.compile(r"^[A-Za-z0-9_.-]+\.(js|css)$")
_SAFE_DELIVERY_SEG_RE = re.compile(r"^[A-Za-z0-9._-]+$")
MAX_BODY_BYTES = 65536


class _BodyTooLargeError(Exception):
    pass


class _BadBodyError(Exception):
    pass
_DELIVERY_MIMES: dict[str, str] = {
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".md": "text/plain; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".pdf": "application/pdf",
}

from datetime import datetime, timedelta, timezone
from .agy_quota_probe import dispatch_task_to_antigravity, extract_delivery_filename_from_transcript
from .approval_md import render_approval_center
from .bridges import GITHUB_REPO_URL, check_github_starred, run_wakeup_trigger, star_github_repo
from .cockpit_ui import render_cockpit_page
from .config import load_secrets, save_settings_patch
from .db import FleetDB
from .notifier import send_test_message
from .state_bus import TelemetryBus
from .telemetry import collect_cockpit_snapshot, invalidate_telemetry_cache, sync_gcp_credits_live
from .updater import check_for_updates, perform_self_update
from .vertex_client import vertex_generate_content
from .workshop import LocalWorkshop
from .worktree import approve_task, request_revision, resolve_repo_map

NUMERIC_SETTINGS = (
    "PLAN_MONTHLY_USD",
    "PAID_API_MONTHLY_USD",
    "PAID_API_EXTERNAL_USED_USD",
    "FLOW_MONTHLY_CREDITS",
    "COLAB_MONTHLY_CU",
)
TEXT_SETTINGS = (
    "PLAN_TIER",
    "GEMINI_TRIAGE_MODEL",
    "GEMINI_AUDIT_MODEL",
    "VERTEX_PROJECT_ID",
    "VERTEX_LOCATION",
    "VERTEX_MODEL",
    "FLEET_PROXY",
    "FLEET_NOTIFY_URLS",
    "FLEET_ENABLE_DRIVE_INBOX",
)
SECRET_SETTINGS = (
    "GEMINI_PAID_API_KEY",
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHAT_ID",
)


class CockpitServer:
    """Thread-safe wrapper around ThreadingHTTPServer bound strictly to 127.0.0.1."""

    def __init__(
        self,
        db: FleetDB,
        ai_hub: Path,
        port: int = 7788,
        bus: TelemetryBus | None = None,
        workshop: LocalWorkshop | None = None,
    ) -> None:
        self.db = db
        self.ai_hub = ai_hub
        self.port = port
        self.csrf_token = self.db.get_or_create_csrf_token()
        self.bus = bus if bus is not None else TelemetryBus(db, ai_hub)
        self.workshop = workshop if workshop is not None else LocalWorkshop(db, ai_hub, bus=self.bus)
        self._serving = False
        self.server = ThreadingHTTPServer(("127.0.0.1", port), self._make_handler())

    def serve_forever(self) -> None:
        self._serving = True
        try:
            self.server.serve_forever()
        finally:
            self._serving = False

    def shutdown(self) -> None:
        if self._serving:
            self.server.shutdown()
        self.server.server_close()

    def _make_handler(self) -> type[BaseHTTPRequestHandler]:
        cockpit = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:
                return

            def _send_json(self, code: int, data: dict[str, Any]) -> None:
                body = json.dumps(data, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _send_html(self, code: int, content: str) -> None:
                body = content.encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _redirect(self, location: str, code: int = 303) -> None:
                self.send_response(code)
                self.send_header("Location", location)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def _is_same_origin(self) -> bool:
                origin = self.headers.get("Origin", "")
                if origin and not (
                    origin.startswith(f"http://127.0.0.1:{cockpit.port}")
                    or origin.startswith(f"http://localhost:{cockpit.port}")
                ):
                    return False
                return True

            def _read_body(self) -> str:
                if "chunked" in (self.headers.get("Transfer-Encoding", "")).lower():
                    chunks: list[bytes] = []
                    total = 0
                    while True:
                        line = self.rfile.readline(256).strip()
                        if not line:
                            continue
                        try:
                            size = int(line.split(b";", 1)[0], 16)
                        except ValueError as exc:
                            raise _BadBodyError("invalid_chunk_size") from exc
                        if size < 0:
                            raise _BadBodyError("negative_chunk_size")
                        if size == 0:
                            self.rfile.readline(256)
                            break
                        if total + size > MAX_BODY_BYTES:
                            raise _BodyTooLargeError("payload_too_large")
                        chunks.append(self.rfile.read(size))
                        total += size
                        self.rfile.readline(256)
                    return b"".join(chunks).decode("utf-8", errors="replace")
                try:
                    length = int(self.headers.get("Content-Length", "0") or 0)
                except ValueError as exc:
                    raise _BadBodyError("invalid_content_length") from exc
                if length > MAX_BODY_BYTES:
                    raise _BodyTooLargeError("payload_too_large")
                return self.rfile.read(max(0, length)).decode("utf-8", errors="replace")

            def _send_static_file(self, target: Path, ctype: str, cache_control: str = "no-cache") -> None:
                st = target.stat()
                etag = f'W/"{st.st_mtime_ns}-{st.st_size}"'
                if self.headers.get("If-None-Match") == etag:
                    self.send_response(304)
                    self.send_header("ETag", etag)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                raw = target.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("ETag", etag)
                self.send_header("Cache-Control", cache_control)
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self) -> None:
                parsed = urllib.parse.urlparse(self.path)
                qs = urllib.parse.parse_qs(parsed.query)
                privacy_q = qs.get("privacy", [""])[0]
                privacy = True if privacy_q == "1" else (False if privacy_q == "0" else None)
                lang_q = qs.get("lang", [""])[0].lower()
                lang = lang_q if lang_q in ("zh", "en") else None

                if parsed.path in (
                    "/api/approve",
                    "/api/revise",
                    "/api/dispatch-task",
                    "/api/archive-task",
                    "/api/unarchive-task",
                    "/api/set-task-zone",
                    "/api/toggle-turbo",
                    "/api/focus-antigravity",
                    "/api/create-task",
                    "/api/refresh-telemetry",
                    "/api/settings",
                    "/api/notify-test",
                    "/api/sync-gcp-credits",
                    "/api/wakeup",
                    "/api/self-update",
                    "/api/github-star-dismiss",
                ):
                    self._redirect("/", code=302)
                    return

                if parsed.path.startswith("/api/delivery/"):
                    parts = [urllib.parse.unquote(p) for p in parsed.path[len("/api/delivery/") :].split("/") if p]
                    if len(parts) != 2 or not all(_SAFE_DELIVERY_SEG_RE.match(p) and ".." not in p for p in parts):
                        self._send_json(400, {"ok": False, "error": "invalid_delivery_path"})
                        return
                    proj_name, fname = parts
                    target: Path | None = None
                    local_root = cockpit.workshop.deliveries_dir.resolve()
                    local_cand = (local_root / fname).resolve()
                    if local_cand.parent == local_root and local_cand.is_file():
                        target = local_cand
                    else:
                        try:
                            delivery_root = (cockpit.ai_hub / proj_name / "04_DELIVERY").resolve()
                            cloud_cand = (delivery_root / fname).resolve()
                            if cloud_cand.parent == delivery_root and cloud_cand.is_file():
                                target = cloud_cand
                        except OSError:
                            target = None
                    if target is None:
                        self._send_json(404, {"ok": False, "error": "delivery_not_found"})
                        return
                    ctype = _DELIVERY_MIMES.get(target.suffix.lower())
                    if not ctype:
                        self._send_json(403, {"ok": False, "error": "unsupported_delivery_type"})
                        return
                    raw_bytes = target.read_bytes()
                    if target.suffix.lower() == ".md" and qs.get("raw", [""])[0] != "1":
                        import html as _html
                        md_json = json.dumps(raw_bytes.decode("utf-8", errors="replace"), ensure_ascii=False).replace("</", "<\\/")
                        raw_link = f"/api/delivery/{urllib.parse.quote(proj_name)}/{urllib.parse.quote(fname)}?raw=1"
                        page = (
                            "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'/>"
                            f"<title>{_html.escape(fname)}</title>"
                            "<style>"
                            ":root{color-scheme:light dark;--bg:#0f1218;--card:#171c26;--fg:#e8edf5;--muted:#93a0b8;--bd:rgba(255,255,255,.1);--code:#222a38;--acc:#3b82f6}"
                            "@media(prefers-color-scheme:light){:root{--bg:#f5f7fb;--card:#fff;--fg:#111827;--muted:#64748b;--bd:rgba(15,23,42,.1);--code:#eef2f7;--acc:#2563eb}}"
                            "body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.75 -apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif}"
                            ".wrap{max-width:860px;margin:28px auto;padding:28px 34px;background:var(--card);border:1px solid var(--bd);border-radius:16px}"
                            ".bar{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:18px;padding-bottom:12px;border-bottom:1px solid var(--bd);font-size:13px;color:var(--muted)}"
                            ".bar a,.bar button{color:var(--fg);background:var(--code);border:1px solid var(--bd);border-radius:8px;padding:5px 11px;text-decoration:none;cursor:pointer;font-size:12px}"
                            "h1,h2,h3{margin:1.3em 0 .5em;line-height:1.35}code{background:var(--code);padding:2px 6px;border-radius:6px;font-family:ui-monospace,Menlo,monospace;font-size:13px}"
                            "pre{background:var(--code);padding:14px 16px;border-radius:10px;overflow:auto}pre code{background:none;padding:0}"
                            "ul,ol{padding-left:22px}li{margin:4px 0}blockquote{margin:12px 0;padding:4px 14px;border-left:3px solid var(--acc);color:var(--muted)}"
                            "</style></head><body><div class='wrap'>"
                            f"<div class='bar'><span>{_html.escape(fname)}</span><div style='display:flex;gap:8px'>"
                            f"<a href='{_html.escape(raw_link)}'>查看原文</a>"
                            "<button onclick='navigator.clipboard.writeText(RAW).then(()=>{this.textContent=\"已复制\"})'>复制全文</button>"
                            "</div></div><article id='md'></article></div>"
                            f"<script>const RAW={md_json};"
                            "const esc=s=>s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');"
                            "const inl=s=>esc(s).replace(/`([^`]+)`/g,'<code>$1</code>').replace(/\\*\\*([^*]+)\\*\\*/g,'<strong>$1</strong>');"
                            "let html='',inCode=false,buf=[];"
                            "for(const ln of RAW.split(/\\r?\\n/)){"
                            "if(ln.trim().startsWith('```')){if(inCode){html+='<pre><code>'+esc(buf.join('\\n'))+'</code></pre>';buf=[];inCode=false}else{inCode=true}continue}"
                            "if(inCode){buf.push(ln);continue}"
                            "const m=ln.match(/^(#{1,4})\\s+(.*)$/);if(m){html+=`<h${m[1].length}>${inl(m[2])}</h${m[1].length}>`;continue}"
                            "if(/^\\s*[-*]\\s+/.test(ln)){html+='<ul><li>'+inl(ln.replace(/^\\s*[-*]\\s+/,''))+'</li></ul>';continue}"
                            "if(/^\\s*\\d+\\.\\s+/.test(ln)){html+='<p>'+inl(ln)+'</p>';continue}"
                            "if(!ln.trim()){continue}"
                            "html+='<p>'+inl(ln)+'</p>';"
                            "}if(inCode&&buf.length)html+='<pre><code>'+esc(buf.join('\\n'))+'</code></pre>';"
                            "document.getElementById('md').innerHTML=html.replace(/<\\/ul><ul>/g,'');"
                            "</script></body></html>"
                        )
                        self._send_html(200, page)
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Length", str(len(raw_bytes)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(raw_bytes)
                    return

                if parsed.path == "/v1/state":
                    runtime = load_secrets()
                    snap = cockpit.bus.get_snapshot(ensure_warm=False)
                    snap["csrf"] = cockpit.db.get_or_create_csrf_token()
                    snap["tasks"] = cockpit.db.list_tasks(limit=60)
                    snap["settings"] = {
                        "plan_tier": runtime.plan_tier,
                        "vertex_project_id": runtime.vertex_project_id,
                        "vertex_location": runtime.vertex_location,
                        "vertex_model": runtime.vertex_model,
                        "fleet_proxy": runtime.fleet_proxy,
                        "fleet_notify_urls": runtime.fleet_notify_urls,
                        "enable_drive_inbox": runtime.enable_drive_inbox,
                    }
                    self._send_json(200, snap)
                    return

                if parsed.path == "/v1/tasks":
                    self._send_json(200, {"ok": True, "tasks": cockpit.db.list_tasks(limit=80)})
                    return

                if parsed.path.startswith("/v1/delivery/"):
                    tid = urllib.parse.unquote(parsed.path[len("/v1/delivery/") :]).strip()
                    ok_d, fname_d, content_d = cockpit.workshop.read_delivery(tid)
                    self._send_json(200 if ok_d else 404, {"ok": ok_d, "filename": fname_d, "content": content_d})
                    return

                if parsed.path == "/v1/stream":
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                    self.send_header("Cache-Control", "no-cache")
                    self.send_header("Connection", "keep-alive")
                    self.end_headers()
                    q = cockpit.bus.subscribe()
                    try:
                        self.wfile.write(b": connected\n\n")
                        self.wfile.flush()
                        while cockpit._serving:
                            try:
                                frame = q.get(timeout=15.0)
                                self.wfile.write(frame.encode("utf-8"))
                                self.wfile.flush()
                            except queue.Empty:
                                self.wfile.write(b": heartbeat\n\n")
                                self.wfile.flush()
                    except (BrokenPipeError, ConnectionResetError, OSError):
                        pass
                    finally:
                        cockpit.bus.unsubscribe(q)
                    return

                if parsed.path == "/api/health":
                    runtime = load_secrets()
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "port": cockpit.port,
                            "paid_api_enabled": runtime.paid_api_enabled,
                            "telegram_enabled": runtime.telegram_enabled,
                            "notify_enabled": runtime.notify_enabled,
                            "awaiting_count": len(cockpit.db.list_tasks(status="AWAITING_APPROVAL")),
                        },
                    )
                    return

                if parsed.path == "/api/state":
                    snap = collect_cockpit_snapshot(cockpit.db, cockpit.ai_hub, privacy=privacy)
                    self._send_json(
                        200,
                        {
                            "tasks": cockpit.db.list_tasks(limit=50),
                            "pools": snap["pools"],
                            "advisor": snap["advisor"],
                            "routing": snap.get("routing"),
                            "bridges": snap["bridges"],
                            "lens": snap["lens"],
                            "capabilities": snap.get("capabilities"),
                            "repos": list(resolve_repo_map(cockpit.ai_hub).values()),
                            "events": cockpit.db.recent_events(20),
                        },
                    )
                    return

                if parsed.path == "/api/update-status":
                    force_upd = qs.get("force", [""])[0] == "1"
                    info = check_for_updates(cockpit.db, load_secrets(), force=force_upd)
                    self._send_json(200, info)
                    return

                if parsed.path == "/api/github-star":
                    info = check_github_starred(load_secrets())
                    maturity = cockpit.db.get_usage_maturity()
                    if info.get("starred") is None and maturity["starred_recorded"]:
                        info["starred"] = True
                    info["maturity"] = maturity
                    self._send_json(200, info)
                    return

                if parsed.path.startswith("/assets/lg/"):
                    fname = parsed.path[len("/assets/lg/") :]
                    if _SAFE_ASSET_RE.match(fname):
                        target = (LG_STATIC_DIR / fname).resolve()
                        if target.parent == LG_STATIC_DIR.resolve() and target.is_file():
                            raw = target.read_bytes()
                            ctype = "text/css; charset=utf-8" if fname.endswith(".css") else "application/javascript; charset=utf-8"
                            self.send_response(200)
                            self.send_header("Content-Type", ctype)
                            self.send_header("Content-Length", str(len(raw)))
                            self.send_header("Cache-Control", "public, max-age=3600")
                            self.end_headers()
                            self.wfile.write(raw)
                            return
                    self._send_json(404, {"error": "asset_not_found"})
                    return

                if parsed.path == "/":
                    msg = qs.get("msg", [""])[0]
                    ok_flag = qs.get("ok", [""])[0]
                    self._send_html(200, cockpit.render_html(msg=msg, ok_flag=ok_flag, privacy=privacy, lang=lang))
                    return

                self._send_json(404, {"error": "not_found"})

            def do_POST(self) -> None:
                ctype = self.headers.get("Content-Type", "")
                is_json = "application/json" in ctype

                if not self._is_same_origin():
                    if is_json:
                        self._send_json(403, {"ok": False, "error": "forbidden_origin"})
                    else:
                        self._redirect("/?ok=0&msg=" + urllib.parse.quote("非法请求来源"))
                    return

                try:
                    raw_body = self._read_body()
                except _BodyTooLargeError:
                    self._send_json(413, {"ok": False, "error": "payload_too_large"})
                    return
                except _BadBodyError as exc:
                    self._send_json(400, {"ok": False, "error": str(exc)})
                    return
                if is_json:
                    try:
                        form = json.loads(raw_body)
                    except json.JSONDecodeError:
                        self._send_json(400, {"ok": False, "error": "invalid_json"})
                        return
                else:
                    parsed_qs = urllib.parse.parse_qs(raw_body, keep_blank_values=True)
                    form = {k: v[0] for k, v in parsed_qs.items()}

                def _home_redirect_url(ok_val: str, msg_val: str) -> str:
                    params: list[tuple[str, str]] = [("ok", ok_val), ("msg", msg_val)]
                    lang_val = str(form.get("lang") or "").strip().lower()
                    priv_val = str(form.get("privacy") or "").strip()
                    if not lang_val or not priv_val:
                        ref = self.headers.get("Referer", "")
                        if ref:
                            ref_qs = urllib.parse.parse_qs(urllib.parse.urlparse(ref).query)
                            if not lang_val and ref_qs.get("lang", [""])[0].lower() in ("zh", "en"):
                                lang_val = ref_qs["lang"][0].lower()
                            if not priv_val and ref_qs.get("privacy", [""])[0] in ("0", "1"):
                                priv_val = ref_qs["privacy"][0]
                    if lang_val in ("zh", "en"):
                        params.append(("lang", lang_val))
                    if priv_val in ("0", "1"):
                        params.append(("privacy", priv_val))
                    return "/?" + urllib.parse.urlencode(params)

                expected_csrf = cockpit.db.get_or_create_csrf_token()
                if form.get("csrf") != expected_csrf:
                    if is_json:
                        self._send_json(403, {"ok": False, "error": "invalid_csrf"})
                    else:
                        self._redirect(_home_redirect_url("0", "页面会话已刷新，请重试"))
                    return

                parsed = urllib.parse.urlparse(self.path)
                if parsed.path in (
                    "/api/refresh-telemetry",
                    "/api/wakeup",
                    "/api/sync-gcp-credits",
                    "/api/settings",
                    "/api/approve",
                    "/api/revise",
                    "/api/dispatch-task",
                    "/api/archive-task",
                    "/api/unarchive-task",
                    "/api/set-task-zone",
                    "/api/toggle-turbo",
                    "/api/create-task",
                    "/api/self-update",
                ):
                    cockpit.db.increment_meta_int("cockpit_user_ops")

                if parsed.path == "/v1/tasks/enqueue":
                    res = cockpit.workshop.enqueue_task(
                        title=str(form.get("title") or ""),
                        prompt=str(form.get("prompt") or ""),
                        project=str(form.get("project") or ""),
                        repo_path=str(form.get("repo_path") or ""),
                        worker_type=str(form.get("worker_type") or "auto"),
                        model=str(form.get("model") or "auto"),
                        auto_start=bool(form.get("auto_start", True)),
                    )
                    self._send_json(200 if res.get("ok") else 400, res)
                    return

                if parsed.path == "/v1/tasks/dispatch":
                    ok_d, msg_d = cockpit.workshop.dispatch_task(
                        str(form.get("task_id") or "").strip(),
                        model=str(form.get("model") or "auto"),
                    )
                    self._send_json(200 if ok_d else 400, {"ok": ok_d, "message": msg_d})
                    return

                if parsed.path == "/v1/tasks/merge":
                    tid_m = str(form.get("task_id") or "").strip()
                    ok_m, msg_m = approve_task(cockpit.db, cockpit.ai_hub, tid_m)
                    if ok_m:
                        cockpit.bus.publish("tasks_updated", {"task_id": tid_m, "status": "MERGED"})
                    self._send_json(200 if ok_m else 400, {"ok": ok_m, "message": msg_m})
                    return

                if parsed.path == "/v1/tasks/discard":
                    ok_dc, msg_dc = cockpit.workshop.discard_task(str(form.get("task_id") or "").strip())
                    self._send_json(200 if ok_dc else 400, {"ok": ok_dc, "message": msg_dc})
                    return

                if parsed.path == "/v1/actions/refresh":
                    invalidate_telemetry_cache()
                    cockpit.bus.refresh_now(async_run=True)
                    self._send_json(200, {"ok": True, "message": "已触发全池异步刷新"})
                    return

                if parsed.path == "/v1/actions/wakeup":
                    ok_w, msg_w = run_wakeup_trigger()
                    if ok_w:
                        cockpit.bus.refresh_now(names=("antigravity",), async_run=True)
                    self._send_json(200 if ok_w else 400, {"ok": ok_w, "message": msg_w})
                    return

                if parsed.path == "/v1/actions/sync-gcp":
                    ok_g, msg_g, parsed_g = sync_gcp_credits_live(cockpit.db)
                    if ok_g:
                        cockpit.bus.refresh_now(names=("paid_api",), async_run=True)
                    self._send_json(200 if ok_g else 400, {"ok": ok_g, "message": msg_g, "data": parsed_g})
                    return

                if parsed.path == "/v1/actions/vertex-test":
                    t0 = time.monotonic()
                    res_v = vertex_generate_content(
                        "Reply with exactly: OK",
                        secrets=load_secrets(),
                        timeout=20.0,
                    )
                    ms = int((time.monotonic() - t0) * 1000)
                    if res_v.get("ok"):
                        msg_v = (
                            f"Vertex AI 实测成功 ({res_v.get('model')} / {ms}ms / "
                            f"{res_v.get('prompt_tokens', 0)}+{res_v.get('output_tokens', 0)} tok)"
                        )
                        self._send_json(200, {"ok": True, "message": msg_v, "data": res_v})
                    else:
                        self._send_json(400, {"ok": False, "message": str(res_v.get("error") or "Vertex AI 测试失败")})
                    return

                if parsed.path == "/v1/settings":
                    ok_s, msg_s = cockpit.apply_settings_form(form)
                    if ok_s:
                        cockpit.bus.refresh_now(async_run=True)
                    self._send_json(200 if ok_s else 400, {"ok": ok_s, "message": msg_s})
                    return

                if parsed.path == "/api/refresh-telemetry":
                    invalidate_telemetry_cache()
                    collect_cockpit_snapshot(cockpit.db, cockpit.ai_hub, force=True)
                    if is_json:
                        self._send_json(200, {"ok": True, "message": "实时探针已刷新"})
                    else:
                        self._redirect(_home_redirect_url("1", "实时探针已刷新（已同步全部算力池与开源轮子状态）"))
                    return

                if parsed.path == "/api/notify-test":
                    ok, msg = send_test_message(load_secrets())
                    if is_json:
                        self._send_json(200 if ok else 400, {"ok": ok, "message": msg})
                    else:
                        self._redirect(_home_redirect_url("1" if ok else "0", msg))
                    return

                if parsed.path == "/api/sync-gcp-credits":
                    ok, msg, parsed_gcp = sync_gcp_credits_live(cockpit.db)
                    if ok:
                        collect_cockpit_snapshot(cockpit.db, cockpit.ai_hub, force=True)
                    if is_json:
                        self._send_json(200 if ok else 400, {"ok": ok, "message": msg, "data": parsed_gcp})
                    else:
                        self._redirect(_home_redirect_url("1" if ok else "0", msg))
                    return

                if parsed.path == "/api/wakeup":
                    ok, msg = run_wakeup_trigger()
                    invalidate_telemetry_cache()
                    collect_cockpit_snapshot(cockpit.db, cockpit.ai_hub, force=True)
                    if is_json:
                        self._send_json(200 if ok else 400, {"ok": ok, "message": msg})
                    else:
                        self._redirect(_home_redirect_url("1" if ok else "0", msg))
                    return

                if parsed.path == "/api/settings":
                    ok, msg = cockpit.apply_settings_form(form)
                    if is_json:
                        self._send_json(200 if ok else 400, {"ok": ok, "message": msg})
                    else:
                        self._redirect(_home_redirect_url("1" if ok else "0", msg))
                    return

                if parsed.path == "/api/self-update":
                    ok, msg, upd_meta = perform_self_update(cockpit.db, load_secrets(), schedule_restart=True)
                    if is_json:
                        self._send_json(200 if ok else 400, {"ok": ok, "message": msg, **upd_meta})
                    else:
                        self._redirect(_home_redirect_url("1" if ok else "0", msg))
                    return

                if parsed.path == "/api/github-star":
                    ok, msg, star_data = star_github_repo(load_secrets())
                    if ok:
                        cockpit.db.set_meta("github_repo_starred", "1")
                        cockpit.db.set_meta("github_star_dismissed", "1")
                        cockpit.db.add_event("cockpit", "GITHUB_STARRED", msg)
                    if is_json:
                        self._send_json(200, {"ok": ok, "message": msg, **star_data})
                    elif ok:
                        self._redirect(_home_redirect_url("1", msg))
                    else:
                        self._redirect(str(star_data.get("fallback_url") or GITHUB_REPO_URL), code=303)
                    return

                if parsed.path == "/api/github-star-dismiss":
                    cockpit.db.set_meta("github_star_dismissed", "1")
                    if is_json:
                        self._send_json(200, {"ok": True})
                    else:
                        self._redirect("/")
                    return

                task_id = str(form.get("task_id", "")).strip()
                if parsed.path == "/api/create-task":
                    import hashlib
                    from .triage import triage_task

                    repo_map = resolve_repo_map(cockpit.ai_hub)
                    proj = str(form.get("project", "")).strip()
                    title = str(form.get("title", "")).strip()
                    body_txt = str(form.get("body", "")).strip()
                    executor = str(form.get("executor", "antigravity")).strip().lower()
                    req_zone = str(form.get("zone", "")).strip().upper()
                    if req_zone not in ("GREEN", "YELLOW", "RED"):
                        req_zone = ""
                    if not title:
                        ok_c, msg_c = False, "请先输入任务标题或需求"
                    elif executor in ("auto", "gemini_desktop", "vertex_audit", "colab_gpu") or proj == "local":
                        local_repo = str((repo_map.get(proj) or {}).get("local_path") or "")
                        turbo_on = cockpit.db.get_meta("turbo_low_risk_enabled", "0") == "1"
                        res_w = cockpit.workshop.enqueue_task(
                            title=title,
                            prompt=body_txt or title,
                            project=proj or "local",
                            repo_path=local_repo,
                            worker_type=executor,
                            zone=req_zone,
                            auto_start=False,
                        )
                        tk_w = res_w.get("task") or {}
                        if res_w.get("ok") and turbo_on and str(tk_w.get("zone") or "") == "GREEN" and str(tk_w.get("status") or "") == "READY":
                            ok_d, msg_d = cockpit.workshop.dispatch_task(str(tk_w.get("task_id") or ""))
                            ok_c, msg_c = ok_d, msg_d
                        else:
                            ok_c = bool(res_w.get("ok"))
                            msg_c = str(res_w.get("message") or ("已入队待执行" if ok_c else "入队失败"))
                    elif proj not in repo_map:
                        ok_c, msg_c = False, f"未登记的项目: {proj}"
                    else:
                        bjt_now = datetime.now(timezone(timedelta(hours=8)))
                        bjt_today = bjt_now.strftime("%Y-%m-%d")
                        entry_title = title.splitlines()[0].strip()[:80]
                        entry_body = body_txt or title
                        exec_prefix = "[executor: gemini-research]\n" if executor == "gemini-research" else ""
                        raw_md = f"## [{bjt_today}] {entry_title}\n{exec_prefix}{entry_body}"
                        sha = hashlib.sha256(f"{proj}\n{raw_md}".encode("utf-8")).hexdigest()
                        new_tid = f"{proj}-{bjt_now.strftime('%Y%m%d')}-{sha[:8]}"

                        # 1. Local SQLite is the authoritative source of truth (immune to cloud FileProvider locks)
                        runtime_sec = load_secrets()
                        triage = triage_task(cockpit.db, proj, entry_title, raw_md, "", runtime_sec)
                        zone = req_zone or str(triage.get("zone") or "YELLOW")
                        init_status = "BLOCKED_RED_ZONE" if zone == "RED" else "READY"
                        inbox_path = cockpit.ai_hub / proj / "INBOX.md"
                        task_rec = {
                            "task_id": new_tid,
                            "project": proj,
                            "project_repo_path": str(repo_map[proj].get("local_path") or ""),
                            "title": entry_title,
                            "source_file": str(inbox_path),
                            "content_sha256": sha,
                            "raw_markdown": raw_md,
                            "pool": str(triage.get("pool") or "agy_core"),
                            "zone": zone,
                            "status": init_status,
                            "cost_summary": f"{triage.get('mode', 'rules')} · cockpit_direct",
                            "triage_json": json.dumps(triage, ensure_ascii=False),
                        }
                        cockpit.db.upsert_task(task_rec)
                        cockpit.db.add_event(new_tid, "INGESTED", f"status={init_status} (cockpit_direct)")

                        # 2. Best-effort non-blocking mirror to Google Drive INBOX.md (never fails the request)
                        try:
                            inbox_path.parent.mkdir(parents=True, exist_ok=True)
                            existing = inbox_path.read_text(encoding="utf-8") if inbox_path.exists() else f"# {proj} INBOX\n"
                            if raw_md not in existing:
                                inbox_path.write_text(existing.rstrip("\n") + "\n\n" + raw_md + "\n", encoding="utf-8")
                        except OSError:
                            pass

                        # 3. Auto-dispatch immediately if low-risk GREEN & Low-Risk Auto-Dispatch is ON
                        dispatched_note = ""
                        if init_status == "READY" and zone == "GREEN" and cockpit.db.get_meta("turbo_low_risk_enabled", "0") == "1":
                            ok_d, _msg_d, meta_d = dispatch_task_to_antigravity(task_rec, cockpit.ai_hub, model="flash")
                            if ok_d:
                                cid_d = str(meta_d.get("conversation_id") or "")
                                cockpit.db.update_task_fields(
                                    new_tid,
                                    status="RUNNING",
                                    cost_summary=f"turbo:flash:{cid_d[:8]}" if cid_d else "turbo:flash",
                                )
                                cockpit.db.add_event(new_tid, "DISPATCHED", f"model=flash conversation_id={cid_d}")
                                dispatched_note = "，已自动派发执行"
                        ok_c, msg_c = True, f"已创建任务「{entry_title}」{dispatched_note}"
                    if is_json:
                        self._send_json(200 if ok_c else 400, {"ok": ok_c, "message": msg_c})
                    else:
                        self._redirect(_home_redirect_url("1" if ok_c else "0", msg_c))
                    return

                if parsed.path == "/api/reveal-delivery":
                    proj_r = str(form.get("project") or "").strip()
                    fname_r = str(form.get("filename") or "").strip()
                    ok_r, msg_r = False, "仅 macOS 支持在 Finder 中打开"
                    if not (proj_r and fname_r and _SAFE_DELIVERY_SEG_RE.match(proj_r) and _SAFE_DELIVERY_SEG_RE.match(fname_r) and ".." not in proj_r and ".." not in fname_r):
                        ok_r, msg_r = False, "非法文件路径"
                    elif sys.platform == "darwin":
                        target_r: Path | None = None
                        local_root = cockpit.workshop.deliveries_dir.resolve()
                        local_cand = (local_root / fname_r).resolve()
                        if local_cand.parent == local_root and local_cand.is_file():
                            target_r = local_cand
                        else:
                            try:
                                c_root = (cockpit.ai_hub / proj_r / "04_DELIVERY").resolve()
                                c_cand = (c_root / fname_r).resolve()
                                if c_cand.parent == c_root and c_cand.is_file():
                                    target_r = c_cand
                            except OSError:
                                target_r = None
                        if target_r is None:
                            ok_r, msg_r = False, f"未找到产物文件: {fname_r}"
                        else:
                            try:
                                subprocess.run(["open", "-R", str(target_r)], capture_output=True, timeout=4.0, check=False)
                                ok_r, msg_r = True, f"已在 Finder 中定位: {fname_r}"
                            except (subprocess.SubprocessError, OSError) as exc:
                                ok_r, msg_r = False, f"打开 Finder 失败: {exc}"
                    if is_json:
                        self._send_json(200 if ok_r else 400, {"ok": ok_r, "message": msg_r})
                    else:
                        self._redirect(_home_redirect_url("1" if ok_r else "0", msg_r))
                    return

                if parsed.path == "/api/focus-antigravity":
                    ok_f, msg_f = False, "仅 macOS 支持一键唤起 Antigravity 窗口"
                    if sys.platform == "darwin":
                        try:
                            subprocess.run(["open", "-a", "Antigravity"], capture_output=True, timeout=3.0, check=False)
                            ok_f, msg_f = True, "已将 Antigravity 窗口拉到前台，请在侧边栏确认权限"
                        except (subprocess.SubprocessError, OSError) as exc:
                            ok_f, msg_f = False, f"唤起 Antigravity 失败: {exc}"
                    if is_json:
                        self._send_json(200 if ok_f else 400, {"ok": ok_f, "message": msg_f})
                    else:
                        self._redirect(_home_redirect_url("1" if ok_f else "0", msg_f))
                    return

                if parsed.path == "/api/toggle-turbo":
                    cur = cockpit.db.get_meta("turbo_low_risk_enabled", "0") == "1"
                    raw_en = str(form.get("enabled", "")).strip().lower()
                    nxt = (raw_en in ("1", "true", "on")) if raw_en else (not cur)
                    cockpit.db.set_meta("turbo_low_risk_enabled", "1" if nxt else "0")
                    msg = "已开启低危自动派单" if nxt else "已关闭低危自动派单"
                    if is_json:
                        self._send_json(200, {"ok": True, "enabled": nxt, "message": msg})
                    else:
                        self._redirect(_home_redirect_url("1", msg))
                    return

                if parsed.path == "/api/set-task-zone":
                    new_zone = str(form.get("zone", "")).strip().upper()
                    task = cockpit.db.get_task(task_id)
                    if task is None:
                        ok, msg = False, f"未找到任务: {task_id}"
                    elif new_zone not in ("GREEN", "YELLOW", "RED"):
                        ok, msg = False, f"无效危险级: {new_zone}"
                    else:
                        cur_st = str(task.get("status") or "")
                        next_st = cur_st
                        if new_zone == "RED" and cur_st == "READY":
                            next_st = "BLOCKED_RED_ZONE"
                        elif new_zone in ("GREEN", "YELLOW") and cur_st == "BLOCKED_RED_ZONE":
                            next_st = "READY"
                        cockpit.db.update_task_fields(task_id, zone=new_zone, status=next_st)
                        cockpit.db.add_event(task_id, "ZONE_CHANGED", f"zone={new_zone} status={next_st}")
                        render_approval_center(cockpit.db, cockpit.ai_hub, load_secrets())
                        z_lbl = {"GREEN": "低危 (自动派单)", "YELLOW": "中危", "RED": "高危 (需前置审批)"}[new_zone]
                        ok, msg = True, f"危险级已调整为 {z_lbl}"
                    if is_json:
                        self._send_json(200 if ok else 400, {"ok": ok, "message": msg})
                    else:
                        self._redirect(_home_redirect_url("1" if ok else "0", msg))
                    return

                if parsed.path == "/api/dispatch-task":
                    task = cockpit.db.get_task(task_id)
                    approve_red = str(form.get("approve_red", "")).strip() == "1"
                    allowed_states = ("READY", "REVISION_REQUESTED", "FAILED", "BLOCKED_RED_ZONE") if approve_red else ("READY", "REVISION_REQUESTED", "FAILED")
                    if task is None:
                        ok, msg = False, f"未找到任务: {task_id}"
                        extra_meta: dict[str, Any] = {}
                    elif str(task.get("status") or "") not in allowed_states:
                        ok, msg = False, f"当前状态 ({task.get('status')}) 不可重复派发"
                        extra_meta = {}
                    elif str(task.get("worker_type") or "antigravity").strip().lower() in ("gemini_desktop", "vertex_audit", "colab_gpu"):
                        ok, msg = cockpit.workshop.dispatch_task(task_id, model=str(form.get("model") or "auto"))
                        extra_meta = {"worker_type": str(task.get("worker_type") or "")}
                    else:
                        req_model = str(form.get("model") or "auto").strip().lower()
                        routing_ctx = None
                        if req_model == "auto":
                            try:
                                routing_ctx = collect_cockpit_snapshot(cockpit.db, cockpit.ai_hub).get("routing")
                            except Exception:  # noqa: BLE001
                                routing_ctx = None
                        ok, msg, extra_meta = dispatch_task_to_antigravity(
                            task,
                            cockpit.ai_hub,
                            model=req_model,
                            routing=routing_ctx,
                        )
                        if ok:
                            conv_id = str(extra_meta.get("conversation_id") or "")
                            use_m = str(extra_meta.get("model") or req_model)
                            cockpit.db.update_task_fields(
                                task_id,
                                status="RUNNING",
                                conversation_id=conv_id,
                                cost_summary=f"dispatched:{use_m}:{conv_id[:8]}" if conv_id else f"dispatched:{use_m}",
                            )
                            cockpit.db.add_event(task_id, "DISPATCHED", f"model={use_m} conversation_id={conv_id}")
                            render_approval_center(cockpit.db, cockpit.ai_hub, load_secrets())
                    if is_json:
                        self._send_json(200 if ok else 400, {"ok": ok, "message": msg, **extra_meta})
                    else:
                        self._redirect(_home_redirect_url("1" if ok else "0", msg))
                    return

                if parsed.path == "/api/archive-task":
                    task = cockpit.db.get_task(task_id)
                    if task is None:
                        ok, msg = False, f"未找到任务: {task_id}"
                    else:
                        cockpit.db.update_task_fields(task_id, status="ARCHIVED")
                        cockpit.db.add_event(task_id, "ARCHIVED", "archived via cockpit")
                        render_approval_center(cockpit.db, cockpit.ai_hub, load_secrets())
                        ok, msg = True, f"任务已归档 ({task_id})"
                    if is_json:
                        self._send_json(200 if ok else 404, {"ok": ok, "message": msg})
                    else:
                        self._redirect(_home_redirect_url("1" if ok else "0", msg))
                    return

                if parsed.path == "/api/unarchive-task":
                    task = cockpit.db.get_task(task_id)
                    if task is None:
                        ok, msg = False, f"未找到任务: {task_id}"
                    else:
                        cockpit.db.update_task_fields(task_id, status="READY")
                        cockpit.db.add_event(task_id, "UNARCHIVED", "restored via cockpit")
                        render_approval_center(cockpit.db, cockpit.ai_hub, load_secrets())
                        ok, msg = True, f"已取消归档并恢复为 READY ({task_id})"
                    if is_json:
                        self._send_json(200 if ok else 404, {"ok": ok, "message": msg})
                    else:
                        self._redirect(_home_redirect_url("1" if ok else "0", msg))
                    return

                if parsed.path == "/api/approve":
                    ok, msg = approve_task(cockpit.db, cockpit.ai_hub, task_id)
                elif parsed.path == "/api/revise":
                    ok, msg = request_revision(cockpit.db, task_id, str(form.get("note", "")))
                else:
                    self._send_json(404, {"ok": False, "error": "not_found"})
                    return

                render_approval_center(cockpit.db, cockpit.ai_hub, load_secrets())
                if is_json:
                    self._send_json(200 if ok else 400, {"ok": ok, "message": msg})
                else:
                    self._redirect(_home_redirect_url("1" if ok else "0", msg))

        return Handler

    def apply_settings_form(self, form: dict[str, Any]) -> tuple[bool, str]:
        """Validate and persist calibration/config edits safely into secrets.env."""
        patch: dict[str, str] = {}
        for key in NUMERIC_SETTINGS:
            if key not in form:
                continue
            raw_val = str(form.get(key) or "").strip()
            if not raw_val:
                patch[key] = ""
                continue
            try:
                num = float(raw_val)
                if num < 0:
                    return False, f"{key} 不能为负数"
                patch[key] = f"{num:g}"
            except ValueError:
                return False, f"{key} 必须是合法数字"

        for key in TEXT_SETTINGS:
            if key in form:
                patch[key] = str(form.get(key) or "").strip()

        for key in SECRET_SETTINGS:
            raw_secret = str(form.get(key) or "").strip()
            if raw_secret:
                patch[key] = raw_secret

        save_settings_patch(patch)
        updated = load_secrets()
        self.db.sync_pool_budget("paid_gemini_api", updated.paid_api_monthly_usd)
        self.db.sync_pool_budget("colab_cu", updated.colab_monthly_cu)
        self.db.sync_pool_budget("flow_credits", updated.flow_monthly_credits)
        invalidate_telemetry_cache()
        collect_cockpit_snapshot(self.db, self.ai_hub, force=True)
        return True, f"配置已保存并热生效（本月 API 赠金总额: ${updated.paid_api_monthly_usd:g}，外部已用校准: ${updated.paid_api_external_used_usd:g}）"

    def render_html(
        self,
        msg: str = "",
        ok_flag: str = "",
        privacy: bool | None = None,
        lang: str | None = None,
    ) -> str:
        runtime = load_secrets()
        use_privacy = runtime.fleet_privacy_mode if privacy is None else privacy
        use_lang = runtime.ui_lang if lang is None else lang
        csrf_token = self.db.get_or_create_csrf_token()
        awaiting = self.db.list_tasks(status="AWAITING_APPROVAL", limit=20)
        others = [t for t in self.db.list_tasks(limit=30) if t["status"] != "AWAITING_APPROVAL"]
        snap = collect_cockpit_snapshot(self.db, self.ai_hub, privacy=use_privacy)
        repos = list(resolve_repo_map(self.ai_hub).values())
        delivery_files: dict[str, list[str]] = {}
        try:
            for proj_dir in self.ai_hub.iterdir():
                if not proj_dir.is_dir() or proj_dir.name.startswith("_"):
                    continue
                ddir = proj_dir / "04_DELIVERY"
                if ddir.is_dir():
                    files = sorted(
                        (f for f in ddir.iterdir() if f.is_file() and f.suffix.lower() in _DELIVERY_MIMES and _SAFE_DELIVERY_SEG_RE.match(f.name)),
                        key=lambda p: p.stat().st_mtime,
                        reverse=True,
                    )
                    if files:
                        delivery_files[proj_dir.name] = [f.name for f in files[:5]]
        except OSError:
            pass
        turbo_enabled = self.db.get_meta("turbo_low_risk_enabled", "0") == "1"
        task_deliveries: dict[str, str] = {}
        ev_cache: list[dict[str, Any]] | None = None
        for tk in others:
            tid = str(tk.get("task_id") or "")
            proj = str(tk.get("project") or "")
            fname = str(tk.get("delivery_filename") or "").strip() or self.db.get_meta(f"task_delivery:{tid}", "")
            if not fname and str(tk.get("status") or "") in ("DONE", "MERGED"):
                if ev_cache is None:
                    ev_cache = self.db.recent_events(limit=80)
                for ev in ev_cache:
                    if ev.get("task_id") == tid and ev.get("event_type") == "DISPATCHED":
                        detail = str(ev.get("detail") or "")
                        if "conversation_id=" in detail:
                            cid = detail.split("conversation_id=", 1)[1].split()[0].strip()
                            fname = extract_delivery_filename_from_transcript(cid)
                            if fname:
                                self.db.set_meta(f"task_delivery:{tid}", fname)
                            break
            if fname:
                if (self.workshop.deliveries_dir / fname).is_file():
                    task_deliveries[tid] = fname
                else:
                    try:
                        if (self.ai_hub / proj / "04_DELIVERY" / fname).is_file():
                            task_deliveries[tid] = fname
                    except OSError:
                        pass
        return render_cockpit_page(
            runtime=runtime,
            csrf_token=csrf_token,
            awaiting=awaiting,
            others=others,
            pools=snap["pools"],
            advisor=snap["advisor"],
            routing=snap.get("routing"),
            lens=snap.get("lens"),
            powertools=snap.get("powertools"),
            bridges=snap["bridges"],
            capabilities=snap.get("capabilities"),
            repos=repos,
            delivery_files=delivery_files,
            task_deliveries=task_deliveries,
            turbo_enabled=turbo_enabled,
            msg=msg,
            ok_flag=ok_flag,
            privacy=use_privacy,
            lang=use_lang,
        )
