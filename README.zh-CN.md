# Google AI Pro Dashboard (`Fleet-Hub v3.0 Pro Edition`)

> 本项目基于 MIT 开源项目 [IMYin/google-ultra-maximizer](https://github.com/IMYin/google-ultra-maximizer) 改造，保留上游 MIT `LICENSE` 与全部核心探针能力，专门面向 **Google AI Pro（\$19.99/月）** 进行配额校准、配置解耦与安全增强，同时保留 `PLAN_TIER=ultra` 向上兼容。

[English README](./README.md) | [系统架构](./docs/ARCHITECTURE.md) | [从零搭建手册](./docs/SETUP-FROM-SCRATCH.md) | [工程技能精华](./docs/MATTPOCOCK-SKILLS-PLAYBOOK.md)

---

## Pro 版做了哪些核心改造

1. **Pro 档默认基数与双档自适应（`PLAN_TIER=pro|ultra`）**
   - 默认 `PLAN_TIER=pro`：自动匹配 **\$19.99/月** 回本分母、**200 CU/月** Colab GPU 基数、**1,000 积分/月** Flow 基数、**\$10/月** GCP 赠金账本（可跨月累积，优先留给 VPS / Cloud Storage / 高价值 API，不自动乱烧）。
   - 告警与参谋建议全部改为**百分比阈值**，不再因 Ultra 固定门槛导致 Pro 提示失真。
   - 若未来升级 Ultra，只需把本地 `secrets.env` 中改为 `PLAN_TIER=ultra` 即可无缝切换。
2. **Colab 自动关火开关（`pro colab-run`）**
   - 用 Python `try / finally` 包裹官方 `google-colab-cli`，无论云端任务正常结束、报错还是中断，都**强制拉取产物 + 强制执行 `colab stop` 停表**，并记录耗时与 CU 消耗到 `logs/colab_cu_ledger.csv`。
3. **换电脑 / 换 Google 账号彻底解耦（`pro switch-account`）**
   - 公开仓库只放通用代码与 `.env.example` / `rules.example.json` 模板，所有密钥、Cookie、本地路径均留在 `~/.config/google-pro-dashboard/`（`chmod 600`）。
   - 换号时跑一条 `pro switch-account --plan pro`，一键清理旧账号快照与 Cookie 缓存，不碰任何代码文件。
4. **模块化安装脚本（`scripts/bootstrap.sh`）**
   - 外部轮子按需选装：`--with-wheels`（`agy-lens` 回本统计、`antigravity-usage` 5h 池唤醒、`apprise` 手机推送）、`--with-agent-desktop`（macOS 桌面自动化）、`--with-skills`（看板技能）、`--with-mattpocock`（可选工程技能，默认不覆盖你现有全局规则）。

---

## 快速部署（换机 5 分钟复现）

```bash
git clone https://github.com/CXC0515/google-pro-dashboard.git
cd google-pro-dashboard

# 1. 极简启动（零外部依赖，仅需 Python >= 3.11）
./scripts/bootstrap.sh --minimal

# 2. 推荐 Pro 完整组合（含 agy-lens 回本统计 + antigravity-usage 5h 唤醒 + apprise 推送）
./scripts/bootstrap.sh --with-wheels --with-skills

# 3. 如需 macOS 桌面操控与后台常驻
./scripts/bootstrap.sh --all --start-service
```

启动前台驾驶舱：
```bash
pro daemon
# 浏览器打开 http://127.0.0.1:7788
```

常用命令：
- `pro status` / `pro status --privacy`：查看各算力池实时余量与路由建议
- `pro wakeup`：主动触发 Antigravity 5h 滚动窗口时钟
- `pro sync-gcp-credits`：无头读取 GCP 账单生效赠金与到期日
- `pro colab-run --gpu L4 <script.py>`：带自动关火和 CU 记账的 Colab 执行器（支持 `--dry-run` 预览）
- `pro switch-account --plan pro`：切换 Google 账号前一键清理旧账号缓存
- `pro doctor`：体检本机 Antigravity 与各外部轮子状态

---

## 同步上游更新（Upstream Sync）

```bash
git remote add upstream https://github.com/IMYin/google-ultra-maximizer.git 2>/dev/null || true
git fetch upstream
```

---

## 测试与开源许可

```bash
python3 -m unittest discover -s tests -v
bash -n scripts/bootstrap.sh
```

[MIT License](./LICENSE)（保留原作者版权声明）
