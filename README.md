# 校园二手书 / 闲置物品交易平台

福州大学旗山校区 · 网页端 C2C 二手交易系统 · 课堂作业

Django 5.2 LTS ｜ Python 3.13 ｜ SQLite ｜ Bootstrap 5.3 ｜ 354 个自动化测试全绿

---

## 1. 项目简介

同校学生发布与购买二手教材、日用品、电子数码的网页平台。相对通用二手平台，本项目靠三件事建立信任：

- **同校当面交付**：不做物流，买卖双方约在校区内完成交易；
- **学号实名认证**：注册后提交学号与姓名，管理员人工审核，认证状态在商品与订单页展示；
- **先审后上架**：商品提交后进入待审核队列，管理员通过后才出现在列表与搜索中。

系统为单一 Django 单体，按业务域垂直切分为 `accounts` / `listings` / `chat` / `orders` / `dashboard` 五个 app，前端用 Django 模板 + Bootstrap 服务端渲染，无独立前端构建产物。

## 2. 功能现状

| 模块 | 已实现 |
| --- | --- |
| 账户 `accounts` | 注册、登录、登出、学号认证申请、个人中心 |
| 商品 `listings` | 发布（1–5 张图，Pillow 校验 JPEG/PNG、≤5MB）、我的发布、列表浏览、关键词搜索、分类/价格/成色筛选、详情页、驳回通知与驳回后重提 |
| 订单 `orders` | 下单、模拟支付、支付后展示卖家 QQ/微信、我的订单、售出订单、确认收货、买卖双方互评、退款申请 |
| 管理 `dashboard` | 待审核区（仅 admin）、审核通过、驳回并填理由；用户与认证审核走 Django Admin |

**尚未实现**（`sprint-status.yaml` 中仍为 backlog，不影响上述链路演示）：站内聊天（Epic 3）、下架违规商品、纠纷裁决、用户管理页面、数据看板（Epic 5 的 5-2~5-5）。因此退款申请提交后会停在「纠纷」状态，裁决入口需等 5-3；认证审核目前在 `/admin/` 完成。

### 范围取舍（答辩口径）

本轮主动停在「交易链路闭环」这条线上，剩余故事已在 `_bmad-output/implementation-artifacts/deferred-work.md` 末尾逐条登记，含缺口位置与开工前置条件。三个最容易被追问的点，答复如下：

| 追问 | 答复 |
| --- | --- |
| 退款申请之后为什么没反应？ | 状态机与 `Order.resolve_refund(agree)` 已实现并测过（含非布尔入参拒收），缺的只是管理员裁决页（5-3），**不是状态机没设计**。补它不需要改模型或迁移。 |
| 为什么认证要去 Django Admin？ | 业务后台本轮只覆盖商品审核（5-1）；FR-28 的用户列表/封禁属 5-4。Admin 侧已做「状态 + `is_verified`」双写，避免两处不一致，是可用但不完整的过渡方案。 |
| 站内聊天为什么是空的？ | PRD 有 FR-13~16（纯文字 + 轮询），但它是剩余工作里最重的一块。主动砍掉，换取已实现链路 354 个测试全绿、状态机无非法流转与越权，而不是铺一个半成品模块。 |


## 3. 快速开始

### 方式 A：一键启动（推荐）

**Windows**：双击项目根目录的 `run.bat`（或在终端执行 `run.bat`）。
**macOS / Linux**：`chmod +x run.sh && ./run.sh`。

脚本依次完成：创建 `.venv` → 安装 `requirements.txt` → `migrate` → 启动 `http://127.0.0.1:8000/` 并自动打开浏览器。已有 `.venv` 时自动跳过创建，可重复执行。

### 方式 B：手动四步

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

浏览器打开 <http://127.0.0.1:8000/>。

### 启动验证记录

2026-11-26 从 `git archive HEAD` 导出到**干净的临时目录**（无 `.venv`、无 `db.sqlite3`）实测，非本地既有环境：

