"""Main 0-token watcher daemon and single-scan orchestrator for fleet-hub."""

from __future__ import annotations

import json
import resource
import signal
import threading
import time
from pathlib import Path
from typing import Any

import subprocess
import sys
from datetime import datetime, timezone
from .agy_quota_probe import (
    dispatch_task_to_antigravity,
    extract_delivery_filename_from_transcript,
    inspect_conversation_progress,
)
from .approval_md import process_markdown_decisions, render_approval_center


def _notify_macos_needs_input(title: str, task_id: str) -> None:
    """Send a single native macOS desktop notification when a dispatched task awaits IDE confirmation."""
    if sys.platform != "darwin":
        return
    safe_title = str(title or task_id).replace("\\", "\\\\").replace('"', '\\"')[:60]
    script = (
        f'display notification "任务「{safe_title}」正在 Antigravity 等待权限确认，请点允许后继续" '
        'with title "Google AI Pro Dashboard" sound name "Glass"'
    )
    try:
        subprocess.run(["osascript", "-e", script], capture_output=True, timeout=2.0, check=False)
    except (subprocess.SubprocessError, OSError):
        pass
from .bridges import run_wakeup_trigger
from .config import detect_ai_hub, load_secrets, resolve_tool_bin
from .db import FleetDB
from .sanitizer import parse_inbox_sections, sanitize_gdoc_pointers, verify_task_assets
from .notifier import notify_awaiting_approval, send_notification
from .telemetry import collect_cockpit_snapshot
from .triage import check_monthly_harvesters, triage_task
from .workshop import harvest_worktree_result
from .worktree import create_isolated_worktree, resolve_repo_map
from .cockpit import CockpitServer

AUTO_WAKEUP_START_HOUR = 7
AUTO_WAKEUP_END_HOUR = 21
AUTO_WAKEUP_COOLDOWN_SEC = 4.5 * 3600


def check_scheduled_wakeup(
    db: FleetDB,
    ai_hub: Path | None = None,
    now: datetime | None = None,
    routing: dict[str, Any] | None = None,
) -> tuple[bool, str]:
    """State-driven 5h wakeup: during 07:00-21:59, poke whenever 5h pool is 100% idle (4.5h cooldown)."""
    cur = now or datetime.now()
    if cur.hour < AUTO_WAKEUP_START_HOUR or cur.hour > AUTO_WAKEUP_END_HOUR:
        return False, "outside_window"
    last_ts = float(db.get_meta("last_auto_wakeup_ts", "0") or 0.0)
    cur_ts = cur.timestamp()
    if last_ts > 0 and (cur_ts - last_ts) < AUTO_WAKEUP_COOLDOWN_SEC:
        return False, "cooldown_active"
    if resolve_tool_bin("antigravity-usage") is None:
        return False, "wakeup_cli_absent"
    r_info = routing
    if r_info is None and ai_hub is not None:
        try:
            r_info = collect_cockpit_snapshot(db, ai_hub).get("routing")
        except Exception:  # noqa: BLE001
            r_info = None
    if isinstance(r_info, dict) and not r_info.get("wakeup_recommended"):
        return False, "pool_already_active"
    ok, msg = run_wakeup_trigger()
    if ok:
        db.set_meta("last_auto_wakeup_ts", str(int(cur_ts)))
        db.add_event("daemon", "AUTO_WAKEUP", f"state_driven {cur.strftime('%H:%M')} {msg}")
    return ok, msg


