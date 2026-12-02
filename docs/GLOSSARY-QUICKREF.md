# 核心术语速查表（Glossary Quick Reference）

> 本页为 `google-pro-dashboard` 的一页式术语与模块索引，配合根目录 [GLOSSARY.md](../GLOSSARY.md) 与 [ARCHITECTURE.md](./ARCHITECTURE.md) 使用。

## 6 个核心术语与模块映射

| # | 核心术语 | 简明定义 | 对应模块路径 |
|---|---|---|---|
| 1 | **Quota Pool（算力池）** | 订阅内彼此独立、不互相抢占额度的算力/额度桶（Antigravity Gemini/Claude 5h 与 7d 双周期、Colab L4 GPU 200 CU、GCP 月度赠金、Drive 存储、AI Studio 每日免费池及可选 Flow 积分），各自维护独立重置时钟与账本。 | `fleet_hub/telemetry.py`<br>`fleet_hub/config.py`<br>`fleet_hub/db.py` |
| 2 | **Probe（只读探针）** | 零 LLM Token 消耗的只读遥测适配器，通过本地 Antigravity Language Server RPC、外部 CLI 输出或无头 Playwright 表格解析采集真实水位，遵循零虚标原则。 | `fleet_hub/agy_quota_probe.py`<br>`fleet_hub/gcp_credits_probe.py`<br>`fleet_hub/gflow_wire_probe.py`<br>`fleet_hub/bridges.py` |
| 3 | **Burn Advisor（消耗顾问与路由裁决）** | 确定性、零 Token 的路由与 ROI 决策引擎，综合各池余量、重置倒计时与 `agy-lens` 7 日等价 API 价值，输出 `balanced` / `5h_harvest` / `conserve_weekly` 建议与到期提醒。 | `fleet_hub/burn_advisor.py`<br>`fleet_hub/triage.py` |
| 4 | **Cockpit（本地液态玻璃驾驶舱）** | 监听 `127.0.0.1:7788` 的零依赖本地控制面与 iOS 27 Liquid Glass 前端，提供 CSRF 保护的 `/api/*` 接口、隐私脱敏（`?privacy=1`）、中英切换（`?lang=zh\|en`）及原生一键派单与审批台。 | `fleet_hub/cockpit.py`<br>`fleet_hub/cockpit_ui.py`<br>`fleet_hub/cockpit_charts.py`<br>`fleet_hub/cockpit_i18n.py`<br>`fleet_hub/static/lg/` |
| 5 | **Worktree & Approval Ticket（隔离工作树与审批单）** | 代码仓库改动在独立 `bot/*` 分支与隔离 Git Worktree 中完成并跑通验证，通过 `register-delivery` 提交审批单，经人工确认后由 `git merge --no-ff` 安全合入 `main` 并清理工作树。 | `fleet_hub/worktree.py`<br>`fleet_hub/approval_md.py`<br>`fleet_hub/daemon.py`<br>`bin/fleet` |
| 6 | **Risk Zone（三档风险分区）** | 按变更风险自动分诊的三层治理护栏：绿区（纯文档/独立成品交付至 `04_DELIVERY/`，可自动派单）、黄区（代码变更在隔离 Worktree 验证后人工拍板）、红区（高危或不可逆操作，由关键词规则与 `pre-push` 钩子强制拦截）。 | `fleet_hub/triage.py`<br>`fleet_hub/worktree.py`<br>`fleet_hub/sanitizer.py` |

## 常用验证命令

```bash
# 运行完整单元测试与开源卫生检查
python3 -m unittest discover -s tests -v

# 检查引导脚本语法
bash -n scripts/bootstrap.sh
```