| 验证项 | 命令 | 实测结果 |
| --- | --- | --- |
| 一键启动 | `run.bat` | 建 venv → 装依赖 → 迁移 → 启动全部成功；`GET /` = 200，`GET /listings/` = 200 |
| 配置自检 | `python manage.py check` | `System check identified no issues (0 silenced).` |
| 数据库迁移 | `python manage.py migrate --noinput` | 全部迁移 `OK`（Django 内置 + 本仓库 8 个业务迁移），退出码 0 |
| 自动化测试 | `python manage.py test` | `Ran 354 tests in 163.464s` / `OK` |
| 版本 | `.venv\Scripts\python.exe --version` | Python 3.13.1；Django 5.2.19；Pillow 13.0.0 |

### 建一个演示用管理员

`dashboard` 的后台门控读取 `User.role`（不是 `is_staff`），所以创建超管后要显式把角色改成 `admin`，否则访问 `/dashboard/` 会 403：

```bash
python manage.py shell -c "from accounts.models import User; u=User.objects.create_superuser(student_id='admin', username='admin', password='admin123456'); u.role='admin'; u.save()"
```

### 演示动线（约 5 分钟）

1. `/register/` 注册卖家（学号 `2023002`）与买家（学号 `2023001`）两个账号；
2. 卖家登录 → `/verify/` 提交学号与姓名 → 用管理员账号进 `/admin/` 的「认证申请」，勾选该条并执行动作「通过认证（同步标记用户已认证）」，`is_verified` 会自动置真；
3. 卖家 `/listings/publish/` 发布商品（图片选 1–5 张 JPG/PNG，≤5MB）→ 状态 `pending`，前台看不到；
4. 管理员 `/dashboard/pending/` 点「通过」→ 商品上架，出现在 `/listings/`；
5. 买家浏览/搜索 → 详情页下单 → `/orders/mine/` 点「模拟支付」→ 订单详情出现卖家 QQ/微信；
6. 卖家 `/orders/sold/` 查看售出订单 → 买家确认收货 → 双方在订单详情互评；
7. 额外分支：已支付订单可申请退款（原因必填），状态转入「纠纷」。

### 常见问题

- **8000 端口被占用**：`python manage.py runserver 8001`，浏览器改访问 8001。
- **没有 `py` 启动器**：`run.bat` 会自动回退到 `python -m venv`，只需 Python 3.11+ 在 PATH 中。
- **依赖装得慢**：`pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple`。
- **`pip install` 报 `UnicodeDecodeError: 'gbk' codec can't decode ...`**：`requirements.txt` 必须保持纯 ASCII。pip 读它时用系统 locale 解码（中文 Windows 为 cp936），一旦写入中文注释就会在安装阶段失败；改回英文注释即可。
- **页面样式丢失**：Bootstrap 5.3.3 与样式由 `base.html` 经 jsDelivr CDN 引入，需联网；`static/` 目前仅占位。

## 4. 目录结构

```
my_project/
├── config/            # settings / 根路由 / WSGI
├── accounts/          # 自定义 User、学号认证申请、注册登录、个人中心
├── listings/          # Product / ProductImage / RejectionNotice，发布-审核-上架-筛选搜索
├── orders/            # Order 状态机 / Review / RefundRequest，下单-支付-收货-评价-退款
├── dashboard/         # 管理员待审核区（通过 / 驳回）
├── chat/              # 空脚手架（Epic 3 未开工）
├── templates/         # 17 个服务端渲染模板，base.html 统一导航
├── media/             # 上传图片（运行期内容，仅保留 .gitkeep）
├── _bmad-output/      # 规划与实现工件：brief / PRD / architecture / spec / sprint-status
├── decision-log.md    # 人机决策日志（44 条）
├── run.bat / run.sh   # 一键启动脚本
└── requirements.txt   # Django 5.2.19 / Pillow 13.0.0
```

## 5. 分工说明

本项目为**个人独立完成**：`git log` 共 51 次提交，唯一作者 `hjk`。以下按角色说明各自承担的内容，便于评阅时对照仓库位置。

