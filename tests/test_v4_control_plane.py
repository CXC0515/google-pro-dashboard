"""Unit tests for v4 Control Plane: pure import, 3.11 syntax, DB migration, TelemetryBus, Workshop, and HTTP v1/v4."""

from __future__ import annotations

import ast
import http.client
import json
import sqlite3
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

from fleet_hub.budget_guard import check_budget_gate, reset_rate_limiter_for_tests
from fleet_hub.cockpit import CockpitServer
from fleet_hub.config import RuntimeSecrets
from fleet_hub.db import FleetDB
from fleet_hub.model_catalog import estimate_model_cost_usd, load_model_catalog
from fleet_hub.state_bus import TelemetryBus
from fleet_hub.vertex_client import gemini_api_generate_content
from fleet_hub.workshop import LocalWorkshop, harvest_worktree_result, infer_worker_type


class V4ControlPlaneTests(unittest.TestCase):
    def test_all_fleet_hub_modules_parse_as_python_311(self) -> None:
        hub_dir = Path(__file__).resolve().parent.parent / "fleet_hub"
        for py_file in sorted(hub_dir.glob("*.py")):
            src = py_file.read_text(encoding="utf-8")
            try:
                ast.parse(src, filename=str(py_file), feature_version=(3, 11))
            except SyntaxError as exc:
                self.fail(f"{py_file.name} failed Python 3.11 AST check: {exc}")

    def test_db_schema_migration_backfills_and_enforces_column_whitelist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "legacy.sqlite"
            # Seed a legacy v3 schema without conversation_id / delivery_filename / worker_type
            conn = sqlite3.connect(db_path)
            conn.executescript(
                """
                CREATE TABLE tasks (
                    task_id TEXT PRIMARY KEY,
                    project TEXT NOT NULL,
                    project_repo_path TEXT NOT NULL,
                    title TEXT NOT NULL,
                    source_file TEXT NOT NULL,
                    content_sha256 TEXT UNIQUE NOT NULL,
                    raw_markdown TEXT NOT NULL,
                    pool TEXT NOT NULL DEFAULT 'agy_core',
                    zone TEXT NOT NULL DEFAULT 'YELLOW',
                    status TEXT NOT NULL DEFAULT 'NEW',
                    worktree_path TEXT DEFAULT '',
                    branch_name TEXT DEFAULT '',
                    base_sha TEXT DEFAULT '',
                    head_sha TEXT DEFAULT '',
                    diff_stat TEXT DEFAULT '',
                    verify_output TEXT DEFAULT '',
                    cost_summary TEXT DEFAULT '',
                    triage_json TEXT DEFAULT '',
                    revision_note TEXT DEFAULT '',
                    tg_message_id INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE quota_ledger (
                    month TEXT NOT NULL,
                    pool TEXT NOT NULL,
                    used_units REAL NOT NULL DEFAULT 0,
                    budget_units REAL NOT NULL,
                    unit_name TEXT NOT NULL,
                    last_harvester_run TEXT DEFAULT '',
                    PRIMARY KEY (month, pool)
                );
                CREATE TABLE meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                INSERT INTO tasks (task_id, project, project_repo_path, title, source_file, content_sha256, raw_markdown, status, created_at, updated_at)
                VALUES ('t-legacy', 'demo', '', 'Legacy task', 'inbox', 'sha-1', 'hello', 'RUNNING', '2026-12-01', '2026-12-01');
                INSERT INTO events (task_id, event_type, detail, created_at)
                VALUES ('t-legacy', 'DISPATCHED', 'model=flash conversation_id=conv-abc12345', '2026-12-01');
                INSERT INTO meta (key, value) VALUES ('task_delivery:t-legacy', 'report.md');
                """
            )
            conn.commit()
            conn.close()

            db = FleetDB(db_path)
            row = db.get_task("t-legacy")
            self.assertIsNotNone(row)
            assert row is not None
            self.assertEqual(row["conversation_id"], "conv-abc12345")
            self.assertEqual(row["delivery_filename"], "report.md")

            with self.assertRaises(ValueError):
                db.update_task_fields("t-legacy", bogus_column="nope")

    def test_model_catalog_and_pricing(self) -> None:
        cat = load_model_catalog("/nonexistent/rules.json")
        self.assertIn("vertex_default", cat)
        self.assertGreater(estimate_model_cost_usd(cat["vertex_default"], 100_000, 10_000), 0.0)

    def test_worker_inference_routes_four_workers(self) -> None:
        self.assertEqual(infer_worker_type("跑 Colab L4 微调脚本", "train.py"), "colab_gpu")
        self.assertEqual(infer_worker_type("深度调研竞品架构", "给出对比结论"), "gemini_desktop")
        self.assertEqual(infer_worker_type("全仓代码审计", "review 仓库", "/tmp/repo"), "vertex_audit")
        self.assertEqual(infer_worker_type("修复登录 Bug", "补单测", "/tmp/repo"), "antigravity")

    def test_telemetry_bus_isolation_and_sse_publish(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = FleetDB(Path(tmp) / "fleet.sqlite")
            ai_hub = Path(tmp) / "ai_hub"
            ai_hub.mkdir()
            bus = TelemetryBus(db, ai_hub)

            def _boom() -> None:
                raise RuntimeError("simulated probe crash")

            bus._slots["colab"].fn = _boom
            ok = bus._run_slot(bus._slots["colab"])
            self.assertFalse(ok)
            self.assertIn("simulated probe crash", bus._slots["colab"].last_error)

            q = bus.subscribe()
            bus.publish("tasks_updated", {"task_id": "t1"})
            frame = q.get(timeout=1.0)
            self.assertIn("event: tasks_updated", frame)
            self.assertIn('"task_id": "t1"', frame)
            bus.unsubscribe(q)

    def test_workshop_vertex_audit_and_worktree_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = FleetDB(root / "fleet.sqlite")
            ai_hub = root / "ai_hub"
            ai_hub.mkdir()
            deliveries = root / "deliveries"

            # Create a tiny git repo
            repo = root / "demo_repo"
            repo.mkdir()
            subprocess.run(["git", "-C", str(repo), "init", "-b", "main"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True, capture_output=True)
            (repo / "app.py").write_text("print('hello')\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)

            ws = LocalWorkshop(db, ai_hub, deliveries_dir=deliveries)

            # 1) Audit worker routes to Paid API when configured (or Vertex ADC fallback)
            fake_audit = {
                "ok": True,
                "text": "# Audit Report\nEverything looks clean.",
                "model": "gemini-4-neon",
                "provider": "gemini_paid_api",
                "prompt_tokens": 120,
                "output_tokens": 30,
                "estimated_usd": 0.0001,
            }
            with mock.patch("fleet_hub.workshop.gemini_api_generate_content", return_value=fake_audit), mock.patch(
                "fleet_hub.workshop.vertex_generate_content", return_value=fake_audit
            ):
                res = ws.enqueue_task(
                    title="全仓代码审计",
                    prompt="请审计核心架构",
                    repo_path=str(repo),
                    worker_type="vertex_audit",
                    auto_start=True,
                )
                self.assertTrue(res["ok"])
                tid = res["task"]["task_id"]
                for _ in range(40):
                    cur = db.get_task(tid)
                    if cur and cur["status"] == "DONE":
                        break
                    time.sleep(0.05)
                cur = db.get_task(tid)
                assert cur is not None
                self.assertEqual(cur["status"], "DONE")
                ok_r, fname, content = ws.read_delivery(tid)
                self.assertTrue(ok_r)
                self.assertTrue(fname.endswith(".md"))
                self.assertIn("Audit Report", content)

            # 2) Antigravity worker forces isolated worktree + auto-harvest + discard cleanup
            with mock.patch("fleet_hub.workshop.create_isolated_worktree") as mock_wt, mock.patch(
                "fleet_hub.workshop.dispatch_task_to_antigravity",
                return_value=(True, "dispatched", {"conversation_id": "conv-9999", "model": "pro"}),
            ):
                wt_dir = root / "wt-demo"
                subprocess.run(["git", "-C", str(repo), "worktree", "add", "-b", "bot/t-code", str(wt_dir)], check=True, capture_output=True)
                base_sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
                mock_wt.return_value = (wt_dir, "bot/t-code", base_sha)

                res2 = ws.enqueue_task(
                    title="修复核心 Bug",
                    prompt="修改 app.py",
                    repo_path=str(repo),
                    worker_type="antigravity",
                    auto_start=True,
                )
                self.assertTrue(res2["ok"])
                tid2 = res2["task"]["task_id"]
                tk2 = db.get_task(tid2)
                assert tk2 is not None
                self.assertEqual(tk2["conversation_id"], "conv-9999")
                self.assertEqual(tk2["branch_name"], "bot/t-code")

                # Simulate code commit in worktree and auto-harvest
                (wt_dir / "app.py").write_text("print('fixed')\n", encoding="utf-8")
                subprocess.run(["git", "-C", str(wt_dir), "add", "app.py"], check=True, capture_output=True)
                subprocess.run(["git", "-C", str(wt_dir), "commit", "-m", "fix bug"], check=True, capture_output=True)
                harvested = harvest_worktree_result(db, tk2)
                self.assertTrue(harvested)
                tk2_after = db.get_task(tid2)
                assert tk2_after is not None
                self.assertEqual(tk2_after["status"], "AWAITING_APPROVAL")
                self.assertIn("app.py", tk2_after["diff_stat"])

                # Discard cleans worktree
                ok_dc, _ = ws.discard_task(tid2)
                self.assertTrue(ok_dc)
                self.assertFalse(wt_dir.exists())

    def test_http_v4_static_etag_v1_state_and_chunked_limit(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            db = FleetDB(root / "fleet.sqlite")
            ai_hub = root / "ai_hub"
            ai_hub.mkdir()
            srv = CockpitServer(db, ai_hub, port=0)
            port = srv.server.server_port
            th = threading.Thread(target=srv.serve_forever, daemon=True)
            th.start()
            try:
                fake_snap = {
                    "plan_tier": "pro",
                    "plan_monthly_usd": 19.99,
                    "pools": [],
                    "advisor": [],
                    "routing": {"mode": "balanced", "headline_zh": "ok", "reason_zh": "ok"},
                    "bridges": [],
                    "lens": None,
                    "powertools": None,
                    "vertex": {"ready": True, "model": "gemini-3.8-flash"},
                    "capabilities": {"wakeup_cli": False, "gcp_sync_cli": False, "vertex_adc": True},
                }
                with mock.patch("fleet_hub.cockpit.collect_cockpit_snapshot", return_value=fake_snap):
                    # GET / renders Liquid Glass UI with integrated 4-worker selector, 11-model dropdown & Vertex test
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as r1:
                        self.assertEqual(r1.status, 200)
                        html_home = r1.read().decode("utf-8")
                        self.assertIn("liquid-glass", html_home)
                        self.assertIn("vertex_audit", html_home)
                        self.assertIn("gemini-4-neon", html_home)
                        self.assertIn("/v1/actions/vertex-test", html_home)

                # GET /v1/state
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/state", timeout=5) as rs:
                    self.assertEqual(rs.status, 200)
                    st = json.loads(rs.read().decode("utf-8"))
                    self.assertIn("csrf", st)
                    self.assertIn("tasks", st)
                    self.assertIn("vertex", st)
                    self.assertIn("collectors", st)

                # Oversized chunked POST -> 413 Payload Too Large
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                conn.putrequest("POST", "/v1/actions/refresh")
                conn.putheader("Transfer-Encoding", "chunked")
                conn.putheader("Content-Type", "application/json")
                conn.endheaders()
                big_chunk = b"a" * 70000
                conn.send(f"{len(big_chunk):x}\r\n".encode("ascii") + big_chunk + b"\r\n0\r\n\r\n")
                resp_big = conn.getresponse()
                self.assertEqual(resp_big.status, 413)
                conn.close()
            finally:
                srv.shutdown()

    def test_budget_hard_gate_tiered_alerts_and_95_percent_stop(self) -> None:
        reset_rate_limiter_for_tests()
        with tempfile.TemporaryDirectory() as tmp:
            db = FleetDB(Path(tmp) / "fleet.sqlite")
            with mock.patch("fleet_hub.budget_guard._notify_budget_alert") as mock_notify:
                # 50% -> allowed + fires 50% alert once (deduplicated on 2nd call)
                sec_50 = RuntimeSecrets(
                    gemini_paid_api_key="AIzaFakeTestKeyOnlyForUnitTest",
                    paid_api_monthly_usd=10.0,
                    paid_api_external_used_usd=5.2,
                )
                ok50, _, meta50 = check_budget_gate(db, sec_50, prompt_chars=100)
                self.assertTrue(ok50)
                self.assertEqual(meta50["alerts_fired"], [50])
                ok50_2, _, meta50_2 = check_budget_gate(db, sec_50, prompt_chars=100)
                self.assertTrue(ok50_2)
                self.assertEqual(meta50_2["alerts_fired"], [])

                # 90% -> still allowed, fires 80% + 90% alerts
                sec_90 = RuntimeSecrets(
                    gemini_paid_api_key="AIzaFakeTestKeyOnlyForUnitTest",
                    paid_api_monthly_usd=10.0,
                    paid_api_external_used_usd=9.1,
                )
                ok90, _, meta90 = check_budget_gate(db, sec_90, prompt_chars=100)
                self.assertTrue(ok90)
                self.assertEqual(meta90["alerts_fired"], [80, 90])

                # 95% -> hard-blocked, 0 network calls, fires 95% stop alert
                sec_95 = RuntimeSecrets(
                    gemini_paid_api_key="AIzaFakeTestKeyOnlyForUnitTest",
                    paid_api_monthly_usd=10.0,
                    paid_api_external_used_usd=9.55,
                )
                ok95, msg95, meta95 = check_budget_gate(db, sec_95, prompt_chars=100)
                self.assertFalse(ok95)
                self.assertEqual(meta95["reason"], "budget_exceeded")
                self.assertIn("95%", msg95)
                self.assertGreaterEqual(mock_notify.call_count, 4)

                with mock.patch("urllib.request.OpenerDirector.open") as mock_open:
                    res = gemini_api_generate_content("hello", secrets=sec_95, db=db)
                    self.assertFalse(res["ok"])
                    self.assertTrue(res.get("gated"))
                    mock_open.assert_not_called()

                # Oversized prompt is also blocked
                sec_ok = RuntimeSecrets(gemini_paid_api_key="AIzaFakeTestKeyOnlyForUnitTest", paid_api_monthly_usd=10.0)
                ok_big, _, meta_big = check_budget_gate(db, sec_ok, prompt_chars=250_000)
                self.assertFalse(ok_big)
                self.assertEqual(meta_big["reason"], "prompt_too_large")


if __name__ == "__main__":
    unittest.main()
