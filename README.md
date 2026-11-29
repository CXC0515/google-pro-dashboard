# Google AI Pro Dashboard (`Fleet-Hub v3.0 Pro Edition`)

> Adapted from [IMYin/google-ultra-maximizer](https://github.com/IMYin/google-ultra-maximizer) under the MIT License. Tailored for **Google AI Pro (\$19.99/mo)** with automatic tier presets (`PLAN_TIER=pro|ultra`), fail-safe Colab auto-stop (`pro colab-run`), clean account switching (`pro switch-account`), and modular bootstrapping.

[中文文档](./README.zh-CN.md) | [Architecture](./docs/ARCHITECTURE.md) | [Setup Guide](./docs/SETUP-FROM-SCRATCH.md)

## Quick Start

```bash
git clone https://github.com/CXC0515/google-pro-dashboard.git
cd google-pro-dashboard

# Minimal (Python >= 3.11 stdlib only)
./scripts/bootstrap.sh --minimal

# Recommended wheels (agy-lens + antigravity-usage + apprise) + dashboard skills
./scripts/bootstrap.sh --with-wheels --with-skills

# Start cockpit on http://127.0.0.1:7788
pro daemon
```

## Key Pro-Edition Additions

- **Tier-aware presets (`PLAN_TIER=pro|ultra`)**: Pro defaults to `\$19.99/mo` ROI baseline, `200 CU/mo` Colab, `1,000` Flow credits, and `\$10/mo` GCP credits (preserved for VPS / Cloud Storage / high-value API usage).
- **Fail-safe Colab runner (`pro colab-run`)**: Wraps `google-colab-cli` in `try/finally` to always call `colab stop` and log CU usage to `logs/colab_cu_ledger.csv`.
- **Clean account switch (`pro switch-account`)**: Clears cached per-account telemetry snapshots and headless cookies without touching repository code.
- **Decoupled personal rules**: Customize red-zone and routing keywords locally via `~/.config/google-pro-dashboard/rules.local.json` (see `rules.example.json`).

## Tests & License

```bash
python3 -m unittest discover -s tests -v
bash -n scripts/bootstrap.sh
```

[MIT License](./LICENSE)
