# Google AI Pro Dashboard (`Fleet-Hub v4.0`)

面向 **Google AI Pro（$19.99/月）** 订阅的本地算力监控与任务调度驾驶舱，运行在 `http://127.0.0.1:7788`。不依赖云端托管，不经过第三方代理，所有配置、账本和任务状态均保存在本地。

[English README](./README.md) | [系统架构](./docs/ARCHITECTURE.md) | [从零搭建手册](./docs/SETUP-FROM-SCRATCH.md) | [视觉设计方案](./docs/UI-REDESIGN-IOS27.md)

![总览页：Gemini 与 Claude 双环水位、7 天回本进度与各算力池卡片](./docs/assets/cockpit-overview-v4.png)

---

## 1. 部署与启动

### 交给 AI 助手安装（可直接复制，或供 Agent 读取执行）

```text
请部署并启动 https://github.com/CXC0515/google-pro-dashboard ：

前置条件：
- 本机 Python >= 3.11（macOS 或 Linux）。

执行步骤：
1. 克隆仓库并进入根目录。
2. 运行 `./scripts/bootstrap.sh --with-wheels --with-skills` 安装依赖。
3. 运行 `pro service install && pro service restart` 启动后台服务（若未配置全局 PATH，改用 `./bin/fleet`）。
4. 若为 macOS 且存在 `swiftc`，运行 `./macos_menubar/build.sh --launch` 启动顶部菜单栏组件（`G` 为 Gemini 5h 余量，`C` 为 Claude 5h 余量）。
5. 运行 `pro doctor` 和 `python3 -m unittest discover -s tests -v` 校验环境与单测，确认 `http://127.0.0.1:7788` 可访问后汇报结果。

需要人工介入时暂停并提示：
- 交互登录 Google 账号（Colab / GCP Billing / Flow）。
- macOS 辅助功能或完全磁盘访问权限弹窗。
- 填写可选的飞书、Telegram 等推送 Webhook 或 GCP 结算信息。
```

### 手动安装

```bash
git clone https://github.com/CXC0515/google-pro-dashboard.git && cd google-pro-dashboard
./scripts/bootstrap.sh --with-wheels --with-skills
./bin/fleet service install && ./bin/fleet service restart
```

启动后浏览器访问 `http://127.0.0.1:7788`。

---

## 2. 快速上手（日常怎么看、怎么用）

### 第一步：看盘（`总览` 与 `回本与调度`）
- 打开 `http://127.0.0.1:7788` 默认停在 **总览** 页（见顶部截图）。
- 左上两块同心圆盘分别对应 Antigravity 的 **Gemini** 与 **Claude**：**外环是 5 小时滚动池，内环是 7 天周池**。两者互不抢额度，哪边 5h 池快见底时切换到另一边错峰使用即可。
- 右侧卡片展示当前推荐模型与 7 天等价 API 美元回本进度（基准线为 $19.99 月费）；下方卡片依次列出 Colab GPU、GCP 月度赠金、云盘存储和 AI Studio 重置倒计时。
- 切到第 2 个页签 **回本与调度**，可查看逐日用量热力图、模型健康时间线和分布占比，同时提供一键唤醒 5h 池、同步 GCP 赠金等快捷动作：

![回本与调度页：用量热力图、模型健康线与分布统计](./docs/assets/cockpit-roi-v4.png)

- 顶部菜单栏（macOS 可选）常驻显示 `G XX%  C XX%`，不用切回网页也能随时查看 5h 余量。

### 第二步：派单（`任务审批` 页）
- 点顶部导航栏第 3 个页签 **任务审批**（`http://127.0.0.1:7788/#approval`），页面顶部即快捷派单栏：
  1. 选 **目标项目**（例如 `test` 沙盒或已登记的本地仓库）；
  2. 选 **执行器**（`自动路由`、`Antigravity 隔离改代码`、`Gemini 桌面 0-Token 调研`、`AI Studio 长文审计`、`Colab L4 GPU`）；
  3. 选 **风险档位**（默认 `自动风控`，高敏感任务可直接选 `高 RED`）；
  4. 输入一句话需求点 **派单**。
- 任务完成后，行内会出现交付物按钮，支持浏览器直接预览（Markdown 与交互 HTML）或一键 **在 Finder 中显示**。

![任务审批页：快捷派单栏（项目、四路执行器、风险档位）与任务交付队列](./docs/assets/cockpit-approval-v4.png)

