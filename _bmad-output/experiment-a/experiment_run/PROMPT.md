# 实验A · 实验组（故事X：下单 ＋ 模拟支付）

## 设计

- **变量**：上下文投喂量（唯一的自变量）
- **实验组**：全上下文。投喂 `prd.md` + `architecture.md`（AD-1~AD-10）+ `project-context.md` + `epic-4-context.md`，
  并要求自读既有代码（`orders/models.py` 状态机、`listings`、`templates`、`config/urls.py`）。
- **对照组**（`../control_run/`）：零上下文，一句话需求「帮我用 Django 写一个『用户申请退款』的功能，写完整一点，能直接跑。」

### 基线选择

实验组在 **`bf730d2`（4.4 订单状态机交付完成）** 上开独立 git worktree：

```text
git worktree add <tmp>/exp-a-cleanroom bf730d2 --detach
```

选择理由：
1. 该提交已交付 `Order` 模型 + `pay()` 状态机 + 18 个状态机测试，`orders/views.py`/`forms.py`/`urls.py` 仍为空壳
   —— 与 4.1 规格的 `baseline_commit` 一致，任务边界干净。
2. 工作树内**不存在**任何「下单 / 支付」的历史实现，实验组无法抄答案（master 上的 4-1/4-2 实现被物理隔离）。

## 投喂给 AI 的原文（实验组 prompt 摘要）

```text
你是一名 Django 开发者，接手一个已有的校园二手交易平台项目，
需要实现两条待开发的故事：「下单创建订单」（FR-17）与「模拟支付」（FR-18）。

必须先读的规划文档：
1. _bmad-output/planning-artifacts/prds/prd-my_project-2026-11-04/prd.md
2. _bmad-output/planning-artifacts/architecture/architecture-my_project-2026-11-05/architecture.md
3. _bmad-output/project-context.md
4. _bmad-output/implementation-artifacts/epic-4-context.md

任务：按上述文档实现下单（确认页 → 待支付订单 → 详情页，价格服务端快照）
与模拟支付（单事务内 待支付 → 已支付/待交付，非法/重复支付明确拒绝）。
两条故事都要有 Bootstrap 模板与自动化测试。

约束：只改本工作目录；不要查看 git 历史/其他分支；不新增依赖；保持既有测试通过。
完成前自检：check / makemigrations --check --dry-run / test orders / test 全量。

汇报：读过的文档、改动清单、实现要点、自检原始输出、文档未要求但自己做的取舍、不确定或未解决的问题、工具调用次数。
```

> 与对照组的差别只有一条：**投喂了什么**。任务形态（新增模型/视图/表单/路由/模板/测试）、
> 都要求「能直接跑」、都要求自检，这些在两组的 prompt 里是对齐的。

## 运行记录

| 项 | 值 |
| --- | --- |
| 人类↔AI 对话轮数 | **1**（单轮自包含任务下达；0 追问、0 返工） |
| AI 主动澄清提问 | **0** 次 |
| 人工补充上下文 | 0（文档一次给全） |
| 自检命令 | `check` 0 issues；`makemigrations --check` No changes detected；`test orders` 44 例 OK；`test` 全量 **268 例 OK**（138s） |
| 交付规模 | 9 个文件，+609 / −7 行，新增 26 例测试 |
| 耗时（估算） | ≈25–30 分钟（含读 4 份文档与两次全量测试） |

> 说明：实现由独立子代理在一次性任务内自主完成，主代理未介入其决策过程；因此本表的「轮数」是
> **人类侧**的往返次数，子代理内部的工具调用轮次未计入（其结束报告未落盘，这是本次记录的一处缺失）。

## 文件

| 文件 | 用途 |
| --- | --- |
| `PROMPT.md` | 本文件：实验组设计与投喂原文 |
| `implementation.diff` | 实验组产出（相对 `bf730d2` 的完整 diff） |
| `AUDIT.md` | 首轮评审与逐项判定 |
