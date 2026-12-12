# Google AI Pro Dashboard (`Fleet-Hub v4.0`)

A local compute monitor and 4-worker dispatch cockpit for **Google AI Pro ($19.99/mo)** subscribers, served at `http://127.0.0.1:7788`. No cloud hosting, no third-party proxy; all state, ledgers, and task records stay local.

[中文指南](./README.zh-CN.md) | [Architecture](./docs/ARCHITECTURE.md) | [Setup Guide](./docs/SETUP-FROM-SCRATCH.md) | [UI Spec](./docs/UI-REDESIGN-IOS27.md)

![Overview: Gemini & Claude concentric gauges, 7d ROI progress, and compute pool cards](./docs/assets/cockpit-overview-v4.png)

---

## 1. Installation

### Agent-Ready Install Prompt (Copy to an AI Assistant or Read Directly)

```text
Deploy and start https://github.com/CXC0515/google-pro-dashboard:

Prerequisites:
- Python >= 3.11 on macOS or Linux.

Steps:
1. Clone the repository and enter the repository root.
2. Run `./scripts/bootstrap.sh --with-wheels --with-skills`.
3. Run `pro service install && pro service restart` (use `./bin/fleet` if `pro` is not on PATH).
4. On macOS with `swiftc`, run `./macos_menubar/build.sh --launch` to start the Menu Bar widget (`G` = Gemini 5h remaining %, `C` = Claude 5h remaining %).
5. Run `pro doctor` and `python3 -m unittest discover -s tests -v`, verify `http://127.0.0.1:7788` responds, and report back.

Pause and ask for human input whenever:
- Interactive Google sign-in is required (Colab / GCP Billing / Flow).
- macOS prompts for Accessibility or Full Disk Access permissions.
- Optional Apprise webhook URLs (Feishu / Telegram / Bark) or GCP billing settings are needed.
```

### Manual Install

```bash
git clone https://github.com/CXC0515/google-pro-dashboard.git && cd google-pro-dashboard
./scripts/bootstrap.sh --with-wheels --with-skills
./bin/fleet service install && ./bin/fleet service restart
```

Open `http://127.0.0.1:7788` in a browser.

---

## 2. Quick Start (Daily Usage)

### Step 1: Reading the Dashboard (`Overview` & `ROI & Dispatch`)
- `http://127.0.0.1:7788` opens on **Overview** (shown above).
- The two concentric gauges track Antigravity's **Gemini** and **Claude** pools independently: **outer ring = 5h rolling window, inner ring = 7d weekly pool**. When one 5h pool runs low, switch to the other.
- The adjacent card shows the recommended coding/triage model and 7-day API-equivalent USD value against the $19.99 plan cost. Lower tiles track Colab GPU, GCP monthly credits, Drive storage, and the AI Studio reset timer.
- Switch to the second tab, **ROI & Dispatch**, for daily usage heatmaps, model health timelines, distribution donuts, and one-click actions (5h wakeup, GCP credit sync):

![ROI & Dispatch: usage heatmap, model health timeline, and distribution charts](./docs/assets/cockpit-roi-v4.png)

- On macOS, the optional Menu Bar widget displays `G XX%  C XX%` live without keeping the browser tab open.

### Step 2: Dispatching Tasks (`Approvals` Tab)
- Open the third tab, **Approvals** (`http://127.0.0.1:7788/#approval`). The top bar queues tasks in one row:
  1. Select the **Project** (for example `test` or a registered local repo);
  2. Select the **Executor** (`Auto Route`, `Antigravity Isolated Code`, `Gemini Desktop Research`, `AI Studio Audit`, `Colab L4 GPU`);
  3. Select the **Risk Tier** (`Auto Risk` by default, or explicitly `High RED`);
  4. Enter the task description and submit.
- Completed rows expose direct delivery links for in-browser preview (styled Markdown and interactive HTML) and **Reveal in Finder**.

