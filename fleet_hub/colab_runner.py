"""Fail-safe Google Colab runner with mandatory finally auto-stop and local CU ledger."""

from __future__ import annotations

import csv
import os
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from .config import LOGS_DIR, load_secrets, resolve_tool_bin, wrap_cmd

_BAL_RE = re.compile(r"balance\s*[:=]\s*([0-9]+(?:\.[0-9]+)?)", re.IGNORECASE)


def _probe_cu_balance(colab_bin: Path, env: dict[str, str] | None = None) -> float | None:
    try:
        proc = subprocess.run(
            wrap_cmd([str(colab_bin), "usage"]),
            capture_output=True,
            text=True,
            timeout=12,
            env=env,
        )
        if proc.returncode == 0:
            m = _BAL_RE.search(proc.stdout)
            if m:
                return float(m.group(1))
    except (subprocess.SubprocessError, OSError, ValueError):
        pass
    return None


def _append_ledger(ledger_path: Path, row: dict[str, Any]) -> None:
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "timestamp",
        "session_name",
        "gpu",
        "script",
        "elapsed_sec",
        "cu_before",
        "cu_after",
        "cu_delta",
        "exit_code",
        "stopped",
    ]
    write_header = not ledger_path.exists()
    with ledger_path.open("a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerow({k: row.get(k, "") for k in fieldnames})


def run_colab_job(
    script_path: str,
    gpu: str = "L4",
    session_name: str = "",
    download_remote: str = "",
    download_local: str = "",
    extra_args: tuple[str, ...] = (),
    dry_run: bool = False,
    ledger_path: Path | None = None,
) -> dict[str, Any]:
    """Execute a script on Google Colab and ALWAYS stop the session in finally."""
    script = Path(script_path).expanduser()
    sess = session_name.strip() or f"pro-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    ledger = ledger_path or (LOGS_DIR / "colab_cu_ledger.csv")

    colab_bin = resolve_tool_bin("colab")
    bin_str = str(colab_bin) if colab_bin is not None else "colab"

    run_cmd = wrap_cmd([bin_str, "run", "--gpu", gpu, "-s", sess, str(script), *extra_args])
    download_cmd = (
        wrap_cmd([bin_str, "download", "-s", sess, download_remote, download_local or "."])
        if download_remote
        else None
    )
    stop_cmd = wrap_cmd([bin_str, "stop", "-s", sess])

    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "session_name": sess,
            "gpu": gpu,
            "commands": {
                "run": run_cmd,
                "download": download_cmd,
                "stop": stop_cmd,
            },
            "ledger_path": str(ledger),
        }

    if colab_bin is None:
        return {
            "ok": False,
            "error": "未找到 colab CLI，请先安装 google-colab-cli（uv tool install google-colab-cli）",
            "session_name": sess,
        }

    if not script.exists():
        return {
            "ok": False,
            "error": f"脚本不存在: {script}",
            "session_name": sess,
        }

    env = dict(os.environ)
    try:
        proxy = load_secrets().fleet_proxy.strip()
        if proxy:
            env.setdefault("HTTP_PROXY", proxy)
            env.setdefault("HTTPS_PROXY", proxy)
            env.setdefault("ALL_PROXY", proxy)
            env.setdefault("NO_PROXY", "127.0.0.1,localhost")
    except Exception:  # noqa: BLE001
        pass
    cu_before = _probe_cu_balance(colab_bin, env=env)
    t0 = time.monotonic()
    exit_code = -1
    run_stdout = ""
    run_stderr = ""
    download_ok: bool | None = None
    stopped = False
    stop_note = ""

    try:
        for attempt in range(2):
            proc = subprocess.run(run_cmd, capture_output=True, text=True, env=env)
            exit_code = proc.returncode
            run_stdout = proc.stdout
            run_stderr = proc.stderr
            if exit_code == 0:
                break
            combined = f"{run_stdout}\n{run_stderr}".lower()
            if attempt == 0 and any(k in combined for k in ("connection was lost", "connection reset", "timed out")):
                subprocess.run(stop_cmd, capture_output=True, text=True, timeout=25, env=env)
                time.sleep(2.0)
                continue
            break

        if download_cmd is not None and exit_code == 0:
            dl_proc = subprocess.run(download_cmd, capture_output=True, text=True, env=env)
            download_ok = dl_proc.returncode == 0
    finally:
        # Mandatory anti-idle shutoff regardless of job success, error, or interrupt.
        try:
            st_proc = subprocess.run(stop_cmd, capture_output=True, text=True, timeout=30, env=env)
            stopped = st_proc.returncode == 0
            stop_note = (st_proc.stdout or st_proc.stderr or "").strip()
        except (subprocess.SubprocessError, OSError) as exc:
            stopped = False
            stop_note = f"stop failed: {exc}"

        elapsed = round(time.monotonic() - t0, 2)
        cu_after = _probe_cu_balance(colab_bin, env=env)
        cu_delta = (
            round(max(0.0, cu_before - cu_after), 3)
            if (cu_before is not None and cu_after is not None)
            else ""
        )
        _append_ledger(
            ledger,
            {
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "session_name": sess,
                "gpu": gpu,
                "script": str(script),
                "elapsed_sec": elapsed,
                "cu_before": "" if cu_before is None else f"{cu_before:.2f}",
                "cu_after": "" if cu_after is None else f"{cu_after:.2f}",
                "cu_delta": cu_delta,
                "exit_code": exit_code,
                "stopped": "yes" if stopped else "no",
            },
        )

    return {
        "ok": exit_code == 0 and stopped,
        "session_name": sess,
        "gpu": gpu,
        "exit_code": exit_code,
        "stopped": stopped,
        "stop_note": stop_note,
        "download_ok": download_ok,
        "cu_before": cu_before,
        "cu_after": cu_after,
        "cu_delta": cu_delta,
        "elapsed_sec": elapsed,
        "ledger_path": str(ledger),
        "stdout_tail": run_stdout[-2000:],
        "stderr_tail": run_stderr[-2000:],
    }
