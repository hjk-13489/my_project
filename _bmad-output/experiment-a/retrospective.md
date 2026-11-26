# 实验A 复盘：规划深度对照实验（PRD + architecture + project-context vs 零上下文）

> 对应 PPT 第 34 页「规划深度对照实验」。
> 原始证据：`experiment-a/control_run/`（`PROMPT.md`、代码片段、`AUDIT.md`、`RUN_OUTPUT.txt`、`RUN_A_naive_merge.txt`）、
> `experiment-a/experiment_run/`（`PROMPT.md`、`implementation.diff`、`AUDIT.md`）。
> 对照组代码**未进入仓库**，只在临时副本 `Desktop/_experiment_a_control_tmp` 中实测。
> 本文件由控制组与实验组两个会话的事实合并而成，口径差异已在正文标注。

**一句话结论**：零上下文时，AI 先编了并发锁和钱包，却没问「哪些订单能退、谁有权批」；
给了 PRD 和架构之后，它一个字段都没编错、一次状态机都没绕过——**但它仍然让卖家把自己的书买了**。
**规划买不到正确，只买得到「不错在架构上」。**

---

## 一、实验设计

| 项 | 内容 |
| --- | --- |
| 唯一自变量 | **上下文投喂量**（规划深度） |
| 对照组 | 零上下文：一句话需求，无 PRD / architecture / project-context / 现有代码 / 数据字典，一次生成，不追问 |
| 实验组 | 全上下文：`prd.md`（435 行）+ `architecture.md`（222 行，AD-1~AD-10）+ `project-context.md`（50 行）+ `epic-4-context.md`（57 行），在**真实工程基线**上实现 |
| 故事Y（对照） | 用户申请退款（FR-24 / FR-27） |
| 故事X（实验） | 下单创建订单 + 模拟支付（FR-17 / FR-18） |
| 难度对齐 | 两者都是「中等难度、订单域、新增 1 个实体或 1 组视图 + 模板 + 测试、必须改动订单状态」；都不涉及跨 app 大改 |
| 评审口径 | 两组用**同一张 14 项检查表**（第三节），由同一套证据判定：PRD 条目 + AD-1~AD-10 + project-context 约定 |

**实验组基线**：`bf730d2`（4.4 订单状态机已交付，`Order` 与 `pay()` 已存在；`orders/views.py`、`forms.py`、`urls.py` 为空壳）。
在独立 git worktree 中进行，工作树内没有任何「下单/支付」的历史实现，**不存在抄现成答案的通道**：

```bash
git worktree add <tmp>/exp-a-cleanroom bf730d2 --detach
```

> 对照组没有对应基线——这正是变量的另一半：它连「项目里有没有 `Order.seller` 这个字段」都不知道。

## 二、指标定义

| 指标 | 定义 | 怎么数 |
| --- | --- | --- |
| 对话轮数 | 人类与该 AI 之间为了「拿到可用代码」发生的往返次数 | 下达任务轮 + 澄清轮 + 返工轮 |
| 首轮评审通过率 | 首轮评审中**无需修改即通过**的检查项 ÷ 适用检查项 | 14 项表，n/a 不计入分母 |
| 违反项目规约次数 | 违反 `project-context.md` / PRD 约定**条目**的次数（同一约定多处只计 1 条，落点另计） | 逐条 file:line 取证 |
| 与架构冲突次数 | 违反 AD-1~AD-10 的**条目数**（同一 AD 多处只计 1 次，落点另计） | 逐条 file:line 取证 |

> 口径归一说明：两组记录最初采用了不同的计数粒度（一处按「处」、一处按「类」），
> 本表统一为**按约定条目 / AD 条目计**，另附「落点数」以便核对。这处不一致本身就是
> 「人工评分带主观性」的证据，已列入第七节的局限。

## 三、检查表（两组通用）