| 角色 | 承担内容 | 可核对产出 |
| --- | --- | --- |
| 产品 / 需求 | 选题、范围裁剪（不做真实支付/物流/App）、29 条 FR 与 6 条可测 NFR、旅程与验收口径 | `_bmad-output/planning-artifacts/prds/`、`briefs/` |
| 架构 | 技术选型（Django 而非 Spring/Flask/Node）、分层单体形态、10 条架构不变量 AD-1~AD-10、ERD 与状态机边界 | `planning-artifacts/architecture/`、`_bmad-output/project-context.md` |
| 后端 | 四个业务 app 的模型、迁移、表单、视图、路由、权限门控与事务边界；订单状态机 `pay()/confirm_receipt()/request_refund()/resolve_refund()/mark_reviewed()` 唯一实现 | `accounts/`、`listings/`、`orders/`、`dashboard/`（33 个 Python 模块，不含迁移；`chat/` 为空脚手架） |
| 前端 | 17 个模板、`base.html` 统一导航与角色可见性、表单错误与状态提示、Bootstrap 5.3 服务端渲染 | `templates/`（全仓不含测试与迁移共 3663 行代码与模板） |
| 测试 / 质量 | 354 个用例（accounts 62 / listings 162 / orders 112 / dashboard 18），覆盖状态机非法流转、越权与 IDOR、图片边界、并发条件更新 | 各 app 的 `tests.py`（6261 行），`python manage.py test` |
| 项目 / 文档 | 以故事为单位拆分 5 个 Epic，维护 spec、`sprint-status.yaml`、`decision-log.md`、README 与启动脚本 | `_bmad-output/implementation-artifacts/`、`decision-log.md` |

**人与 AI 的分工边界**（工具与证据见第 6 节）：范围、技术选型、验收标准与最终提交由本人决策；AI 负责把规格起草为文档、把故事实现为代码、并做独立代码审查。凡 AI 给出的建议，本人均需在决策日志中记录采纳/否决理由。

## 6. AI 使用声明

### 6.1 使用的工具与模型

| 工具 | 模型版本 | 承担的工作 | 使用区间 |
| --- | --- | --- | --- |
| Claude Code（Anthropic） | Claude（以客户端会话显示为准；仓库内未固定记录单一快照版本） | 通过 `@skill` 调用 BMAD 工作流：product-brief、PRD、architecture、project-context、sprint-planning、build（故事实现）、code-review | 2026-11-05 ~ 2026-11-22（主要实现期） |
| WorkBuddy | DeepSeek-V4.1-Flash | 需求澄清与规格审阅、故事实现与补丁、代码审查、实验记录与文档整理 | 2026-11-05 起持续使用 |

> 若课程要求填写精确模型快照号，请以两端客户端会话界面显示为准替换上表第二列；本仓库不记录可变的模型快照标识。

### 6.2 使用环节

1. **规划**：用教练式对话产出 brief / PRD / architecture，AI 起草、本人逐节确认；
2. **规约**：生成 `project-context.md`（版本表 + 14 条「智能体猜不到的实现规则」），供后续实现会话按需读取；
3. **实现**：以故事为单位（spec → CHECKPOINT 批准 → 子代理实现 → 测试），AI 写代码，本人批准规格与验收；
4. **审查**：每个故事跑三层独立审查（Blind Hunter / Edge Case Hunter / Verification Gap），发现逐条核实后决定 patch 或驳回；
5. **文档**：README、决策日志、启动脚本由 AI 起草，本人核对命令与数字后定稿。

### 6.3 关键会话记录（以文字记录替代截图）

按要求以可检索的文字记录替代截图，原文见 `decision-log.md` 对应编号。

**记录 1｜选题被否决并重置（D-001，2026-11-05，product-brief 第 2 轮）**

> AI：已按「组内算力排队系统」建好工作区，并按该题继续引导需求梳理。
> 本人：否决。该选题只是临时占位，需求没想清楚；改做校园二手交易，目标用户与痛点更明确。
> 结果：工作区 topic 与 `brief.md` 标题全部重写，需求梳理从零开始。

**记录 2｜补上 AI 默认砍掉的管理员后台（D-006，product-brief 第 6 轮）**