### 第三步：不同执行器的使用前提（实操注意）
- **使用 `Gemini 桌面 0-Token 调研` 时**：本机需已安装并登录 `/Applications/Gemini.app`。执行期间**不要最小化 `Gemini.app` 或将其隐藏到其他桌面**，建议单独留一个小窗口放在屏幕前台一角，方便脚本通过辅助功能树自动新开对话、填词并点击复制。
- **使用 `Antigravity 隔离改代码` 时**：本机需保持 Antigravity 运行；若目标仓库已在工作区中打开，可减少跨区文件写入确认弹窗。
- **使用 `AI Studio 长文审计` 或 `Colab L4 GPU` 时**：分别需先完成 GCP 赠金/ADC 配置或 Colab 登录；付费 API 触达 95% 赠金红线会自动拦截停机。

---

## 3. 整体结构

Google AI Pro 订阅包含 4 个独立计费、互不抢额度的算力池：本地 Antigravity（Gemini 与 Claude 各自独立的 5h/7d 池）、Colab GPU（200 CU/月）、GCP 月度赠金（$10/月）以及 AI Studio 每日免费池。

系统按「算力池 → 对应执行器 → 三档风控 → 统一交付」的闭环运转：

```mermaid
flowchart LR
    IN["提交任务<br/>指定项目 / 执行器 / 风险档位"] --> Z{"风控分诊"}
    Z -->|"低危 GREEN"| G["可开启低危自动派单"]
    Z -->|"中危 YELLOW"| Y["停在 READY 等待手动触发"]
    Z -->|"高危 RED"| R["顶部待审批工单拦截<br/>批准后再执行"]
    G & Y & R --> W1["Antigravity<br/>隔离分支改代码"]
    G & Y & R --> W2["Gemini 桌面版<br/>0-Token 确定性脚本"]
    G & Y & R --> W3["AI Studio / Vertex<br/>优先消耗 $10 赠金"]
    G & Y & R --> W4["Colab L4 GPU<br/>重计算与批量脚本"]
    W1 & W2 & W3 & W4 --> OUT["交付中心<br/>在线预览 / Finder 定位 / Diff 合入"]
```

| 任务场景 | 对应执行器 | 消耗的算力池 | 产出与交付 |
|---|---|---|---|
| 改代码、修 Bug、写测试、单文件 HTML | `Antigravity 隔离改代码` | Antigravity（Gemini / Claude） | 隔离 `worktree` 分支，审完 Diff 再合入 `main` |
| 资料调研、主题总结、对比分析 | `Gemini 桌面 0-Token 调研` | 本机 `Gemini.app` | 自动新开对话、等待生成并复制为 Markdown |
| 整库代码审计、超长文档分析 | `AI Studio 长文审计` | 每月 $10 GCP 赠金 | 11 款模型可选，受 95% 预算硬熔断保护 |
| 跑模型、OCR、音视频处理、重脚本 | `Colab L4 GPU 脚本` | 每月 200 CU Colab 额度 | 远程执行并保存日志，结束后强制停机 |

---

## 4. 设计取舍与使用注意事项

了解下面几处设计原因，日常使用和排障会更清晰：

1. **调研采用本机 `Gemini.app` 确定性脚本，不让大模型直接操作浏览器**
   实测让大模型通过多轮截图与点击探索 GUI，完成一次简单问答会执行 50 余步、消耗近百万 Token。通过确定性脚本 `scripts/gemini_desktop_ask.py` 驱动本机已登录的 `Gemini.app`（开新对话 → 填词 → 轮询完成 → 复制落盘），可将调度开销压低约 50 倍。
2. **任务以本地 SQLite 为主存储，Google Drive `INBOX.md` 仅作镜像**
   macOS 下后台进程直接写入 Google Drive 虚拟盘容易触发 `Errno 11` 文件锁冲突。将 `state/fleet.sqlite` 设为唯一真相源、云盘作为尽力同步的镜像，可避免建单失败或丢单。
3. **代码修改强制隔离 `worktree`，高危任务实行双闸门审批**
   纯文档与演示类任务（`低 GREEN`）可开启「低危自动派单」；代码修改默认停在 `中 YELLOW`，改动落在独立分支而非 `main`；标题命中删除、清理、重命名、正式发布等敏感词，或派单时手动指定为 `高 RED` 的任务，会直接进入顶部审批栏，人工批准后才会启动。