![Approvals: quick-dispatch bar (project, 4 executors, risk tier) and delivery queue](./docs/assets/cockpit-approval-v4.png)

### Step 3: Practical Runtime Prerequisites
- **`Gemini Desktop Research`**: Requires `/Applications/Gemini.app` installed and signed in on macOS. While a task runs, **do not minimize `Gemini.app` or hide it on another Space** — keep a small visible window in a corner on screen so the Accessibility driver can open a new chat, submit the prompt, and click Copy reliably.
- **`Antigravity Isolated Code`**: Requires local Antigravity running; having the target repo open in a workspace avoids cross-workspace permission prompts.
- **`AI Studio Audit` / `Colab L4 GPU`**: Requires GCP credit/ADC setup or Colab sign-in respectively; Paid API calls hard-stop at 95% of monthly credits.

---

## 3. Architecture Overview

A single Google AI Pro plan includes 4 independent compute pools: local Antigravity (separate Gemini and Claude 5h/7d pools), Colab GPU (200 CU/mo), GCP credits ($10/mo), and AI Studio daily free usage.

```mermaid
flowchart LR
    IN["Queue Task<br/>Project / Executor / Risk Tier"] --> Z{"Risk Triage"}
    Z -->|"Low GREEN"| G["Optional Auto-Dispatch"]
    Z -->|"Med YELLOW"| Y["Queued in READY (Manual Run)"]
    Z -->|"High RED"| R["Blocked in Top Approval Queue<br/>Requires Explicit Approval"]
    G & Y & R --> W1["Antigravity<br/>Isolated Worktree Code"]
    G & Y & R --> W2["Gemini Desktop<br/>0-Token Deterministic Script"]
    G & Y & R --> W3["AI Studio / Vertex<br/>$10 Credit Priority"]
    G & Y & R --> W4["Colab L4 GPU<br/>Heavy Compute Scripts"]
    W1 & W2 & W3 & W4 --> OUT["Delivery Center<br/>Preview / Reveal in Finder / Diff Merge"]
```

| Workload | Executor | Compute Pool | Delivery |
|---|---|---|---|
| Code edits, bug fixes, tests, single-file HTML | `Antigravity Isolated Code` | Antigravity (Gemini / Claude) | Isolated `worktree` branch with diff approval before merging to `main` |
| Research, topic summaries, comparisons | `Gemini Desktop Research` | Local `Gemini.app` | Opens a fresh chat, waits deterministically, saves Markdown |
| Full-repo audits, long-context analysis | `AI Studio Audit` | $10/mo GCP Credits | 11 selectable models with 95% hard budget stop |
| Model runs, OCR, media processing, heavy scripts | `Colab L4 GPU` | 200 CU/mo Colab | Remote run with saved logs and mandatory auto-stop |

---

## 4. Design Decisions & Operational Notes

1. **Deterministic `Gemini.app` script instead of LLM-driven browser GUI exploration**
   Letting an LLM inspect screenshots and click through a web UI burns 50+ steps and nearly 1M tokens for a short answer. Driving local `Gemini.app` via `scripts/gemini_desktop_ask.py` (New Chat -> input -> poll -> Copy) reduces orchestration overhead by ~50x while reusing the native desktop sign-in.
2. **Local SQLite as source of truth, Google Drive `INBOX.md` as best-effort mirror**
   Background writes directly to macOS Google Drive FileProvider mounts frequently trigger `Errno 11` deadlocks. Writing first to `state/fleet.sqlite` and mirroring to Drive on a best-effort basis keeps task creation reliable.
3. **Isolated `worktree` branches and 3-tier risk governance**
   Read-only docs and demos (`GREEN`) can run under Low-Risk Auto-Dispatch. Code changes (`YELLOW`) execute in isolated branches without touching `main`. Tasks matching destructive keywords (delete, cleanup, rename, production deploy) or explicitly marked `RED` require approval before starting.
