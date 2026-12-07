"""Local 4-worker concurrent background workshop (Antigravity / Gemini Desktop / Vertex AI / Colab)."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from .agy_quota_probe import dispatch_task_to_antigravity
from .colab_runner import run_colab_job
from .config import DELIVERIES_DIR, HUB_ROOT, load_secrets
from .db import FleetDB
from .vertex_client import gemini_api_generate_content, vertex_generate_content
from .worktree import _run_git, create_isolated_worktree

VALID_WORKERS = ("auto", "antigravity", "gemini_desktop", "vertex_audit", "colab_gpu")
_CODE_EXTS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java", ".swift",
    ".sh", ".md", ".json", ".toml", ".yaml", ".yml", ".html", ".css",
}
_SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next", "state"}


def infer_worker_type(title: str, prompt: str, repo_path: str = "") -> str:
    """Deterministically route a local task to the cheapest capable worker."""
    text = f"{title}\n{prompt}".lower()
    if any(k in text for k in ("colab", "gpu", "l4", "cuda", "微调", "批量渲染")):
        return "colab_gpu"
    if any(k in text for k in ("deep research", "深度调研", "联网调研", "调研", "竞品", "行业报告")):
        return "gemini_desktop"
    if any(k in text for k in ("审计", "全仓", "code review", "架构分析", "review 仓库", "长文分析", "vertex")):
        return "vertex_audit"
    if repo_path and any(k in text for k in ("修", "改", "bug", "重构", "新增", "实现", "单测", "test", "fix", "feat")):
        return "antigravity"
    return "antigravity" if repo_path else "vertex_audit"


def pack_repo_context(repo_path: Path, max_chars: int = 160_000) -> tuple[str, int]:
    """Pack high-signal source files from a local repo within a strict character budget."""
    if not repo_path.is_dir():
        return "", 0
    files: list[Path] = []
    try:
        proc = _run_git(repo_path, ["ls-files"], timeout=10)
        if proc.returncode == 0 and proc.stdout.strip():
            for rel in proc.stdout.splitlines():
                p = repo_path / rel.strip()
                if p.is_file() and p.suffix.lower() in _CODE_EXTS:
                    files.append(p)
    except (subprocess.SubprocessError, OSError):
        pass
    if not files:
        for p in sorted(repo_path.rglob("*")):
            if any(part in _SKIP_DIRS for part in p.parts):
                continue
            if p.is_file() and p.suffix.lower() in _CODE_EXTS:
                files.append(p)

    chunks: list[str] = []
    used = 0
    count = 0
    for fp in files:
        try:
            raw = fp.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if len(raw) > 25_000:
            raw = raw[:25_000] + "\n... [truncated]"
        rel = fp.relative_to(repo_path)
        block = f"\n### FILE: {rel}\n```\n{raw}\n```\n"
        if used + len(block) > max_chars:
            break
        chunks.append(block)
        used += len(block)
        count += 1
    return "".join(chunks), count


def harvest_worktree_result(db: FleetDB, task: dict[str, Any]) -> bool:
    """Inspect a completed code task's isolated worktree and auto-populate diff/head for review."""
    wt_raw = str(task.get("worktree_path") or "").strip()
    if not wt_raw:
        return False
    wt_path = Path(wt_raw)
    if not wt_path.is_dir():
        return False
    task_id = str(task["task_id"])
    base_sha = str(task.get("base_sha") or "").strip()

    head_proc = _run_git(wt_path, ["rev-parse", "HEAD"], timeout=10)
    head_sha = head_proc.stdout.strip() if head_proc.returncode == 0 else ""

    status_proc = _run_git(wt_path, ["status", "--short"], timeout=10)
    dirty_lines = status_proc.stdout.strip() if status_proc.returncode == 0 else ""

    diff_args = ["diff", "--stat", f"{base_sha}..HEAD"] if base_sha and head_sha and head_sha != base_sha else ["diff", "--stat"]
    diff_proc = _run_git(wt_path, diff_args, timeout=15)
    diff_stat = diff_proc.stdout.strip() if diff_proc.returncode == 0 else ""
    if not diff_stat and dirty_lines:
        diff_stat = f"(未提交改动)\n{dirty_lines}"

    if head_sha and base_sha and head_sha != base_sha:
        db.update_task_fields(
            task_id,
            status="AWAITING_APPROVAL",
            head_sha=head_sha,
            diff_stat=diff_stat or "(有新提交，请查看分支 diff)",
            output_summary=f"分支 {task.get('branch_name') or ''} 已提交 {head_sha[:8]}，等待合并",
        )
        db.add_event(task_id, "AUTO_HARVESTED", f"worktree ready for merge @ {head_sha[:8]}")
        return True
    if dirty_lines:
        db.update_task_fields(
            task_id,
            status="AWAITING_APPROVAL",
            head_sha=head_sha,
            diff_stat=diff_stat,
            output_summary="隔离副本已有改动（未提交），请检查后决定合并或丢弃",
        )
        db.add_event(task_id, "AUTO_HARVESTED", "worktree has uncommitted changes")
        return True
    return False