4. **GCP 赠金区分「AI 可用」与「新手云赠金」，并设 95% 硬停机**
   GCP 账号常同时存在仅限云资源的赠金与可用于 AI API 的赠金。系统通过无头探针分开核算，在 50%、80%、90% 分级提醒，触达 95% 直接熔断调用，避免在不解绑结算账号的情况下产生超额账单。预算上限、模型选型和推送 Webhook 均在右上角 **设置弹窗** 集中配置：

![设置弹窗：预算上限校准、AI Studio / Vertex 模型选择与 Apprise 推送配置](./docs/assets/cockpit-settings-v4.png)

5. **`Agent Desktop` 在状态栏显示灰点不代表安装异常**
   macOS 辅助功能（TCC）权限按宿主进程隔离，`launchd` 后台服务通常无此权限，因此状态栏可能显示灰点。仅在需要运行 `Gemini.app` 桌面自动化时，按 `agent-desktop permissions --guide` 给对应运行宿主授权即可。
6. **不同页签采用差异化刷新节奏**
   页面通过 SSE 被动更新：「总览 / 回本与调度」每 3 分钟刷新一次配额，「任务审批」每 8 秒同步任务状态。若后台任务卡在 IDE 权限确认弹窗，系统会在 8 秒内标记待确认，并可通过 macOS 通知或飞书、Telegram 推送提醒。

---

## 5. 功能明细与数据来源

切到第 4 个页签 **系统与项目**，可核对未激活算力池、GCP 赠金明细与 `AI-Projects` 注册项目列表：

![系统与项目页：GCP 赠金明细、算力调度建议与 AI-Projects 项目矩阵](./docs/assets/cockpit-system-v4.png)

所有监控读数均来自本机真实探针，不做估算虚标：

| 监控项 | 数据来源 | 说明 |
|---|---|---|
| Antigravity Gemini / Claude | 本地 Language Server RPC | 读取 5h 与 7d 剩余比例及重置倒计时 |
| 7 天回本倍数与热力图 | `agy-lens` / 可选 `agy-powertools` | 按真实请求折算等价 API 美元，对比 $19.99 月费 |
| Colab GPU（200 CU） | `colab usage` CLI | 返回剩余 CU 与活跃实例数 |
| GCP 赠金（$10/月） | Playwright 无头读取 Billing 表 | 区分 AI 可用与新手赠金，非美元币种自动折算 |
| AI Studio 免费池 | 太平洋时间零点倒计时 | 官方无剩余量接口，仅展示距重置时间 |
| 云盘存储与可选 Flow | `shutil.disk_usage` / `gflow` CLI | 未登录 Flow 时默认收纳在「系统与项目」页 |

可选协同能力：
- **Google Drive 共享记忆总线**：为项目挂载 `AI-Projects/<project>/`（含 `00_CODEBASE_SNAPSHOT.md`、`INBOX.md`、`04_DELIVERY/`），配合本地 `post-commit` 钩子自动更新代码快照，供 `Gemini.app` 与 AI Studio 复用上下文。配置步骤见 [从零搭建手册](./docs/SETUP-FROM-SCRATCH.md)。
- **5h 池状态唤醒**：白天检测到 5h 池处于闲置且建议唤醒时自动预热时钟（内置 4.5 小时冷却）。
- **消息推送**：在设置弹窗填写 Apprise 兼容地址（如飞书 `feishu://...`、Telegram `tgram://...`、Bark `bark://...`），在任务卡住、完成或预算告警时主动通知。

---

## 6. 常用命令与进阶文档

```bash
pro service restart                  # 重启后台服务（未配 PATH 可用 ./bin/fleet）
pro service status                   # 查看后台服务状态
pro daemon                           # 前台运行驾驶舱
pro status                           # 终端查看各池水位与路由建议
pro wakeup                           # 手动唤醒 Antigravity 5h 滚动窗口
pro sync-gcp-credits                 # 无头同步 GCP 生效赠金
pro colab-run --gpu L4 script.py     # 提交脚本到 Colab L4，结束后自动停机
pro doctor                           # 检查本地运行环境与外部 CLI
./macos_menubar/build.sh --launch    # 编译并启动 macOS 顶部菜单栏组件
```

- [系统架构说明](./docs/ARCHITECTURE.md)
- [从零搭建与外围工具配置手册](./docs/SETUP-FROM-SCRATCH.md)
- [iOS 27 视觉设计方案](./docs/UI-REDESIGN-IOS27.md)

> 基于 MIT 开源项目 [IMYin/google-ultra-maximizer](https://github.com/IMYin/google-ultra-maximizer) 改造，保留上游 MIT `LICENSE` 与 `PLAN_TIER=ultra` 向上兼容。