> AI：默认第一版「无管理员后台」，最小集合只保留审核/下架与纠纷处理。
> 本人：纠正——课程要求平台具备管理能力，且要追加「用户管理」与「数据统计看板」。
> 结果：后台纳入第一版范围，后续拆成 Epic 5（已交付 5-1 待审核区）。

**记录 3｜AI 主动指出需求冲突，本人改回原方案（D-012，PRD 第 5 轮）**

> AI：你说「下单前展示卖家信息」，但 brief 定稿是「下单后展示」，两者冲突，请确认。
> 本人：否决下单前展示。提前暴露联系方式会绕开订单环节，破坏「下单 + 状态流转」闭环。
> 结果：写入 PRD FR-19，联系方式仅支付后按状态门控渲染（实现见 `orders/views.py`）。

**记录 4｜状态机必须在模型层唯一定义（D-020，architecture 轮次）**

> AI：给出「开放 status 字段 + 视图层校验」与「模型方法收敛」两种做法。
> 本人：选后者。任意代码或前端直接改 status 会跳过支付直接确认收货，必须从模型层杜绝（NFR-3）。
> 结果：AD-5 落地为 `Order._transition()` + 条件更新，视图不得直接改 status。

**记录 5｜审查结论不照单全收（D-042，Story 4.4 三层审查）**

> AI：三层审查共 27 条发现。
> 本人：逐条核实后 10 条判 `false`、11 条判 `low → rejected`，只接受 5 组 `medium → patch`；其中一条是真实缺陷——订单已申请退款、进入「纠纷」后，陈旧对象再调 `confirm_receipt()` 会把状态改写成「已完成」，违反 FR-24。
> 结果：`_transition()` 改为事务内按库内状态条件更新（命中 0 行抛 `InvalidTransition`），补 4 例测试；`check` 0 issues、全量 240 例当时全绿。

### 6.4 使用边界与自查

- **AI 不替代决策**：选题、范围、技术栈、状态机边界、规格批准均由本人拍板；44 条决策记录中大量条目是「否决 / 纠正 AI 默认值」。
- **AI 产出必须过验证**：每个故事以 `manage.py check` + `makemigrations --check --dry-run` + 相关 app 测试 + 全量测试收尾；当前 `354 tests OK`。
- **不盲信 AI 自评**：D-042 三层审查的 27 条结论中 21 条被本人驳回，说明审查输出需人工核实。
- **对照实验（Epic 之外的补充验证）**：同一故事分别用「零上下文」与「PRD + 架构 + 规约」两组条件实现，零上下文组 14 项检查表适用 13 项、通过 0 项，运行期 5 个硬错全部是领域模型假设错误（`order.seller`、`order.total_price`、`user.balance` 等字段并不存在）。结论记录在 `_bmad-output/experiment-a/retrospective.md`：**规划买不到正确，只买得到「不错在架构上」**。
- **代码来源**：全部代码由本人与上述 AI 工具在本仓库内生成，未拷贝第三方项目代码；引用的第三方库仅 `requirements.txt` 中声明的 Django 与 Pillow。

### 6.5 声明

本项目在需求、设计、编码、测试、文档各环节使用了生成式 AI 辅助，使用范围与证据如上。所有 AI 生成内容均经本人审阅、测试与决策确认，文责由本人承担。

---

## 7. 参考文档

| 文档 | 内容 |
| --- | --- |
| `decision-log.md` | 44 条人机决策记录（D-001~D-042），含 AI 建议、本人判断与事后验证 |
| `retrospective.md` | 项目复盘：度量表、冲刺划分、NFR→测试映射、实验 A 摘要、实验 B 说明 |
| `_bmad-output/planning-artifacts/prds/` | PRD：FR-1~FR-29、NFR-1~NFR-6 |
| `_bmad-output/planning-artifacts/architecture/` | 架构文档：AD-1~AD-10 不变量、ERD、分层约定 |
| `_bmad-output/implementation-artifacts/` | 22 份故事规格 + `sprint-status.yaml` + `deferred-work.md` |
| `_bmad-output/project-context.md` | 实现规约：版本表 + 14 条反默认规则 |
| `_bmad-output/experiment-a/retrospective.md` | 规划深度对照实验复盘 |
