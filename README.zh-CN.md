# Google AI Pro Dashboard (`Fleet-Hub v3.0 Pro Edition`)

> 一套面向 **Google AI Pro（$19.99/月）** 订阅者的本地算力监控与调度驾驶舱（基于 MIT 开源项目 [IMYin/google-ultra-maximizer](https://github.com/IMYin/google-ultra-maximizer) 改造，保留上游 MIT `LICENSE` 与 `PLAN_TIER=ultra` 向上兼容）。

[English README](./README.md) | [系统架构](./docs/ARCHITECTURE.md) | [iOS 27 视觉设计方案](./docs/UI-REDESIGN-IOS27.md) | [从零搭建手册](./docs/SETUP-FROM-SCRATCH.md) | [V2 演进路线图](./docs/ROADMAP-V2.md)

### 实机驾驶舱（iOS 27 Liquid Glass 深色模式，已开启 `?privacy=1` 脱敏）

![Google AI Pro Dashboard 实机界面](./docs/assets/cockpit-pro-ios27.png)

---

## AI 一键部署 Prompt（直接复制给你的 AI 助手即可从 0 到 1 装好）

把下面这段话直接发给你的 Antigravity / Claude Code / Codex，它会自动完成克隆、依赖检查、后台服务启动和菜单栏编译：

```text
请帮我部署并启动 https://github.com/CXC0515/google-pro-dashboard ：
1. 克隆仓库到本地项目目录并确认本机 Python >= 3.11；
2. 运行 `./scripts/bootstrap.sh --with-wheels --with-skills` 完成安装并注册后台服务（或运行 `pro service install && pro service restart`）；
3. 如果本机是 macOS 且有 swiftc，运行 `./macos_menubar/build.sh --launch` 启动顶部菜单栏常驻小组件（其中 `G` 表示 Gemini 5h 池余量，`C` 表示 Claude 5h 池余量）；
4. 执行 `pro doctor` 与 `python3 -m unittest discover -s tests -v` 验收，然后告诉我打开 http://127.0.0.1:7788 即可使用。
5. 过程中如需要我登录 Google 账号（Colab / GCP / Flow）或点系统权限授权，停下来提示我操作。
```

---

## 1. 这是干什么的？

订阅 Google AI Pro（$19.99/月）后，后台其实同时开通了多个**独立计费、互不抢额度**的算力池：
- **本地 Antigravity 编程池**：主力写代码、多文件重构与测试（Gemini 与 Claude 各自拥有独立的 5h 滚动窗口 + 7d 周池）；
- **Google Colab GPU**：每月 200 CU（约 100+ 小时 L4 显卡），适合跑重脚本、评测与批量渲染；
- **Google Cloud 赠金**：每月 $10 官方账单抵扣额度，可用于付费 Gemini API、Vertex AI 或轻量云服务；
- **AI Studio 网页端**：每日重置的独立免费百万上下文池，适合全量代码审阅、长文与音视频分析；
- **Google Drive 云盘存储**与可选 **Flow 积分**。

本项目在本地 `http://127.0.0.1:7788` 起一个零外部依赖的 **macOS 系统监控 × iOS 27 Liquid Glass** 网页驾驶舱，把所有池子的实时水位、回本倍数、调度决策、防空转脚本与审批流收进一屏。

---

## 2. 界面上每个区域分别是什么？

### 顶栏（悬浮液态玻璃控制岛）
- **中间四段导航**：
  - `总览`：日常看盘首屏，3 秒扫完所有算力水位与回本进度；
  - `回本与调度`：14 天累计回本趋势曲线（含 `$19.99` 回本参考线与每日消耗柱状图）+ 一键算力调度台（Colab L4 派单、切号清缓存、Vertex AI 应急恢复、唤醒 5h 池与同步 GCP 赠金）；
  - `任务审批`：展示后台 Agent 通过隔离 Git Worktree 提交上来的待合入工单与任务历史（未派发过后台工单时为空，属正常状态）；
  - `系统与项目`：展示未接入的可选算力池激活命令、GCP 生效赠金到期明细、算力调度参谋建议，以及 `AI-Projects` 项目矩阵。
- **右上角工具组**：刷新遥测（快捷键 `R`）、校准设置（快捷键 `S`）、隐私脱敏（`?privacy=1`，遮罩金额与路径）、中英切换（`?lang=zh|en`）、明暗主题切换（默认跟随系统，手动切换后自动记忆在浏览器本地）。

### 「总览」首屏各部件说明
1. **Antigravity 双 140px 同心大表盘**：左 Gemini，右 Claude；**外环 = 5h 滚动额度，内环 = 7d 周额度**。两个 5h 池独立倒计时，一个见底时可立刻切另一个错峰使用。
2. **当下决策与 $19.99 回本能量卡**：自动给出最优编码/分诊模型（点击复制 ID）、`Agy Lens` 统计的 7 天等价 API 美元回本槽（`1×` 刻度线即回本线）与「唤醒 5h 池」按钮。
3. **云端算力 Widget 宫格（自动 4 格 / 接入 Flow 后自动 5 格）**：Colab GPU、GCP 赠金（带无头同步按钮，非美元账单自动折算 USD）、云盘存储、AI Studio 每日倒计时环、Flow 积分。
4. **底部单行状态 Dock**：
   - **`Antigravity`**：本地原生 IDE / 语言服务器连接状态与版本号；
   - **`Agy Lens`**：本地上下文与等价 API 账单统计插件，为回本能量槽提供数据；
   - **`Agent Desktop`**：Vercel Labs 开源的 macOS 辅助功能树（AX Tree）桌面操控工具。*在 `launchd` 后台服务下因 macOS TCC 权限按宿主 App 隔离，常显示为空心灰点，不影响看盘；如需桌面自动化，运行 `agent-desktop permissions --guide` 授权即可；*
   - **`推送通知`**（底层为 Apprise）：对应设置弹窗里的推送 URL（Telegram `tgram://...`、Bark `bark://...` 等），未配置时为空心灰点；
   - 右侧显示版本号与一键「检查更新」（对比 GitHub `main` 分支）。

### 算力池真实数据来源透明表（零虚标）

| 算力池 | 真实数据源 | 说明 |
|---|---|---|
| Antigravity Gemini / Claude | 本地 Antigravity Language Server RPC | 实时读取 5h 与 7d 双周期余量与重置倒计时 |
| 7d 回本能量槽（ROI） | 本地 `agy-lens` 调用账本 | 统计近 7 天真实调用折算的 API 等价美元 / $19.99 |
| Colab GPU（200 CU） | `colab usage` CLI 实测 | 实时返回剩余 CU 与活跃实例数 |
| GCP 赠金（$10/月） | Playwright 无头读取 GCP Billing Credits 表 | 真实解析生效笔数、余额、已扣与到期日，自动换算非美元币种 |
| 云盘存储 | 本地挂载盘 / `shutil.disk_usage` | 读取本机可用空间与总容量 |
| AI Studio 每日免费池 | 太平洋时间零点重置倒计时 | 每日免费额度无官方剩余量 API，故如实展示距重置倒计时 |
| Flow 积分（可选） | `gflow` CLI 探针 | 未登录时收纳进「系统与项目 → 可激活」，连上后自动升至首屏第 5 卡 |
| 用量热力图 / 健康线 / 双环分布 | 本地 `agy-powertools` 逐请求探针（可选） | 支持本轮周限额 / 今天 / 24h / 本周 / 近 30 天动态分桶与 Token / 请求 / 费用切换；未装插件时自动降级回 `agy-lens` |

### 原生一键派单与三档危险级审批闭环（零第三方代理）
在「任务审批」页（`http://127.0.0.1:7788/#approval`），驾驶舱直连本机运行中的 Antigravity 2.0 `ConversationService`（无需 T3 Code 或额外 API Key）：
- **🟢 低危（Turbo 自动）**：纯文档、教学 HTML、摘要等只输出到 `04_DELIVERY/` 的任务；开启顶部「低危 Turbo」开关后，`INBOX.md` 进单可自动派发 `Flash` 执行。
- **🟡 中危（默认半自动）**：普通代码修改停在 `READY`，人工选择 `Flash / Pro` 点「一键执行」，在隔离分支与 `worktree` 完工后自动冒进顶部「待审批工单」，审完 diff 点「批准合入」才进 `main`。
- **🔴 高危（双闸门）**：删文件、改配置/凭据等高危任务入队即直接冒进顶部「待审批工单」，必须先点「批准并执行」才允许开工。
- **产物直看与归档**：检测到 `04_DELIVERY/` 有交付 HTML/文档时，行内直接亮出「预览产物」按钮在浏览器一键打开；支持「归档」收纳与底部抽屉「取消归档」撤回，时间统一按 24 小时制北京时间展示。

---

## 3. 从 0 到 1 安装、启动与日常运维

### 3.1 安装（仅需 Python >= 3.11）

```bash
git clone https://github.com/CXC0515/google-pro-dashboard.git
cd google-pro-dashboard

# 方式 A：极简安装（零外部依赖）
./scripts/bootstrap.sh --minimal

# 方式 B：推荐 Pro 完整组合（含 agy-lens 回本统计 + 5h 唤醒 + 推送能力）
./scripts/bootstrap.sh --with-wheels --with-skills

# 方式 C：完整安装并注册 macOS / Linux 后台常驻服务
./scripts/bootstrap.sh --all --start-service
```

### 3.2 打开与重启驾驶舱

安装完成后，浏览器访问：**http://127.0.0.1:7788**

```bash
# 后台常驻服务重启（改完代码或更新后执行）
pro service restart
# 若未将 pro 加入全局 PATH，可直接用相对路径：
# ./bin/fleet service restart

# 查看后台服务状态
pro service status

# 未安装后台服务时，在终端前台直接运行
pro daemon

# 可选：一键编译并启动原生 macOS 顶部菜单栏常驻小组件（仅 ~94 KB）
# 菜单栏缩写说明：`G` = Gemini 5h 滚动池剩余百分比，`C` = Claude 5h 滚动池剩余百分比
./macos_menubar/build.sh --launch
```

### 3.3 常用命令行速查

```bash
pro status                          # 终端查看全部算力池与路由建议
pro status --privacy                # 脱敏输出（隐藏邮箱与本机路径）
pro wakeup                          # 主动唤醒 Antigravity 5h 窗口时钟
pro sync-gcp-credits                # 无头抓取 GCP 账单生效赠金与到期日
pro colab-run --gpu L4 script.py    # 丢给 Colab L4 运行并强制自动停机防空转
pro switch-account --plan pro       # 切换 Google 账号前一键清空旧账号缓存
pro doctor                          # 体检 Antigravity 与各外围工具状态
```

---

## 4. 两条核心自动化线怎么接通？

### 4.1 自动化线一：Google Drive 共享内存总线（让 AI Studio 网页版免费审全量代码）

AI Studio 网页版拥有每日免费百万上下文额度，但无法直接读取本机磁盘。通过 Google Drive 软链接搭建「共享内存总线」，即可实现零复制粘贴联动：

1. **安装并登录 Google Drive for Desktop**（https://www.google.com/drive/download/ 或 `brew install --cask google-drive`）。
   - **关键避坑**：首次引导弹出「选择要从计算机同步的文件夹（Documents / Desktop / Downloads）」时，**务必点击「跳过」**！绝不要把带 `.git` 或 `node_modules` 的整个代码目录塞进电脑备份，否则云盘同步会损坏 Git 索引。
2. **在云盘建立 `AI-Projects` 总线目录**（挂载路径通常为 `~/Library/CloudStorage/GoogleDrive-<你的邮箱>/我的云端硬盘/AI-Projects`）：
   - 总表 `_REGISTRY.md`：登记接入的项目，驾驶舱「系统与项目 → 项目矩阵」直接读取此表（第 4 列为摘要，可随时手动编辑）。
   - 每个项目目录 `<项目名>/` 下保留 5 个标准槽位：
     - `00_CODEBASE_SNAPSHOT.md`：干净源码单文件快照（供 AI Studio 网页版点一下即可全量审阅代码）
     - `01_ARCHITECTURE.md`：项目架构与开发规范
     - `02_HANDOFF.md`：当前进度交接
     - `INBOX.md`：收件箱（按 `## [YYYY-MM-DD] 标题` 写入需求或 AI Studio 审阅意见，驾驶舱后台 `daemon.py` 会自动扫描分诊）
     - `04_DELIVERY/`：大体积交付物、视频、PDF、数据集
3. **在本地项目建 `.ai` 软链接并做 Git 本地忽略**：
   ```bash
   ln -s ~/Library/CloudStorage/GoogleDrive-<你的邮箱>/我的云端硬盘/AI-Projects/<项目名> /path/to/<项目名>/.ai
   echo ".ai" >> /path/to/<项目名>/.git/info/exclude
   ```
   *使用 `.git/info/exclude` 仅在本机生效，不会污染公开仓库的 `.gitignore`，也不会泄露个人邮箱路径。*
4. **挂本地 `post-commit` 钩子实现零手动更新**：
   - 在项目 `.git/hooks/post-commit` 放入轻量 Python 钩子，每次 `git commit` 自动将 `git ls-files` 跟踪的干净源码打包刷新到 `.ai/00_CODEBASE_SNAPSHOT.md`，并把最新提交摘要和日期自动写回 `AI-Projects/_REGISTRY.md`。
   - 需要审代码时，打开 https://aistudio.google.com 点 `+` → 从 Google 云端硬盘选 `00_CODEBASE_SNAPSHOT.md` 即可直接开审。
5. **macOS 后台自动监听 `INBOX.md` 权限提示**：
   - 守护进程每 8 秒监听 `AI-Projects/*/INBOX.md`。若在 macOS 上遇到后台日志出现 `Errno 11 Resource deadlock avoided`，说明 `launchd` 拉起的 `python3` 尚未获得 `~/Library/CloudStorage/` 读取权限：执行 `open -R "$(python3 -c 'import os,sys;print(os.path.realpath(sys.executable))')"` 将真实 `python3` 二进制拖入「系统设置 → 隐私与安全性 → 完全磁盘访问权限」并重启服务即可。

### 4.2 自动化线二：GCP $10 赠金 × Vertex AI 软硬结合防超支护栏

Google AI Pro 主订阅账号每月附赠 $10 Google Cloud 赠金（无需找外部兑换码）：
1. **领取赠金**：登录 Pro 主账号，前往 **Google Developer Program**（https://developers.google.com/program ）或在 **AI Studio**（https://aistudio.google.com/ ）按引导一键领取并绑定到 Google Cloud 结算账号；在 https://console.cloud.google.com/billing/credits 核实生效赠金。
2. **安装并授权 `gcloud`**：
   ```bash
   brew install --cask google-cloud-sdk
   gcloud auth login && gcloud auth application-default login
   ```
3. **绑定项目并开启 Vertex AI 与护栏 API**：
   ```bash
   gcloud config set project <YOUR_PROJECT_ID>
   gcloud billing projects link <YOUR_PROJECT_ID> --billing-account=<YOUR_BILLING_ACCOUNT_ID>
   gcloud auth application-default set-quota-project <YOUR_PROJECT_ID>
   gcloud services enable aiplatform.googleapis.com billingbudgets.googleapis.com cloudbilling.googleapis.com pubsub.googleapis.com cloudfunctions.googleapis.com run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com eventarc.googleapis.com cloudscheduler.googleapis.com serviceusage.googleapis.com --project=<YOUR_PROJECT_ID>
   ```
4. **搭建「软通知 + 99% 硬停 Vertex AI + 月初自动恢复」闭环**（不解绑结算账号，下月免手动重绑）：
   - **创建 Pub/Sub 主题与毛消耗预算**（币种须与结算账号一致，美元填 `10USD`，日元填 `1500JPY`；**务必加 `--credit-types-treatment=exclude-all-credits`**，否则赠金抵扣后账单为 0 永远不会触发告警）：
     ```bash
     gcloud pubsub topics create vertex-budget-guard --project=<YOUR_PROJECT_ID>
     gcloud billing budgets create \
       --billing-account=<YOUR_BILLING_ACCOUNT_ID> \
       --billing-project=<YOUR_PROJECT_ID> \
       --display-name="Vertex AI Pro Monthly Guard" \
       --budget-amount=10USD \
       --calendar-period=month \
       --filter-projects=projects/<YOUR_PROJECT_NUMBER> \
       --credit-types-treatment=exclude-all-credits \
       --threshold-rule=percent=0.50,basis=current-spend \
       --threshold-rule=percent=0.80,basis=current-spend \
       --threshold-rule=percent=0.95,basis=current-spend \
       --threshold-rule=percent=0.99,basis=current-spend \
       --notifications-rule-pubsub-topic=projects/<YOUR_PROJECT_ID>/topics/vertex-budget-guard
     ```
   - **99% 硬拉闸**：部署最小权限专用服务账号的 Gen2 Cloud Function 订阅 `vertex-budget-guard`，当 `costAmount >= 0.99 * budgetAmount` 时调用 Service Usage API 停用 `aiplatform.googleapis.com`（结算账号保持绑定不动）。
   - **每月 1 号自动恢复**：创建 Cloud Scheduler 定时任务（`5 0 1 * *`，`Asia/Shanghai`），自动 POST `https://serviceusage.googleapis.com/v1/projects/<YOUR_PROJECT_ID>/services/aiplatform.googleapis.com:enable`。
   - **月中应急手动恢复命令**（如触发 99% 拉闸后需要提前重新开启 Vertex AI）：
     ```bash
     gcloud services enable aiplatform.googleapis.com --project=<YOUR_PROJECT_ID>
     ```

---

## 5. 高频避坑速查表

| 常见坑 | 正确做法 |
|---|---|
| 试图靠家庭组共享翻倍额度 | Antigravity 编程池为全组共用，Colab 与 GCP 赠金仅主号独享；如需双份额度请使用两个独立 Pro 主号 + `pro switch-account` |
| Google Drive 勾选同步本地代码仓 | 安装引导务必点「跳过」，只通过 `.ai` 软链接同步纯文本快照、架构、交接与 `INBOX.md` |
| GCP 预算不加 `exclude-all-credits` | 默认预算扣完赠金才计费，永远不会在赠金用尽前报警；必须显式加 `--credit-types-treatment=exclude-all-credits` |
| GCP 预算直接解绑结算账号 | 解绑会导致该项目下所有服务中断且下月需手动重绑；改为 99% 仅停用 `aiplatform.googleapis.com` + 月初 1 号定时恢复 |
| `Agent Desktop` 在底栏显示灰点 | macOS TCC 权限按前台 App 隔离，后台 `launchd` 无法代查；在终端运行 `agent-desktop status` 核实即可 |

---

## 6. 开发测试与同步上游

```bash
# 运行全部 28 项单元测试（含 Pro 模式零 Ultra 残留守卫与开源隐私卫生守卫）
python3 -m unittest discover -s tests -v
bash -n scripts/bootstrap.sh

# 可选：同步上游仓库更新
git remote add upstream https://github.com/IMYin/google-ultra-maximizer.git 2>/dev/null || true
git fetch upstream
```

[MIT License](./LICENSE)（保留原作者版权声明）