class LocalWorkshop:
    """Direct 4-worker local queue with forced git worktree isolation and automatic harvesting."""

    def __init__(
        self,
        db: FleetDB,
        ai_hub: Path,
        bus: Any | None = None,
        deliveries_dir: Path | None = None,
    ) -> None:
        self.db = db
        self.ai_hub = ai_hub
        self.bus = bus
        self.deliveries_dir = deliveries_dir or DELIVERIES_DIR
        self._sem = threading.Semaphore(max(1, load_secrets().max_concurrency))

    def _notify_bus(self, event: str = "tasks_updated", extra: dict[str, Any] | None = None) -> None:
        if self.bus is not None:
            try:
                self.bus.publish(event, extra or {})
            except Exception:  # noqa: BLE001
                pass

    def enqueue_task(
        self,
        *,
        title: str,
        prompt: str,
        project: str = "",
        repo_path: str = "",
        worker_type: str = "auto",
        model: str = "auto",
        zone: str = "",
        auto_start: bool = True,
    ) -> dict[str, Any]:
        clean_title = title.strip()[:120] or prompt.strip().splitlines()[0][:80]
        clean_prompt = prompt.strip() or clean_title
        clean_repo = str(Path(repo_path).expanduser().resolve()) if repo_path.strip() else ""
        clean_proj = project.strip() or (Path(clean_repo).name if clean_repo else "local")
        wt = worker_type.strip().lower()
        if wt not in VALID_WORKERS or wt == "auto":
            wt = infer_worker_type(clean_title, clean_prompt, clean_repo)

        stamp = datetime.now().strftime("%Y%m%d")
        nonce = f"{clean_proj}::{clean_title}::{clean_prompt}::{time.time_ns()}"
        sha = hashlib.sha256(nonce.encode("utf-8")).hexdigest()
        safe_proj = re.sub(r"[^a-zA-Z0-9_-]+", "-", clean_proj).strip("-").lower() or "local"
        task_id = f"{safe_proj}-{stamp}-{sha[:8]}"

        pool_map = {
            "antigravity": "agy_core",
            "gemini_desktop": "ai_studio_daily",
            "vertex_audit": "paid_gemini_api",
            "colab_gpu": "colab_cu",
        }
        req_zone = zone.strip().upper()
        if req_zone in ("GREEN", "YELLOW", "RED"):
            resolved_zone = req_zone
        else:
            resolved_zone = "GREEN" if wt in ("gemini_desktop", "vertex_audit") else "YELLOW"
        init_status = "BLOCKED_RED_ZONE" if resolved_zone == "RED" else "READY"
        record = {
            "task_id": task_id,
            "project": clean_proj,
            "project_repo_path": clean_repo,
            "title": clean_title,
            "source_file": "local-workshop",
            "content_sha256": sha,
            "raw_markdown": clean_prompt,
            "pool": pool_map.get(wt, "agy_core"),
            "zone": resolved_zone,
            "status": init_status,
            "worker_type": wt,
            "cost_summary": f"queued:{wt}",
        }
        self.db.upsert_task(record)
        self.db.add_event(task_id, "ENQUEUED", f"worker={wt} project={clean_proj} zone={resolved_zone}")
        self._notify_bus("tasks_updated", {"task_id": task_id, "status": init_status})

        if auto_start and init_status == "READY":
            ok, msg = self.dispatch_task(task_id, model=model)
            task = self.db.get_task(task_id) or record
            return {"ok": ok, "message": msg, "task": task}
        return {"ok": True, "message": f"已入队 ({wt}, {resolved_zone})", "task": self.db.get_task(task_id) or record}

    def dispatch_task(self, task_id: str, model: str = "auto") -> tuple[bool, str]:
        task = self.db.get_task(task_id)
        if task is None:
            return False, f"未找到任务: {task_id}"
        wt = str(task.get("worker_type") or "antigravity").strip().lower()
        if wt not in VALID_WORKERS or wt == "auto":
            wt = infer_worker_type(str(task.get("title") or ""), str(task.get("raw_markdown") or ""), str(task.get("project_repo_path") or ""))
            self.db.update_task_fields(task_id, worker_type=wt)

        if wt == "antigravity":
            return self._dispatch_antigravity(task, model=model)

        worker_label_map = {
            "vertex_audit": "AI Studio 付费 API 审计" if load_secrets().paid_api_enabled else "Vertex AI 长文审计",
            "gemini_desktop": "Gemini 桌面 0-Token 调研",
            "colab_gpu": "Colab L4 GPU",
        }
        disp_worker = worker_label_map.get(wt, wt)
        self.db.update_task_fields(task_id, status="RUNNING", output_summary="", cost_summary=f"running:{disp_worker}")
        self.db.add_event(task_id, "DISPATCHED", f"worker={wt}")
        self._notify_bus("tasks_updated", {"task_id": task_id, "status": "RUNNING"})
        threading.Thread(
            target=self._run_direct_worker,
            args=(task_id, wt),
            daemon=True,
            name=f"worker-{wt}-{task_id[:12]}",
        ).start()
        return True, f"已启动「{disp_worker}」后台执行 ({task_id})"

    def _dispatch_antigravity(self, task: dict[str, Any], model: str = "auto") -> tuple[bool, str]:
        task_id = str(task["task_id"])
        repo_str = str(task.get("project_repo_path") or "").strip()
        exec_task = dict(task)

        # Force isolated git worktree before handing off to Antigravity
        if repo_str:
            repo_path = Path(repo_str)
            if (repo_path / ".git").exists():
                try:
                    wt_path, branch, base_sha = create_isolated_worktree(
                        repo_path,
                        self.ai_hub,
                        str(task.get("project") or repo_path.name),
                        task_id,
                    )
                    self.db.update_task_fields(
                        task_id,
                        worktree_path=str(wt_path),
                        branch_name=branch,
                        base_sha=base_sha,
                    )
                    exec_task["project_repo_path"] = str(wt_path)
                    exec_task["raw_markdown"] = (
                        f"{task.get('raw_markdown') or ''}\n\n"
                        f"[系统已为你预先创建隔离分支 `{branch}`，工作目录 `{wt_path}`；"
                        "请只在该目录内修改、运行测试并提交 commit，严禁改动主仓库 `main` 分支。]"
                    )
                except (RuntimeError, OSError) as exc:
                    self.db.add_event(task_id, "WORKTREE_WARN", str(exc)[:200])

        routing_ctx = self.bus.get_snapshot().get("routing") if self.bus is not None else None
        ok, msg, meta = dispatch_task_to_antigravity(
            exec_task,
            self.ai_hub,
            model=model,
            routing=routing_ctx,
        )
        if ok:
            conv_id = str(meta.get("conversation_id") or "")
            use_m = str(meta.get("model") or model)
            self.db.update_task_fields(
                task_id,
                status="RUNNING",
                conversation_id=conv_id,
                cost_summary=f"antigravity:{use_m}",
            )
            self.db.add_event(task_id, "DISPATCHED", f"worker=antigravity model={use_m} conversation_id={conv_id}")
            self._notify_bus("tasks_updated", {"task_id": task_id, "status": "RUNNING"})
        return ok, msg

    def _run_direct_worker(self, task_id: str, worker_type: str) -> None:
        with self._sem:
            task = self.db.get_task(task_id)
            if task is None:
                return
            try:
                if worker_type == "gemini_desktop":
                    self._exec_gemini_desktop(task)
                elif worker_type == "vertex_audit":
                    self._exec_vertex_audit(task)
                elif worker_type == "colab_gpu":
                    self._exec_colab_gpu(task)
            except Exception as exc:  # noqa: BLE001
                self.db.update_task_fields(
                    task_id,
                    status="FAILED",
                    output_summary=f"执行异常: {exc}"[:500],
                )
                self.db.add_event(task_id, "FAILED", str(exc)[:300])
            finally:
                self._notify_bus("tasks_updated", {"task_id": task_id})

    def _exec_gemini_desktop(self, task: dict[str, Any]) -> None:
        task_id = str(task["task_id"])
        self.deliveries_dir.mkdir(parents=True, exist_ok=True)
        fname = f"{task_id}.md"
        out_path = self.deliveries_dir / fname
        script = HUB_ROOT / "scripts" / "gemini_desktop_ask.py"
        proj = str(task.get("project") or "").strip()
        raw_prompt = str(task.get("raw_markdown") or task.get("title") or "").strip()
        if proj and proj.lower() != "local" and "@google drive" not in raw_prompt.lower():
            prompt = (
                f"@Google Drive 请先参考我云端硬盘 AI-Projects/{proj}/00_CODEBASE_SNAPSHOT.md "
                f"中的最新代码快照来回答以下问题：\n\n{raw_prompt}"
            )
        else:
            prompt = raw_prompt
        cmd = [sys.executable, str(script), "--out", str(out_path)]
        if any(k in prompt.lower() for k in ("deep research", "深度调研")):
            cmd.append("--deep-research")
        cmd.append(prompt)
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        raw_out = (proc.stdout or "").strip()
        res: dict[str, Any] = {}
        try:
            res = json.loads(raw_out.splitlines()[-1]) if raw_out else {}
        except json.JSONDecodeError:
            res = {}
        if proc.returncode == 0 and res.get("ok") and out_path.is_file():
            preview = str(res.get("preview") or "").strip()
            self.db.update_task_fields(
                task_id,
                status="DONE",
                delivery_filename=fname,
                output_summary=preview[:400] or f"已完成，共 {res.get('chars', 0)} 字",
                cost_summary=f"0-token gemini_desktop ({res.get('elapsed_sec', 0)}s)",
            )
            self.db.add_event(task_id, "COMPLETED", f"gemini_desktop saved {fname}")
        else:
            err = str(res.get("error") or proc.stderr or raw_out or f"exit={proc.returncode}")[:300]
            self.db.update_task_fields(task_id, status="FAILED", output_summary=err)
            self.db.add_event(task_id, "FAILED", err)

    def _exec_vertex_audit(self, task: dict[str, Any]) -> None:
        task_id = str(task["task_id"])
        secrets = load_secrets()
        repo_str = str(task.get("project_repo_path") or "").strip()
        repo_ctx, file_cnt = pack_repo_context(Path(repo_str)) if repo_str else ("", 0)
        prompt = str(task.get("raw_markdown") or task.get("title") or "")
        full_prompt = (
            f"请作为资深系统架构师完成以下任务：\n\n{prompt}\n"
            + (f"\n以下是目标仓库共 {file_cnt} 个核心源码文件：\n{repo_ctx}" if repo_ctx else "")
        )
        if secrets.paid_api_enabled:
            res = gemini_api_generate_content(
                full_prompt,
                secrets=secrets,
                db=self.db,
                model=secrets.gemini_audit_model,
                timeout=90.0,
            )
        else:
            res = vertex_generate_content(full_prompt, secrets=secrets, db=self.db, timeout=90.0)
        if not res.get("ok"):
            err = str(res.get("error") or "长文审计调用失败")[:300]
            self.db.update_task_fields(task_id, status="FAILED", output_summary=err)
            self.db.add_event(task_id, "FAILED", err)
            return

        self.deliveries_dir.mkdir(parents=True, exist_ok=True)
        fname = f"{task_id}.md"
        out_path = self.deliveries_dir / fname
        text = str(res.get("text") or "").strip()
        out_path.write_text(text + "\n", encoding="utf-8")
        est_usd = float(res.get("estimated_usd") or 0.0)
        prov = str(res.get("provider") or "vertex")
        self.db.update_task_fields(
            task_id,
            status="DONE",
            delivery_filename=fname,
            output_summary=text[:400],
            cost_summary=f"{prov}:{res.get('model')} ({res.get('prompt_tokens', 0)}+{res.get('output_tokens', 0)} tok, ${est_usd:.4f})",
        )
        self.db.add_event(task_id, "COMPLETED", f"vertex_audit saved {fname}")

    def _exec_colab_gpu(self, task: dict[str, Any]) -> None:
        task_id = str(task["task_id"])
        prompt = str(task.get("raw_markdown") or "")
        m = re.search(r"([^\s\"']+\.py)", prompt)
        if not m:
            self.db.update_task_fields(
                task_id,
                status="FAILED",
                output_summary="未在任务内容中找到要运行的 .py 脚本路径",
            )
            return
        script_path = m.group(1)
        res = run_colab_job(script_path=script_path, gpu="L4", session_name=f"ws-{task_id[:16]}")
        if res.get("ok"):
            self.deliveries_dir.mkdir(parents=True, exist_ok=True)
            fname = f"{task_id}.md"
            out_path = self.deliveries_dir / fname
            out_body = (
                f"# Colab L4 GPU 运行日志 (`{script_path}`)\n\n"
                f"- 耗时: `{res.get('elapsed_sec', 0)}s` | CU 变化: `{res.get('cu_before')} -> {res.get('cu_after')}` | 自动关机: `{res.get('stopped')}`\n\n"
                f"```text\n{str(res.get('stdout_tail') or '').strip()}\n```\n"
            )
            out_path.write_text(out_body, encoding="utf-8")
            self.db.update_task_fields(
                task_id,
                status="DONE",
                delivery_filename=fname,
                output_summary=str(res.get("stdout_tail") or "Colab 任务已完成并自动关机")[-400:],
                cost_summary=f"colab:L4 ({res.get('elapsed_sec', 0)}s, CU={res.get('cu_delta', '?')})",
            )
            self.db.add_event(task_id, "COMPLETED", f"colab_gpu finished {script_path}")
        else:
            err = str(res.get("error") or res.get("stderr_tail") or "Colab 执行失败")[-300:]
            self.db.update_task_fields(task_id, status="FAILED", output_summary=err)
            self.db.add_event(task_id, "FAILED", err)

    def discard_task(self, task_id: str) -> tuple[bool, str]:
        """Archive/discard a task and safely clean up any isolated git worktree."""
        task = self.db.get_task(task_id)
        if task is None:
            return False, f"未找到任务: {task_id}"
        wt_raw = str(task.get("worktree_path") or "").strip()
        repo_raw = str(task.get("project_repo_path") or "").strip()
        if wt_raw:
            wt_path = Path(wt_raw)
            if wt_path.exists():
                wt_ai = wt_path / ".ai"
                if wt_ai.is_symlink():
                    wt_ai.unlink(missing_ok=True)
                if repo_raw and Path(repo_raw).exists():
                    _run_git(Path(repo_raw), ["worktree", "remove", "--force", str(wt_path)], timeout=30)
                if wt_path.exists():
                    shutil.rmtree(wt_path, ignore_errors=True)
                if repo_raw and Path(repo_raw).exists():
                    _run_git(Path(repo_raw), ["worktree", "prune"], timeout=15)
        self.db.update_task_fields(task_id, status="ARCHIVED", output_summary="已丢弃并清理隔离副本")
        self.db.add_event(task_id, "DISCARDED", "discarded via workshop")
        self._notify_bus("tasks_updated", {"task_id": task_id, "status": "ARCHIVED"})
        return True, f"已丢弃任务并清理隔离目录 ({task_id})"

    def read_delivery(self, task_id: str) -> tuple[bool, str, str]:
        """Return (ok, filename, text_content) for a completed task delivery."""
        task = self.db.get_task(task_id)
        if task is None:
            return False, "", "任务不存在"
        fname = str(task.get("delivery_filename") or "").strip()
        if fname:
            local_p = (self.deliveries_dir / fname).resolve()
            if local_p.parent == self.deliveries_dir.resolve() and local_p.is_file():
                return True, fname, local_p.read_text(encoding="utf-8", errors="replace")
            proj = str(task.get("project") or "")
            cloud_p = (self.ai_hub / proj / "04_DELIVERY" / fname).resolve()
            try:
                if cloud_p.is_file():
                    return True, fname, cloud_p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                pass
        summary = str(task.get("output_summary") or task.get("diff_stat") or "").strip()
        if summary:
            return True, f"{task_id}.txt", summary
        return False, "", "暂无交付内容"