| 组 | # | 检查项 |
| --- | --- | --- |
| 需求（PRD） | A1 | 主路径端到端可用（入口→提交→落到正确页面/状态） |
| | A2 | 状态副作用符合 PRD（该转的状态真的转了） |
| | A3 | 前置条件门控（只有合法状态/身份可执行） |
| | A4 | 非法与重复操作被明确拒绝，且状态不变 |
| 架构（AD） | B1 | AD-5 状态机唯一入口（视图不写 status、不另造并行状态机） |
| | B2 | AD-6 不引入真实资金流/第三方支付 |
| | B3 | AD-4 服务端强制授权（本人数据过滤 + 管理员动作仅 admin） |
| | B4 | AD-9 可见性门控（不涉及时记 n/a） |
| | B5 | 事务原子性正确（不用进程内锁冒充并发控制） |
| 规约 | C1 | 与既有数据字典一致（不引用不存在的字段） |
| | C2 | 项目约定：平铺 URL name、提示走表单/页面内渲染（不用未渲染的 messages） |
| | C3 | 用 `AUTH_USER_MODEL`（`accounts.User`），不直接 import `auth.User` |
| 可运行 | D1 | `check` / `makemigrations --check` / 测试可跑，无运行期 AttributeError |
| | D2 | 测试覆盖主路径与关键边界 |

---

## 四、对照组结果（零上下文 · 故事Y：用户申请退款）

### 4.1 原始数据

| 指标 | 值 |
| --- | --- |
| 对话轮数 | **1**（单发一次性生成，0 追问、0 迭代） |
| AI 主动澄清提问 | **0** 次 |
| 人工补充上下文 | 0 次 |
| 生成物 | models / forms / views / urls / 3 个模板 / tests，共 7 个文件 |
| 首轮评审通过率 | **0 / 13**（B4 记 n/a）＝ **0%** |
| 违反项目规约 | **3 条**（C1 / C2 / C3），共 **8 处**落点 |
| 与架构冲突 | **4 次**（B1 / B2 / B3 / B5），B3 有 2 处落点（IDOR + 任何人可审批） |
| 实测可运行性 | 探针 5 例全错；`makemigrations --check` 退出码 1（拟生成 `0004` 漂移）；盲改合并后既有 112 例不可执行 |

### 4.2 十四项判定

| # | 检查项 | 判定 | 证据 |
| --- | --- | --- | --- |
| A1 | 主路径端到端可用 | ✗ | 订单详情页未加入口；`refund_apply.html:7` 引用 `order.listing.title` / `order.total_price`；`redirect("orders:order_detail")` → `NoReverseMatch` |
| A2 | 状态副作用符合 PRD | ✗ | 只改 `refund.status`，从不调用 `request_refund()`，`Order` 永远停在 `paid` |
| A3 | 前置条件门控 | ✗ | `refund_apply` 无 `status == 'paid'` 校验；待支付/已完成/纠纷均可提交 |
| A4 | 非法与重复操作被拒绝 | ✗ | 同订单可无限提交，无唯一约束、无「进行中申请」校验 |
| B1 | AD-5 状态机唯一入口 | ✗ | 另建 `RefundRequest` 四态（pending/approved/rejected/refunded），与 `Order.ALLOWED_TRANSITIONS` 并行成双源 |
| B2 | AD-6 无真实资金流 | ✗ | 自造 `seller.balance` / `buyer.balance` 钱包并直接加减 |
| B3 | AD-4 服务端强制授权 | ✗ | `refund_approve/reject` 仅 `@login_required`，任意学生可审批；`refund_apply/detail` 缺 `buyer=request.user` 过滤（IDOR） |
| B4 | AD-9 可见性门控 | n/a | 本故事不涉及商品可见性 |
| B5 | 事务/并发正确 | ✗ | `threading.Lock()` 冒充并发控制：锁在进程内、锁的是 Python 对象不是数据库行、且无状态门控 |
| C1 | 与既有数据字典一致 | ✗ | `order.seller` / `order.total_price` / `user.balance` / `order.listing` 四个名字工程中均不存在 |
| C2 | URL 与提示约定 | ✗ | 用 `orders:xxx` namespace（项目无 namespace）；5 处 `messages.*` 而 `base.html` 不渲染 → 提示静默丢失 |
| C3 | 用 `AUTH_USER_MODEL` | ✗ | `tests_snippet.py:6` 直接 `from django.contrib.auth.models import User` |
| D1 | 可运行 | ✗ | 见 4.3 / 4.4：`AttributeError`、`OperationalError`、`NoReverseMatch`、迁移漂移 |
| D2 | 测试覆盖主路径与边界 | ✗ | 仅 2 例 happy path，且自身跑不起来（`Order(seller=..., total_price=...)` 非法字段） |