def sync_dispatched_conversations(db: FleetDB) -> int:
    """Lightweight poll of RUNNING / NEEDS_INPUT tasks so IDE permission popups alert within 8s."""
    active_dispatched = db.list_tasks(status="RUNNING", limit=20) + db.list_tasks(status="NEEDS_INPUT", limit=20)
    if not active_dispatched:
        return 0
    events_cache = db.recent_events(limit=60)
    updated_count = 0
    for rtask in active_dispatched:
        tid = str(rtask.get("task_id") or "")
        cur_st = str(rtask.get("status") or "")
        updated_raw = str(rtask.get("updated_at") or "")
        try:
            age_sec = (datetime.now(timezone.utc) - datetime.fromisoformat(updated_raw.replace("Z", "+00:00"))).total_seconds()
        except ValueError:
            age_sec = 999.0
        if cur_st == "RUNNING" and age_sec < 6.0:
            continue
        conv_id = str(rtask.get("conversation_id") or "").strip()
        if not conv_id:
            for ev in events_cache:
                if ev.get("task_id") == tid and ev.get("event_type") == "DISPATCHED":
                    detail = str(ev.get("detail") or "")
                    if "conversation_id=" in detail:
                        conv_id = detail.split("conversation_id=", 1)[1].split()[0].strip()
                        if conv_id:
                            db.update_task_fields(tid, conversation_id=conv_id)
                        break
        if not conv_id:
            continue
        prog = inspect_conversation_progress(conv_id)
        if prog == "NEEDS_INPUT" and cur_st != "NEEDS_INPUT":
            db.update_task_fields(tid, status="NEEDS_INPUT")
            db.add_event(tid, "NEEDS_INPUT", f"conversation {conv_id[:8]} awaiting user confirmation")
            t_title = str(rtask.get("title") or tid)
            _notify_macos_needs_input(t_title, tid)
            try:
                sec = load_secrets()
                if sec.notify_enabled:
                    send_notification(
                        sec,
                        "Google AI Pro Dashboard 待确认提醒",
                        f"任务「{t_title}」({tid}) 正在 Antigravity 等待权限确认，请点允许后继续。\n驾驶舱: http://127.0.0.1:{sec.fleet_port}/#approval",
                    )
            except Exception:  # noqa: BLE001
                pass
            updated_count += 1
        elif prog == "DONE":
            fname = extract_delivery_filename_from_transcript(conv_id)
            if fname:
                db.set_meta(f"task_delivery:{tid}", fname)
            harvested = harvest_worktree_result(db, rtask)
            if not harvested:
                db.update_task_fields(tid, status="DONE", delivery_filename=fname or "")
            elif fname:
                db.update_task_fields(tid, delivery_filename=fname)
            db.add_event(tid, "COMPLETED", f"conversation {conv_id[:8]} idle" + (f" file={fname}" if fname else ""))
            updated_count += 1
        elif prog == "RUNNING" and cur_st == "NEEDS_INPUT":
            db.update_task_fields(tid, status="RUNNING")
            updated_count += 1
    return updated_count