4. **Separate AI-eligible vs. welcome GCP credits with a 95% hard stop**
   GCP accounts often mix infrastructure-only credits with AI-eligible credits. The headless probe separates them, alerts at 50/80/90%, and hard-stops Paid API calls at 95% without unlinking billing. Budget caps, model selectors, and Apprise webhook URLs live in the **Settings** modal:

![Settings modal: budget caps, AI Studio / Vertex model selectors, and Apprise webhook configuration](./docs/assets/cockpit-settings-v4.png)

5. **Hollow `Agent Desktop` dot in the status dock is normal under `launchd`**
   macOS TCC Accessibility permissions are scoped per host process, so the background daemon may report unavailable while terminal runs work. Grant permissions via `agent-desktop permissions --guide` only when using `Gemini.app` automation.
6. **Tab-aware SSE refresh cadence**
   Passive SSE refreshes run every 3 minutes on `Overview / ROI` and every 8 seconds on `Approvals`. When an Antigravity task pauses on an IDE permission prompt, the cockpit flags it within 8 seconds and can push alerts via macOS notifications, Feishu, or Telegram.

---

## 5. Telemetry Sources & Optional Pipelines

The fourth tab, **System & Projects**, lists optional pools, GCP credit breakdown, and registered `AI-Projects` repositories:

![System & Projects: GCP credit breakdown, advisor recommendations, and AI-Projects matrix](./docs/assets/cockpit-system-v4.png)

| Metric | Source | Notes |
|---|---|---|
| Antigravity Gemini / Claude | Local Language Server RPC | Live 5h and 7d percentages plus reset clocks |
| 7d ROI & Usage Heatmaps | `agy-lens` / optional `agy-powertools` | API-equivalent USD value vs. $19.99/mo |
| Colab GPU (200 CU) | `colab usage` CLI | Remaining CU and active runtime count |
| GCP Credits ($10/mo) | Headless Playwright Billing probe | Separates AI-eligible vs. welcome credits, auto FX to USD |
| AI Studio Daily Pool | Pacific midnight countdown | No official remaining-quota API; shows reset timer |
| Drive Storage & optional Flow | `shutil.disk_usage` / `gflow` CLI | Flow stays in `System & Projects` until signed in |

Optional pipelines:
- **Google Drive Shared Memory Bus**: Mount `AI-Projects/<project>/` (`00_CODEBASE_SNAPSHOT.md`, `INBOX.md`, `04_DELIVERY/`) with a local `post-commit` hook so `Gemini.app` and AI Studio always have fresh repo snapshots. See [Setup Guide](./docs/SETUP-FROM-SCRATCH.md).
- **State-Driven 5h Wakeup**: Pre-starts idle daytime 5h windows automatically with a 4.5h cooldown.
- **Notifications**: Configure any Apprise URL (`feishu://...`, `tgram://...`, `bark://...`) in Settings for stall, completion, and budget alerts.

---

## 6. CLI Cheatsheet & Further Reading

```bash
pro service restart                  # Restart background daemon (or ./bin/fleet)
pro service status                   # Check daemon status
pro daemon                           # Run in foreground
pro status                           # Print pool status and routing verdict
pro wakeup                           # Start idle Antigravity 5h window
pro sync-gcp-credits                 # Headless sync of active GCP credits
pro colab-run --gpu L4 script.py     # Run on Colab L4 with mandatory auto-stop
pro doctor                           # Verify local runtime and CLI health
./macos_menubar/build.sh --launch    # Build and launch macOS Menu Bar widget
```

- [Architecture](./docs/ARCHITECTURE.md)
- [Setup Guide](./docs/SETUP-FROM-SCRATCH.md)
- [UI Spec](./docs/UI-REDESIGN-IOS27.md)

> Adapted from [IMYin/google-ultra-maximizer](https://github.com/IMYin/google-ultra-maximizer) under the MIT License, keeping `PLAN_TIER=ultra` compatibility.