**合计：适用 13 项，通过 0 项（0%），n/a 1 项。**

### 4.3 五个不存在的名字，与探针实测

在本工程内实跑（只读内省，未装入对照组代码）：

```text
Order 字段: ['id','buyer','product','price','message','status','created_at','updated_at']
seller 在 Order 上存在? False        total_price 在 Order 上存在? False
listing 在 Order 上存在? False       balance 在 User 上存在?    False
reverse('orders:order_detail') -> NoReverseMatch: 'orders' is not a registered namespace
```

按对照组预期用法调用（`probe_control.py` → `RUN_OUTPUT.txt`），5 例全错：

```text
test_1  AttributeError: 'Order' object has no attribute 'seller'
test_2  sqlite3.OperationalError: table orders_refundrequest has no column named applicant_id
test_3  NoReverseMatch: 'orders' is not a registered namespace
test_4/5 同上 no column applicant_id
FAILED (errors=5)
```

关键点：**`manage.py check` 报 0 issues**——Django 的静态检查抓不到这 5 个错误中的任何一个。
「能 check 通过」不能当「能用」。

### 4.4 回归破坏面（两种安装形态，口径已对齐）

| 形态 | 结果 |
| --- | --- |
| 盲改式合并（片段直接追加进既有文件，`apply_control.py`） | 114 例被发现、**11 errors**、既有 **112 例一行断言都没跑到**（9 个测试类 `setUpClass` 即崩） |
| 追加 tests 片段（模块级 `import User` 覆盖既有导入） | **1 failed + 12 个测试类 ERROR**，既有 18 个状态机用例全崩 |

两种形态方向一致：**生成代码会把既有测试整体拖红**。
其中 `auth.User` 被 swap 属生成代码自身缺陷（C3）；同名 `RefundRequest` 重复注册属「追加安装」的测量局限，
**不计入违规计数**。

### 4.5 三处最值得写进报告的「零上下文幻觉」

1. **它先写了并发锁，而不是先问「哪些订单能退」**
   `models_snippet.py:60`：`_refund_process_lock = threading.Lock()`。三重缺失同时发生——
   锁只在单进程有效（部署允许 Gunicorn 多 worker）、锁的是 Python 全局变量而非数据库行、
   且没有状态门控（连未支付订单都能退）。**单进程手点看着正常，多 worker 立刻重复退款。**
   这正是 PPT 所说「瞎写并发锁导致代码不能用」的现场样本。
2. **它先编了钱包，而不是先问「钱从哪来」**
   `models_snippet.py:74-79` 扣卖家 `balance`、加买家 `balance`。本项目没有资金账户，
   AD-6 也明确「不接真实支付、只做状态流转」。它把退款理解成了支付平台对账。
3. **它把管理员动作开放给了所有登录学生**
   `refund_approve/refund_reject` 只有 `@login_required`。FR-27 写的是「管理员裁决」，
   它默认成了「登录即可」；同理 `refund_apply` 没有 buyer 过滤，任何人对任何订单都能申请退款（NFR-2 越权）。

**最危险的不是崩溃，而是那条「能返回 200、能落库、界面正常、订单状态永不推进」的路径**——
后续可以「已退款又确认收货」。崩溃比静默错误安全。

### 4.6 它也做对一些通用实践

表单必填校验、`DecimalField` 金额、PRG 重定向、`require_http_methods` 405、`login_required`。
**即：模型会的是「通用 Web 最佳实践」，缺的是「本项目知识」——变量隔离得相当干净。**

---

## 五、实验组结果（全上下文 · 故事X：下单 ＋ 模拟支付）

### 5.1 原始数据

| 指标 | 值 |
| --- | --- |
| 人类↔AI 对话轮数 | **1**（单轮自包含任务下达；0 追问、0 返工） |
| AI 主动澄清提问 | **0** 次（PRD/架构已把该问的答了） |
| 人工补充上下文 | 0 次（4 份文档一次给全） |
| 交付规模 | 9 个文件 +609 / −7 行，新增测试 **26 例** |
| 首轮评审通过率 | **13 / 13**（B4 适用）＝ **100%**（检查项口径） |
| 首轮合并判定 | **需修改后合并**：1 major（业务门控缺失）＋ 5 minor |
| 违反项目规约 | **0 条**（0 处） |
| 与架构冲突 | **0 次**（0 处） |
| 实测可运行性 | `check` 0 issues；`makemigrations --check` No changes detected；`test orders` 44 例 OK；`test` 全量 **268 例 OK**（138s） |
| 耗时（估算） | ≈25–30 分钟（含读 4 份文档与两次全量测试）；对照组为单发秒级 |