def scan_once(db: FleetDB, ai_hub: Path) -> dict[str, Any]:
    """Run one deterministic scan across AI-Projects with 0 LLM tokens unless Paid API key is set."""
    secrets = load_secrets()
    repo_map = resolve_repo_map(ai_hub)

    # 1. Process any checkboxes user ticked in _APPROVAL_CENTER.md
    md_actions = process_markdown_decisions(db, ai_hub)

    # 2. Export any .md.gdoc pointer files if gdrive CLI is ready
    gdoc_events = sanitize_gdoc_pointers(ai_hub)
    for ev in gdoc_events:
        db.add_event("sanitizer", "GDOC_CHECK", ev)

    # 3. Scan every linked project's INBOX.md via mtime/sha256
    ingested: list[str] = []
    for proj, meta in repo_map.items():
        ai_dir = ai_hub / proj
        inbox = ai_dir / "INBOX.md"
        if not inbox.exists():
            continue

        items = parse_inbox_sections(proj, inbox)
        context_path = ai_dir / "CONTEXT.md"
        context_md = context_path.read_text(encoding="utf-8", errors="replace") if context_path.exists() else ""

        for item in items:
            existing = db.get_task_by_sha(item.content_sha256)
            if existing is None:
                triage = triage_task(db, proj, item.title, item.raw_markdown, context_md, secrets)
                assets_ok, asset_msg = verify_task_assets(ai_dir, item.raw_markdown, secrets.debounce_sec)
                if triage.get("zone") == "RED":
                    status = "BLOCKED_RED_ZONE"
                elif assets_ok:
                    status = "READY"
                else:
                    status = "WAITING_ASSETS"

                task_record = {
                    "task_id": item.task_id,
                    "project": proj,
                    "project_repo_path": meta["local_path"],
                    "title": item.title,
                    "source_file": item.source_file,
                    "content_sha256": item.content_sha256,
                    "raw_markdown": item.raw_markdown,
                    "pool": triage.get("pool", "agy_core"),
                    "zone": triage.get("zone", "YELLOW"),
                    "status": status,
                    "cost_summary": f"{triage.get('mode', 'rules')} · {asset_msg}",
                    "triage_json": json.dumps(triage, ensure_ascii=False),
                }
                db.upsert_task(task_record)
                db.add_event(item.task_id, "INGESTED", f"status={status} ({asset_msg})")
                ingested.append(item.task_id)

                # Turbo auto-dispatch for low-risk (GREEN) tasks when explicitly enabled
                if status == "READY" and triage.get("zone") == "GREEN" and db.get_meta("turbo_low_risk_enabled", "0") == "1":
                    ok_disp, _msg_disp, meta_disp = dispatch_task_to_antigravity(task_record, ai_hub, model="flash")
                    if ok_disp:
                        cid_disp = str(meta_disp.get("conversation_id") or "")
                        db.update_task_fields(
                            item.task_id,
                            status="RUNNING",
                            conversation_id=cid_disp,
                            cost_summary=f"turbo:flash:{cid_disp[:8]}" if cid_disp else "turbo:flash",
                        )
                        db.add_event(item.task_id, "DISPATCHED", f"model=flash conversation_id={cid_disp}")
            elif existing["status"] == "WAITING_ASSETS":
                assets_ok, asset_msg = verify_task_assets(ai_dir, item.raw_markdown, secrets.debounce_sec)
                if assets_ok:
                    db.update_task_fields(existing["task_id"], status="READY", cost_summary=f"assets_ready · {asset_msg}")
                    db.add_event(existing["task_id"], "ASSETS_READY", asset_msg)

    # 3.5. Sync RUNNING / NEEDS_INPUT dispatched Antigravity conversations & state-driven 5h wakeup
    sync_dispatched_conversations(db)
    check_scheduled_wakeup(db, ai_hub=ai_hub)

    # 4. Check monthly quota harvesters (22nd / 24th)
    harvester_alerts = check_monthly_harvesters(db, secrets)

    # 5. Notify Telegram for any un-notified AWAITING_APPROVAL tasks
    for task in db.list_tasks(status="AWAITING_APPROVAL", limit=20):
        notify_awaiting_approval(db, secrets, task)

    # 6. Render _APPROVAL_CENTER.md cleanly
    render_approval_center(db, ai_hub, secrets)

    return {
        "repos": len(repo_map),
        "ingested": ingested,
        "md_actions": md_actions,
        "harvester_alerts": harvester_alerts,
    }


def register_delivery(
    db: FleetDB,
    ai_hub: Path,
    task_id: str,
    worktree_path: str,
    branch_name: str,
    head_sha: str,
    diff_stat: str,
    verify_output: str,
    cost_summary: str,
    title: str = "",
    project: str = "",
) -> dict[str, Any]:
    """Register a completed isolated worktree delivery into AWAITING_APPROVAL and notify."""
    secrets = load_secrets()
    existing = db.get_task(task_id)
    if existing:
        db.update_task_fields(
            task_id,
            status="AWAITING_APPROVAL",
            zone="YELLOW",
            worktree_path=worktree_path,
            branch_name=branch_name,
            head_sha=head_sha,
            diff_stat=diff_stat,
            verify_output=verify_output,
            cost_summary=cost_summary,
        )
    else:
        repo_map = resolve_repo_map(ai_hub)
        proj = project or "unknown"
        repo_path = repo_map.get(proj, {}).get("local_path", "")
        db.upsert_task(
            {
                "task_id": task_id,
                "project": proj,
                "project_repo_path": repo_path,
                "title": title or task_id,
                "source_file": "manual-register",
                "content_sha256": task_id,
                "raw_markdown": title or task_id,
                "pool": "agy_core",
                "zone": "YELLOW",
                "status": "AWAITING_APPROVAL",
                "worktree_path": worktree_path,
                "branch_name": branch_name,
                "head_sha": head_sha,
                "diff_stat": diff_stat,
                "verify_output": verify_output,
                "cost_summary": cost_summary,
            }
        )

    db.add_event(task_id, "AWAITING_APPROVAL", f"{branch_name} @ {head_sha[:8]}")
    task = db.get_task(task_id)
    assert task is not None
    notify_awaiting_approval(db, secrets, task)
    render_approval_center(db, ai_hub, secrets)
    return task


