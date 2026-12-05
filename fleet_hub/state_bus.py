"""Independent-cadence background telemetry bus with <1ms memory reads and SSE fan-out."""

from __future__ import annotations

import json
import queue
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .agy_quota_probe import probe_antigravity_quotas
from .bridges import collect_bridge_statuses
from .burn_advisor import build_burn_recommendations, compute_routing_verdict
from .config import load_secrets, resolve_tool_bin
from .db import FleetDB, now_iso
from .telemetry import (
    GCP_CREDITS_PROBE,
    _playwright_python,
    _probe_ai_studio,
    _probe_colab,
    _probe_flow_genie,
    _probe_paid_api,
    _probe_storage,
)
from .vertex_client import probe_vertex_adc_ready


@dataclass
class _CollectorSlot:
    name: str
    interval_sec: float
    fn: Callable[[], Any]
    last_run: float = 0.0
    last_ok: float = 0.0
    last_error: str = ""
    lock: threading.Lock = field(default_factory=threading.Lock)


class TelemetryBus:
    """Runs each external probe on its own physical cadence and serves O(1) snapshots + SSE."""

    def __init__(self, db: FleetDB, ai_hub: Path) -> None:
        self.db = db
        self.ai_hub = ai_hub
        self._state_lock = threading.Lock()
        self._sub_lock = threading.Lock()
        self._subscribers: set[queue.Queue[str]] = set()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

        self._agy_cards: list[dict[str, Any]] = []
        self._agy_meta: dict[str, Any] = {}
        self._colab_card: dict[str, Any] | None = None
        self._flow_card: dict[str, Any] | None = None
        self._storage_card: dict[str, Any] | None = None
        self._ai_studio_card: dict[str, Any] | None = None
        self._paid_api_card: dict[str, Any] | None = None
        self._bridges: list[dict[str, Any]] = []
        self._vertex_status: dict[str, Any] = {}
        self._updated_at: str = ""

        self._slots: dict[str, _CollectorSlot] = {
            "antigravity": _CollectorSlot("antigravity", 30.0, self._collect_antigravity),
            "storage": _CollectorSlot("storage", 60.0, self._collect_storage),
            "ai_studio": _CollectorSlot("ai_studio", 60.0, self._collect_ai_studio),
            "paid_api": _CollectorSlot("paid_api", 60.0, self._collect_paid_api),
            "vertex": _CollectorSlot("vertex", 120.0, self._collect_vertex),
            "bridges": _CollectorSlot("bridges", 90.0, self._collect_bridges),
            "colab": _CollectorSlot("colab", 300.0, self._collect_colab),
            "flow": _CollectorSlot("flow", 300.0, self._collect_flow),
        }

    def _collect_antigravity(self) -> None:
        sec = load_secrets()
        cards, meta = probe_antigravity_quotas(self.db, privacy=sec.fleet_privacy_mode)
        with self._state_lock:
            self._agy_cards = cards
            self._agy_meta = meta or {}
            self._updated_at = now_iso()

    def _collect_storage(self) -> None:
        sec = load_secrets()
        card = _probe_storage(self.db, privacy=sec.fleet_privacy_mode)
        with self._state_lock:
            self._storage_card = card
            self._updated_at = now_iso()

    def _collect_ai_studio(self) -> None:
        card = _probe_ai_studio(self.ai_hub)
        with self._state_lock:
            self._ai_studio_card = card
            self._updated_at = now_iso()

    def _collect_paid_api(self) -> None:
        card = _probe_paid_api(self.db)
        with self._state_lock:
            self._paid_api_card = card
            self._updated_at = now_iso()

    def _collect_vertex(self) -> None:
        status = probe_vertex_adc_ready(load_secrets())
        with self._state_lock:
            self._vertex_status = status
            self._updated_at = now_iso()

    def _collect_bridges(self) -> None:
        bridges = collect_bridge_statuses(load_secrets(), force=True)
        with self._state_lock:
            self._bridges = bridges
            self._updated_at = now_iso()

    def _collect_colab(self) -> None:
        card = _probe_colab(self.db)
        with self._state_lock:
            self._colab_card = card
            self._updated_at = now_iso()

    def _collect_flow(self) -> None:
        sec = load_secrets()
        card = _probe_flow_genie(self.db, privacy=sec.fleet_privacy_mode)
        with self._state_lock:
            self._flow_card = card
            self._updated_at = now_iso()

    def _run_slot(self, slot: _CollectorSlot) -> bool:
        if not slot.lock.acquire(blocking=False):
            return False
        try:
            slot.last_run = time.monotonic()
            slot.fn()
            slot.last_ok = time.monotonic()
            slot.last_error = ""
            return True
        except Exception as exc:  # noqa: BLE001
            slot.last_error = str(exc)[:200]
            return False
        finally:
            slot.lock.release()

    def refresh_now(self, names: tuple[str, ...] | None = None, async_run: bool = False) -> None:
        """Trigger immediate collection of specified slots (or all slots)."""
        targets = [self._slots[n] for n in names if n in self._slots] if names else list(self._slots.values())

        def _exec() -> None:
            changed = False
            threads: list[threading.Thread] = []
            results: list[bool] = []
            res_lock = threading.Lock()

            def _worker(sl: _CollectorSlot) -> None:
                ok = self._run_slot(sl)
                with res_lock:
                    results.append(ok)

            for sl in targets:
                t = threading.Thread(target=_worker, args=(sl,), daemon=True, name=f"bus-{sl.name}")
                threads.append(t)
                t.start()
            for t in threads:
                t.join(timeout=20.0)
            changed = any(results)
            if changed:
                self.publish("state_updated", {"updated_at": self._updated_at})

        if async_run:
            threading.Thread(target=_exec, daemon=True, name="bus-refresh").start()
        else:
            _exec()

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="telemetry-bus")
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=3.0)

    def _loop(self) -> None:
        # Initial fast warm-up in parallel without blocking daemon startup
        self.refresh_now(async_run=True)
        while not self._stop_event.is_set():
            now = time.monotonic()
            for slot in self._slots.values():
                if (now - slot.last_run) >= slot.interval_sec:
                    threading.Thread(
                        target=self._run_slot_and_notify,
                        args=(slot,),
                        daemon=True,
                        name=f"bus-tick-{slot.name}",
                    ).start()
            self._stop_event.wait(5.0)

    def _run_slot_and_notify(self, slot: _CollectorSlot) -> None:
        if self._run_slot(slot):
            self.publish("pool_updated", {"pool": slot.name, "updated_at": self._updated_at})

    def subscribe(self) -> queue.Queue[str]:
        q: queue.Queue[str] = queue.Queue(maxsize=32)
        with self._sub_lock:
            self._subscribers.add(q)
        return q

    def unsubscribe(self, q: queue.Queue[str]) -> None:
        with self._sub_lock:
            self._subscribers.discard(q)

    def publish(self, event: str, data: dict[str, Any]) -> None:
        frame = f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
        with self._sub_lock:
            dead: list[queue.Queue[str]] = []
            for q in self._subscribers:
                try:
                    q.put_nowait(frame)
                except queue.Full:
                    dead.append(q)
            for q in dead:
                self._subscribers.discard(q)

    def get_snapshot(self, ensure_warm: bool = False) -> dict[str, Any]:
        """Return <1ms in-memory snapshot; optionally trigger non-blocking warm if completely empty."""
        with self._state_lock:
            has_data = bool(self._agy_cards or self._ai_studio_card or self._paid_api_card)
        if not has_data:
            if ensure_warm:
                self.refresh_now(names=("antigravity", "ai_studio", "paid_api", "storage", "vertex"), async_run=False)
            else:
                self.refresh_now(async_run=True)

        secrets = load_secrets()
        with self._state_lock:
            cards: list[dict[str, Any]] = list(self._agy_cards)
            for c in (self._colab_card, self._flow_card, self._storage_card, self._ai_studio_card, self._paid_api_card):
                if c is not None:
                    cards.append(c)
            lens_stats = self._agy_meta.get("lens")
            pt_stats = self._agy_meta.get("powertools")
            bridges = list(self._bridges)
            vertex_status = (
                dict(self._vertex_status)
                if self._vertex_status
                else {
                    "ready": False,
                    "pending": True,
                    "project_id": secrets.vertex_project_id,
                    "location": secrets.vertex_location,
                    "model": secrets.vertex_model,
                }
            )
            updated_at = self._updated_at or now_iso()

        if lens_stats is None:
            cached_lens = self.db.get_meta("telemetry_agy_lens_json", "")
            if cached_lens:
                try:
                    lens_stats = json.loads(cached_lens)
                except json.JSONDecodeError:
                    lens_stats = None
        if pt_stats is None:
            cached_pt = self.db.get_meta("telemetry_agy_powertools_json", "")
            if cached_pt:
                try:
                    pt_stats = json.loads(cached_pt)
                except json.JSONDecodeError:
                    pt_stats = None

        advisor = build_burn_recommendations(cards, lens_stats=lens_stats, secrets=secrets)
        routing = compute_routing_verdict(cards, lens_stats=lens_stats, secrets=secrets)
        capabilities = {
            "wakeup_cli": resolve_tool_bin("antigravity-usage") is not None,
            "gcp_sync_cli": _playwright_python() is not None and GCP_CREDITS_PROBE.exists(),
            "vertex_adc": bool(vertex_status.get("ready")),
            "colab_cli": resolve_tool_bin("colab") is not None,
            "agent_desktop": resolve_tool_bin("agent-desktop") is not None,
        }
        slot_health = {
            name: {
                "interval_sec": sl.interval_sec,
                "ok": not bool(sl.last_error),
                "error": sl.last_error,
            }
            for name, sl in self._slots.items()
        }
        return {
            "updated_at": updated_at,
            "plan_tier": secrets.plan_tier,
            "plan_monthly_usd": secrets.plan_monthly_usd,
            "pools": cards,
            "advisor": advisor,
            "routing": routing,
            "bridges": bridges,
            "lens": lens_stats,
            "powertools": pt_stats,
            "vertex": vertex_status,
            "capabilities": capabilities,
            "collectors": slot_health,
        }