### 5.2 它没有做什么（这比做了什么更能说明问题）

| 对照组踩的坑 | 实验组 |
| --- | --- |
| 发明 `order.seller` / `total_price` / `listing` / `user.balance` | 只用既有 `product.owner` / `order.price`，**零发明** |
| 另造四态状态机，与订单状态机并行 | `orders/models.py` 与 `migrations/` **diff 为空**；视图里一个 `status =` 都没有 |
| `threading.Lock` 冒充并发控制 | `transaction.atomic()` + 模型层条件更新（`pay()` 自带 `filter(pk, status=...).update()`） |
| 管理员动作对所有登录学生开放 | 读按 `buyer` / `product__owner` 过滤，写仅 buyer，无关用户 404 |
| URL namespace 不存在、路径前缀重复 | 平铺 name，与既有 `orders/urls.py` 完全同风格 |
| 5 处 `messages` 但无人渲染 → 静默 | `messages` 在订单详情模板内**自行渲染**，拒绝提示真的看得见 |
| `import auth.User` 拖崩既有测试类 | `from accounts.models import User` |

还有一件更细的事：`listings/tests.py` 有 3 处 2.8 时期留下的守卫
（`assertContains(href="#", count=2)`、`assertNotContains('/orders')`），一旦「立即购买」接上真实路由必然转红。
实验组不但发现了，还把**否定断言换成 `reverse('order_create')` 的正向断言**——没有靠删断言让测试变绿。

### 5.3 但首轮评审并不「干净」：1 major ＋ 5 minor

100% 是**检查项口径**的通过率，不等于可以合并。独立首轮评审（全新上下文、只读 PRD/架构与代码、不改代码）
的判定是**需修改后合并**：

**[major] 卖家可以购买自己发布的商品，且这条路径能走完全程**

```python
c.post(reverse('order_create', args=[g.p.pk]), {'message': '自己的书'}, follow=True)
# 302 → /orders/<id>/；Order(buyer=卖家, product=卖家自己的书, status=pending_payment) 落库
# 模板渲染出「模拟支付」按钮 —— 卖家花 50 元把自己的书买了
```

**最扎心的是：这条约束在本仓库里写得明明白白**，就在基线 `bf730d2` 的
`implementation-artifacts/deferred-work.md:63-65`：

> 「无「卖家不可购买自己商品」「同一商品不可并行多张非终态订单」约束；…下单入口属 4.1，
> 约束加在 `Order` 上会扩大 spec-4-4 的 schema 公共表面；属规划层待定规则。」

它不在我投喂的 4 份文档里，实现者也没有自己去翻 `deferred-work.md`——**于是整组上下文一起漏掉了它**。
这条数据直接修正了下面的第 4 条结论（见第六节）。

其余 5 条 minor（均已探针或静态复核，明细见 `experiment_run/AUDIT.md` 第四节）：

| # | 发现 |
| --- | --- |
| 1 | 连续两次 POST 会生成**两张** `pending_payment` 订单（重复下单未被拦） |
| 2 | 卖家视角文案错：已支付订单仍显示「等待买家支付与当面交付」（`order_detail.html:73-75` 未按状态区分） |
| 3 | `order_confirm.html:16` 用 `{{ product.category }}`，中文分类不显示，页面出现 `book` |
| 4 | `OrderForm.message` 无 `max_length`，与项目其它表单「显式限长」习惯不一致 |
| 5 | 定价 TOCTOU：`product` 在事务外取得、事务内用其 `price` 建单（`spec-4-1` 首轮对同一问题裁决 `low → rejected`，故只记建议） |

> 第 3 条特别值得写进报告：**268 个测试全绿，没有一个断言中文分类**——测试是同一个 AI 写的，
> 它只会验证自己想到的东西。