def run_daemon() -> None:
    """Run continuous 0-token watcher + localhost:7788 telemetry/governance cockpit."""
    try:
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        target = min(hard, 4096) if hard > 0 else 4096
        if soft < target:
            resource.setrlimit(resource.RLIMIT_NOFILE, (target, hard))
    except (ValueError, OSError):
        pass

    ai_hub = detect_ai_hub()
    db = FleetDB()
    secrets = load_secrets()
    stop_event = threading.Event()

    def _stop_handler(_signum: int, _frame: Any) -> None:
        stop_event.set()

    signal.signal(signal.SIGTERM, _stop_handler)
    signal.signal(signal.SIGINT, _stop_handler)

    cockpit = CockpitServer(db, ai_hub, port=secrets.fleet_port)
    cockpit.bus.start()
    http_thread = threading.Thread(target=cockpit.serve_forever, daemon=True, name="fleet-cockpit")
    http_thread.start()

    last_mtimes: dict[str, float] = {}
    last_scan_ts = 0.0
    last_warm_ts = 0.0
    warm_lock = threading.Lock()

    def _bg_warm_cache() -> None:
        if not warm_lock.acquire(blocking=False):
            return
        try:
            collect_cockpit_snapshot(db, ai_hub, force=True)
        except Exception as exc:  # noqa: BLE001
            db.add_event("daemon", "TELEMETRY_WARM_ERROR", str(exc))
        finally:
            warm_lock.release()

    try:
        while not stop_event.is_set():
            runtime = load_secrets()
            now = time.time()

            if runtime.enable_drive_inbox:
                watched_files = [ai_hub / "_APPROVAL_CENTER.md", ai_hub / "_REGISTRY.md", ai_hub / "_GLOBAL_INBOX.md"]
                try:
                    watched_files.extend(ai_hub.glob("*/INBOX.md"))
                except OSError:
                    pass

                changed = False
                for f in watched_files:
                    try:
                        mtime = f.stat().st_mtime
                    except OSError:
                        mtime = -1.0
                    key = str(f)
                    if last_mtimes.get(key) != mtime:
                        last_mtimes[key] = mtime
                        changed = True

                if changed or (now - last_scan_ts >= 60.0):
                    try:
                        scan_once(db, ai_hub)
                    except Exception as exc:  # noqa: BLE001
                        db.add_event("daemon", "SCAN_ERROR", str(exc))
                    last_scan_ts = now
                else:
                    try:
                        sync_dispatched_conversations(db)
                    except Exception as exc:  # noqa: BLE001
                        db.add_event("daemon", "SYNC_ERROR", str(exc))
            else:
                try:
                    if sync_dispatched_conversations(db) > 0:
                        cockpit.bus.publish("tasks_updated", {})
                except Exception as exc:  # noqa: BLE001
                    db.add_event("daemon", "SYNC_ERROR", str(exc))
                if now - last_scan_ts >= 60.0:
                    try:
                        check_scheduled_wakeup(db, ai_hub=ai_hub)
                    except Exception as exc:  # noqa: BLE001
                        db.add_event("daemon", "WAKEUP_CHECK_ERROR", str(exc))
                    last_scan_ts = now

            if now - last_warm_ts >= 150.0:
                last_warm_ts = now
                threading.Thread(target=_bg_warm_cache, daemon=True, name="fleet-warm").start()

            stop_event.wait(float(runtime.scan_interval_sec))
    finally:
        cockpit.bus.stop()
        cockpit.shutdown()
