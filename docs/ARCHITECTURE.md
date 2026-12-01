# Architecture (`Google AI Pro Dashboard`)

Designed around **Deep Modules** and **Control-Loop Observability**: keep the local Python runtime zero-dependency and thin, execute coding directly inside **native Antigravity 2.0**, offload heavy compute to **Colab L4 GPU**, **AI Studio Web (1M context)**, and **GCP / Vertex AI**, and present every pool in a single-screen **macOS System Monitor × iOS 27 Liquid Glass** cockpit.

## System Topology

```mermaid
flowchart TB
    subgraph Native["Native Antigravity 2.0 & External Wheels"]
        AGY["Antigravity 2.0\n(Dual 5h + 7d Pools)"]
        LENS["Agy Lens\n(Local 7d API-Equivalent ROI)"]
        AD["Agent Desktop\n(macOS AX Tree Automation)"]
        CLI["Colab CLI + Flow + GCP Probe"]
    end

    subgraph Control["Local Control Plane (127.0.0.1:7788)"]
        DAEMON["fleet_hub/daemon.py\n(INBOX Watcher + Cache Warmer)"]
        TELEM["fleet_hub/telemetry.py\n(Live Multi-Pool Probes)"]
        ADV["fleet_hub/burn_advisor.py\n(Pro $19.99 ROI & Routing)"]
        UI["fleet_hub/cockpit_ui.py\n(iOS 27 Liquid Glass + /assets/lg/*)"]
        DB[("state/fleet.sqlite\n(Tasks, Snapshots, CSRF)")]
    end

    subgraph CloudBus["Cloud Offload & Guardrails"]
        GDRIVE["Google Drive Shared Memory Bus\n(AI-Projects / .ai Symlink / Snapshot)"]
        AISTUDIO["AI Studio Web\n(Daily Free 1M Context)"]
        COLAB["Colab L4 GPU\n(200 CU + Mandatory Auto-Stop)"]
        VERTEX["GCP / Vertex AI\n($10 Credits + 99% Budget Guard)"]
    end

    AGY --> TELEM
    LENS --> TELEM
    AD --> TELEM
    CLI --> TELEM
    TELEM --> DB
    DB --> ADV
    ADV --> UI
    DAEMON <--> GDRIVE
    GDRIVE <--> AISTUDIO
    Control --> COLAB
    Control --> VERTEX
```

## Module Map

| Module | Primary Responsibility |
|---|---|
| `fleet_hub/config.py` | Hot-reloaded `secrets.env` (`chmod 600`), `PLAN_TIER=pro|ultra` presets, `AI-Projects` Google Drive auto-discovery |
| `fleet_hub/telemetry.py` | Live probe orchestration for Antigravity, Colab CU, Flow credits, Drive storage, AI Studio countdown, and GCP billing credits |
| `fleet_hub/gcp_credits_probe.py` | Headless Playwright probe for GCP Billing Credits with automatic non-USD (`JPY`, `EUR`, etc.) FX conversion to USD |
| `fleet_hub/burn_advisor.py` | Routing verdict (`balanced` / `5h_harvest` / `conserve_weekly`), `$19.99` ROI calculation, and actionable pool recommendations |
| `fleet_hub/cockpit.py` | Localhost HTTP server (`127.0.0.1:7788`), CSRF-protected `/api/*` endpoints, and `/assets/lg/*` static asset serving |
| `fleet_hub/cockpit_ui.py` | Zero-scroll iOS 27 Liquid Glass UI with 3 segmented views (`Overview / Approvals / System & Projects`), `?privacy=1`, and `?lang=zh|en` |
| `fleet_hub/static/lg/` | Zero-dependency native Liquid Glass runtime (`liquid-glass.js`, `segmented.js`, `press-motion.js`, `edge-light.js`, `native-backdrop.js`) |
| `fleet_hub/colab_runner.py` | Fail-safe `pro colab-run` wrapper enforcing `colab stop` in `try/finally` and appending CU logs to `logs/colab_cu_ledger.csv` |
| `fleet_hub/worktree.py` | Isolated Git worktree manager, `_REGISTRY.md` parser, Red-Zone `pre-push` hook guard, and approval merge workflow |
| `fleet_hub/account_switch.py` | Clean `pro switch-account` helper clearing cached per-account telemetry snapshots and cookies without touching code |
| `fleet_hub/notifier.py` | Passive push notifications via Apprise / Telegram webhooks |
| `fleet_hub/updater.py` | GitHub release/branch update checker and safe `--ff-only` self-updater |

## Design Invariants

1. **Zero-Fake Telemetry**: Every metric comes from a live local RPC, CLI, or headless billing probe; unavailable optional pools collapse into the `System & Projects` activation list.
2. **Strict Privacy & Open-Source Hygiene**: Personal credentials, paths, and cookies stay in `~/.config/google-pro-dashboard/` or local `.git/info/exclude`; guarded by `test_open_source_hygiene_no_personal_literals`.
3. **Pro-Mode Brand Isolation**: In default `PLAN_TIER=pro` mode, zero legacy Ultra branding leaks into rendered HTML; guarded by `test_pro_mode_has_zero_ultra_branding_and_visual_meters`.