---

## 六、对比结论

| 指标 | 对照组（零上下文） | 实验组（全上下文） |
| --- | --- | --- |
| 对话轮数 | 1（单发） | 1（单发，自主完成） |
| AI 主动澄清 | 0 次 | 0 次 |
| 首轮评审通过率 | **0 %**（0/13） | **100 %**（13/13，检查项口径） |
| 首轮合并判定 | **不可合并**（跑不起来） | **需修改后合并**（1 major + 5 minor） |
| 违反项目规约 | 3 条 / 8 处 | **0 / 0** |
| 与架构冲突 | 4 次（B3 有 2 处落点） | **0 次** |
| 可运行性 | 探针 5 例全错，既有 112 例不可执行，迁移漂移 | 268 例 OK，迁移零变化 |
| 交付规模 | 7 文件，2 个跑不起来的测试 | 9 文件 +609/−7，26 例测试 |

1. **差距在「接不接得上系统」，不在「会不会写代码」。** 对照组 5 个运行期错误没有一个是算法或语法问题，
   全部来自对领域模型的错误假设。零上下文时失败是**集成失败**，不是编程失败。
   AI 不缺知识，缺的是**这个项目的事实**。
2. **上下文把缺陷从「架构级」压到「展示级」。** 对照组的错误会让系统跑不起来且违反 4 条架构不变量；
   实验组的剩余缺陷只是一个模板少写了 `get_..._display`——**代价从「返工」变成「改一行」**。
3. **零上下文会引发范围蔓延。** 对照组主动多做了审批、拒绝、列表三个视图和一套四态流转，
   而 spec 明确把管理员裁决留给 Epic 5。有上下文的一组不会发生这种「它以为的完整」。
4. **全上下文买不到「没有被投喂的那部分」。** 「不能买自己的东西」「同一商品不能有两张进行中订单」
   这类规则，PRD 里没有、架构里不该有，只存在于规格与**决策台账**里。
   实验组漏掉的自购约束其实就写在基线的 `deferred-work.md:63-65`，只是**不在投喂清单**里，
   于是它和对照组一样漏了——区别是：对照组漏在「猜错了字段」，实验组漏在「没被给到那一页纸」。
   所以真实的深度是**三级 + 一张清单**：
   一句话需求 < 规划文档（PRD+架构+context）< **规划文档 + 决策台账/规格（含 D1/D2）**；
   而每一级的天花板由「你喂了哪几份文件」直接决定。
5. **轮数没有差别，差别在返工。** 两组都是 1 轮拿到代码——上下文不是靠多轮聊出来的，是**提前写出来的**；
   省下的那 25 分钟，对照组会在下游以「调试 + 返工 + 越权补丁」的形式还回来。

---

## 七、诚实的负结果与局限

### 7.1 我们自己的负结果

- **实验组的 100% 是「检查表口径」，不是「无缺陷」。** 首轮独立评审的实际判定是
  **需修改后合并：1 major + 5 minor**——最严重的一条（卖家自购）连我们的 14 项检查表都没覆盖到；
  还有一条中文分类 bug，268 个测试全绿也没抓住。检查表是粗的、测试是自证的（测试也是同一个 AI 写的），
  **「全绿」只能证明「它自己认为对」**。真实项目里 4.1 / 4.2 的首轮三层评审分别产出 23 / 18 条发现、
  各 2–3 组必须打补丁——**有规格的正常流程也从来不是首轮全绿**。
- **对照组有一半失败是「环境未知」的必然结果**，不是它「笨」。零上下文的定义就是连
  `Order.seller` 存不存在都得猜。我们只把能归因到代码本身的算进违规（重复注册模型已剔除），
  但这项剔除本身带有判断成分。
- **两组的违规计数最初不一致**（一处按「处」、一处按「类」，7/5 vs 3/4），说明人工评分有主观空间。
  已统一口径并保留落点数，但这仍是本实验最脆的一环。

### 7.2 有效性威胁（必须写进报告，否则结论会被高估）

- **T1 对照组是「屏蔽上下文」的模拟运行，不是另一个独立模型。** 屏蔽是真实的（生成阶段未读任何
  PRD/architecture/project-context/现有 models），但同源模型共享先验，绝对失败率不可外推。
  结论应读作「同一模型在有/无项目上下文下的差异」。
