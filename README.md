# Google AI Pro Dashboard (`Fleet-Hub v3.0 Pro Edition`)

> A local compute telemetry & routing cockpit tailored for **Google AI Pro ($19.99/mo)** subscribers. Adapted from [IMYin/google-ultra-maximizer](https://github.com/IMYin/google-ultra-maximizer) under the MIT License, keeping full `PLAN_TIER=ultra` compatibility.

[中文完整指南](./README.zh-CN.md) | [Architecture](./docs/ARCHITECTURE.md) | [iOS 27 UI Spec](./docs/UI-REDESIGN-IOS27.md) | [Setup Guide](./docs/SETUP-FROM-SCRATCH.md) | [V2 Roadmap](./docs/ROADMAP-V2.md)

### Live Cockpit (iOS 27 Liquid Glass Dark Theme, `?privacy=1` enabled)

![Google AI Pro Dashboard Live Screenshot](./docs/assets/cockpit-pro-ios27.png)

---

## One-Click AI Deployment Prompt

Paste the prompt below into Antigravity, Claude Code, or Codex to deploy from scratch automatically:

```text
Please deploy and start https://github.com/CXC0515/google-pro-dashboard for me:
1. Clone the repository and verify Python >= 3.11.
2. Run `./scripts/bootstrap.sh --with-wheels --with-skills` and start the background daemon (`pro service install && pro service restart` or `pro daemon`).
3. On macOS with swiftc installed, run `./macos_menubar/build.sh --launch` to launch the native Menu Bar widget (`G` = Gemini 5h pool remaining %, `C` = Claude 5h pool remaining %).
4. Run `pro doctor` and `python3 -m unittest discover -s tests -v` to verify everything passes, then give me http://127.0.0.1:7788.
5. Pause and prompt me whenever interactive browser login (Colab / GCP / Flow) or macOS permission approval is needed.
```

---

## 1. What It Does

A single **Google AI Pro ($19.99/mo)** plan includes multiple independent compute pools that do not compete for the same quota:
- **Local Antigravity Coding Pools**: Gemini and Claude each have an independent 5h rolling window plus a 7d weekly pool.
- **Google Colab GPU**: 200 CU/month (~100+ hours on an L4 GPU) for heavy scripts, benchmarks, and batch rendering.
- **Google Cloud Credits**: $10/month recurring billing credit usable for Paid Gemini API, Vertex AI, or lightweight Cloud Run services.
- **AI Studio Web**: Daily-resetting 1M-token free pool for whole-repo code review, long docs, and video/audio audits.
- **Google Drive Storage** and optional **Flow Credits**.

This repository serves a zero-dependency **macOS System Monitor × iOS 27 Liquid Glass** dashboard at `http://127.0.0.1:7788` so you can inspect every pool at a glance and route work automatically.

---

## 2. Dashboard Walkthrough & Telemetry Transparency

- **Top Floating Island**: Segmented navigation (`Overview / ROI & Dispatch / Approvals / System & Projects`) powered by native `/assets/lg/*` refraction, plus Refresh (`R`), Settings (`S`), Privacy Mask (`?privacy=1`), Language (`?lang=en|zh`), and persistent Light/Dark theme toggle.
- **ROI & Dispatch Tab**: 14-day cumulative ROI curve with `$19.99` break-even line and daily spend bars from `agy-lens`, plus one-click Compute Dispatch cards (Colab L4 offload, clean account switch, Vertex AI emergency re-enable, 5h wakeup, and GCP sync).
- **Overview Tab**:
  - **Dual 140px Concentric Gauges**: Outer ring = 5h rolling quota, inner ring = 7d weekly quota.
  - **Routing Verdict & $19.99 ROI Card**: Recommended coding/triage model chips (click to copy), 7d API-equivalent value bar from `Agy Lens` (`1×` break-even marker), and one-click `Wake 5h Pool`.
  - **Adaptive 4/5-Tile Compute Widgets**: Colab GPU, GCP Credits (auto USD conversion for non-USD billing accounts like `JPY` + one-click sync), Drive Storage, AI Studio daily countdown ring, plus Flow automatically when connected.
  - **Bottom Status Dock**: Live status pills for `Antigravity`, `Agy Lens`, `Agent Desktop` (macOS Accessibility tree CLI; shows hollow dot under `launchd` due to per-app macOS TCC scoping — verify in terminal via `agent-desktop status`), and `Alerts` (Apprise webhook notifications), plus one-click GitHub update check.
- **Approvals Tab**: Worktree merge review tickets and task history (empty until background tasks are submitted via `pro register-delivery`).
- **System & Projects Tab**: Optional pools ready to activate, active GCP grants & expiry table, Pro Burn Advisor recommendations, and the `AI-Projects` matrix loaded from `_REGISTRY.md`.

| Pool | Live Data Source | Notes |
|---|---|---|
| Antigravity Gemini / Claude | Local Antigravity Language Server RPC | Real 5h + 7d remaining percentages and reset clocks |
| 7d ROI Energy Meter | Local `agy-lens` usage ledger | 7-day API-equivalent USD value divided by $19.99 |
| Colab GPU (200 CU) | `colab usage` CLI | Live remaining CU and active runtime count |
| GCP Credits ($10/mo) | Headless Playwright GCP Billing table probe | Active grant count, remaining/used, expiry, auto FX to USD |
| Drive Storage | Local mount / `shutil.disk_usage` | Available and total capacity |
| AI Studio Daily Pool | Pacific midnight reset countdown | No remaining-quota API exists; displays honest reset timer |
| Flow Credits (optional) | `gflow` CLI probe | Stays collapsed until signed in, then promotes to tile #5 |
| Heatmap / Health / Dual Donuts | Optional local `agy-powertools` per-request probe | Dynamic 371-cell blue heatmap (`Token / Requests / Cost`), 32-bin model health timeline, dual distribution donuts; falls back to `agy-lens` when absent |

### Native One-Click Dispatch & 3-Tier Risk Governance
Inside `#approval` (`http://127.0.0.1:7788/#approval`), the cockpit connects directly to the local Antigravity 2.0 `ConversationService` (no T3 Code proxy, no extra API key):
- **Low Risk (`GREEN` / Auto-Dispatch)**: Pure docs, interactive HTML, or read-only research written to `04_DELIVERY/`. Toggle **Low-Risk Auto-Dispatch** ON to auto-dispatch incoming `INBOX.md` tasks with `Flash`.
- **Medium Risk (`YELLOW`)**: Code changes queue in `READY` until you pick `Flash / Pro` and click **Run Now**; completed worktree deliveries surface in the top approval cards for diff review before `git merge --no-ff`.
- **High Risk (`RED` / Dual Gate)**: Sensitive tasks surface immediately in the top approval cards requiring explicit **Approve & Run** before execution starts.
- **Direct Preview & Reversible Archive**: Rows with `04_DELIVERY/` artifacts expose a one-click **Preview** button (`/api/delivery/...`), alongside right-aligned **Archive** and a collapsible drawer with **Restore**.

---

## 3. Quick Start (0 to 1)

Requires **Python >= 3.11**.

```bash
git clone https://github.com/CXC0515/google-pro-dashboard.git
cd google-pro-dashboard

# Minimal (stdlib only)
./scripts/bootstrap.sh --minimal

# Recommended Pro stack (agy-lens + 5h wakeup + apprise + skills)
./scripts/bootstrap.sh --with-wheels --with-skills

# Full install + background daemon service
./scripts/bootstrap.sh --all --start-service
```

Open **http://127.0.0.1:7788**. Daily operations:

```bash
pro service restart                  # Restart background daemon (or ./bin/fleet service restart)
pro daemon                           # Run in foreground if not installed as a service
pro status                           # Live pool status & routing verdict
pro wakeup                           # Start idle Antigravity 5h clock early
pro sync-gcp-credits                 # Headless sync of active GCP billing credits
pro colab-run --gpu L4 script.py     # Fail-safe Colab L4 runner with mandatory auto-stop
pro switch-account --plan pro        # Clear cached snapshots & cookies when switching accounts
pro doctor                           # Check local runtime and external tool health
./macos_menubar/build.sh --launch    # Native macOS Menu Bar widget (`G` = Gemini 5h %, `C` = Claude 5h %)
```

---

## 4. Two Automation Pipelines

### 4.1 Google Drive Shared Memory Bus (Zero-Copy AI Studio Web Reviews)
1. Install **Google Drive for Desktop** and **click Skip** on the computer folder backup step (never sync `.git` or `node_modules`).
2. Create `My Drive/AI-Projects/` with `_REGISTRY.md` and per-project folders containing `00_CODEBASE_SNAPSHOT.md`, `01_ARCHITECTURE.md`, `02_HANDOFF.md`, `INBOX.md`, and `04_DELIVERY/`.
3. Symlink `.ai` inside your local repo and ignore it locally via `.git/info/exclude`:
   ```bash
   ln -s ~/Library/CloudStorage/GoogleDrive-<email>/My\ Drive/AI-Projects/<project> /path/to/<project>/.ai
   echo ".ai" >> /path/to/<project>/.git/info/exclude
   ```
4. Add a local `.git/hooks/post-commit` hook that packs `git ls-files` into `.ai/00_CODEBASE_SNAPSHOT.md` and updates `_REGISTRY.md` automatically after every commit. In AI Studio Web, attach `00_CODEBASE_SNAPSHOT.md` from Drive for full-codebase reviews.

### 4.2 GCP $10 Credits × Vertex AI 99% Budget Guard (No Billing Unlink)
1. Claim your monthly $10 credit via [Google Developer Program](https://developers.google.com/program) or [Google AI Studio](https://aistudio.google.com/) and link it to a Cloud Billing account (no external promo code required).
2. Authenticate `gcloud`, link your project, enable Vertex AI & guard APIs, and create a gross-spend monthly budget (`--credit-types-treatment=exclude-all-credits`, e.g. `10USD` or `1500JPY`) with 50% / 80% / 95% / 99% email alerts + Pub/Sub topic `vertex-budget-guard`.
3. Deploy a minimal-privilege Gen2 Cloud Function that disables `aiplatform.googleapis.com` at `>= 99%` (keeping billing linked), plus a Cloud Scheduler job on the 1st of each month (`5 0 1 * *`) to re-enable `aiplatform.googleapis.com` automatically.
4. **Emergency manual re-enable command** (if triggered mid-month):
   ```bash
   gcloud services enable aiplatform.googleapis.com --project=<YOUR_PROJECT_ID>
   ```

---

## 5. Common Pitfalls

| Pitfall | Recommended Practice |
|---|---|
| Trying to double quota via Family Group | Antigravity quota is shared across the family; Colab & GCP credits are primary-account only. Use independent Pro accounts + `pro switch-account`. |
| Backing up `.git` repos via Google Drive | Always click Skip on computer folder sync; symlink only `.ai` for clean snapshots and Markdown handoffs. |
| Missing `--credit-types-treatment=exclude-all-credits` | Without it, promotional credits zero out net spend and budget alerts never fire before credits are exhausted. |
| Unlinking billing on budget hit | Unlinking breaks all services and requires manual relinking next month; disable only `aiplatform.googleapis.com` at 99% and auto-re-enable on the 1st. |
| macOS `launchd` `Errno 11` reading Drive `INBOX.md` | Grant Full Disk Access to your real `python3` binary (`open -R "$(python3 -c 'import os,sys;print(os.path.realpath(sys.executable))')"`) and run `pro service restart`. |

---

## 6. Tests & License

```bash
python3 -m unittest discover -s tests -v
bash -n scripts/bootstrap.sh
```

[MIT License](./LICENSE)