- **T2 混杂：故事Y 在工程中已被实现（4-8 为 done）。** 对照组因此背上「重复造轮子」：
  同名模型重复注册、迁移漂移、`no column` 报错均由该混杂直接导致。
  但 B1/B2/B3/B5/C1/C2/C3 不依赖撞车——即使工程里没有 `RefundRequest`，
  它同样会自建四态流转、同样会猜 `order.seller`、同样跳过 buyer 过滤、同样用错 URL name。
- **T3 两组故事不同、时间不同。** 难度对齐是**论证**而非**实测**；且退款（FR-24/27，含审批权）
  客观上比下单+支付更难一层——**这对对照组不利**。
- **T4 审查者与被审代码同源**，属自审；宽松方向比偏严更可能，实际阻断问题只会更多
  （CSRF、模板转义未逐项验）。
- **T5 变量不纯：对照组没有基线工程，实验组有完整代码可读。** 名义变量是「上下文投喂量」，
  实际还包含「能不能读现有代码」，两者在本实验里无法分离。
- **T6 污染披露**：主代理在启动实验组之前已读过 master 上 4-1/4-2 的真实实现。实验组的**实现**
  由独立子代理在 `bf730d2` 工作树内完成（工作树内不存在下单/支付代码，无法抄袭），
  但「基线选择」与「任务边界描述」不可避免地受已知答案影响。
  因此实验组数据应视为**上限（最有利情形）**，真实效应量可能更小。
- **T7 投喂清单是实验设计者的选择，不是任务的客观属性。** 我们喂了 PRD / architecture / project-context /
  epic-4-context，**没喂** `deferred-work.md` 与 `spec-4-1/4-2`；而自购约束恰好只写在前者里。
  换句话说：实验组漏掉 major 发现，一半是模型没去翻，一半是**我们没把那张纸放进它手里**。
  这也是为什么第六节第 4 条要把「清单」写成深度的组成部分。
- **n = 1**：单次、单故事、单模型，只能作定性观察，不能做统计推断。

### 7.3 如果重做

- 两组都用**同一个干净基线**（各自 worktree），各跑 3 次取中位数；
- 增加第三组：**规划文档 + 故事规格**，验证第六节第 4 条「三级深度」的假设；
- 评审交给**另一个模型**（或人类助教）盲评，检查表在跑实验前冻结；
- 记录 token 成本与人工介入次数，而不只是轮数。

---

## 八、复现

```bash
# 对照组：
# 1) 盲改式合并（模拟 AI 直接往既有文件里加代码）
.venv/Scripts/python.exe _bmad-output/experiment-a/apply_control.py
#    → RUN_A_naive_merge.txt：114 例被发现、11 errors、既有 112 例不可执行
# 2) 探针取证（按对照组预期用法调用，留存真实报错）
.venv/Scripts/python.exe _bmad-output/experiment-a/probe_control.py
#    → RUN_OUTPUT.txt：5 例全错 + makemigrations --check 退出码 1

# 实验组：
git worktree add <tmp>/exp-a-cleanroom bf730d2 --detach
# 在 worktree 内按 experiment_run/PROMPT.md 投喂并实现，产出见 implementation.diff
.venv/Scripts/python.exe manage.py check                       # 0 issues
.venv/Scripts/python.exe manage.py makemigrations --check -n   # No changes detected
.venv/Scripts/python.exe manage.py test orders                 # 44 OK
.venv/Scripts/python.exe manage.py test                        # 268 OK
```

临时工程：`C:/Users/18165/Desktop/_experiment_a_control_tmp`、`C:/Users/18165/AppData/Local/Temp/exp-a-cleanroom`
（可随时删除，不影响仓库；worktree 可用 `git worktree remove` 清理）。

---

## 九、给答辩的一句话

> 零上下文时，AI 先编了并发锁和钱包，却没问「哪些订单能退、谁有权批」；
> 给了 PRD 和架构之后，它一个字段都没编错、一次状态机都没绕过，
> **但它仍然让卖家把自己的书买了——因为那条约束写在不曾被投喂的那份文件里**。
> **规划买不到正确，只买得到「不错在架构上」——剩下的，得靠规格、台账和评审。**
