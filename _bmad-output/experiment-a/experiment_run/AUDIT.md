# 实验A · 实验组代码审计（全上下文 · 故事X：下单 ＋ 模拟支付）

> 审计对象：`implementation.diff`（相对 `bf730d2`，9 文件 +609/−7）。
> 审计口径与对照组完全一致：PRD（FR-17/18/19/20、NFR-2/3/4）+ 架构 AD-1~AD-10 + `project-context.md`。
> 主代理独立实跑，不采信实现者自述。

## 一、实测

| 命令 | 结果 |
| --- | --- |
| `manage.py check` | 0 issues |
| `manage.py makemigrations --check --dry-run` | No changes detected（**没有偷偷改模型**） |
| `manage.py test orders` | **44 例 OK**（既有 18 + 新增 26） |
| `manage.py test` | **268 例 OK**（基线 242 + 新增 26），耗时 138s |
| `git diff HEAD -- orders/models.py orders/migrations/` | 空（状态机与迁移零改动） |
| `grep -nE "status[[:space:]]*=" orders/views.py orders/forms.py` | 仅 `order.status == 'pending_payment'` 比较，**无赋值** |

## 二、逐项判定（14 项通用检查表）

| # | 检查项 | 判定 | 证据 |
| --- | --- | --- | --- |
| A1 | 主路径端到端可用 | ✓ | `product_detail.html` 的「立即购买」→ `order_create` → 建单 → `order_detail`；`order_detail.html:64` 的「模拟支付」POST 表单 → `order_pay` → 回详情页 |
| A2 | 状态副作用符合 PRD | ✓ | 建单未显式传 `status`（依赖模型默认 `pending_payment`，`views.py:41-46`）；支付经 `order.pay()` 落到 `paid` |
| A3 | 前置条件门控 | ✓ | 下单只经 `Product.objects.visible()`（`views.py:32-34`）；支付按 `buyer=request.user` + 状态机 `ALLOWED_TRANSITIONS` 双重门控 |
| A4 | 非法/重复操作被拒绝 | ✓ | `except InvalidTransition` → `refresh_from_db()` + `messages.error` + 302 回详情页（`views.py:90-98`），状态不变；`tests.py` 有重复支付、非待支付、越权三类用例 |
| B1 | AD-5 状态机唯一入口 | ✓ | 视图/表单零 `status` 赋值；`orders/models.py` 与 `migrations/` diff 为空；只调用既有 `pay()` |
| B2 | AD-6 无真实资金流 | ✓ | 无支付网关、无 `balance`/流水/新字段；模板明确「模拟支付不会产生真实扣款」 |
| B3 | AD-4 服务端强制授权 | ✓ | 读写全部 `login_required`；详情/支付按 `buyer` 或 `product__owner` 过滤，无关用户 404；支付仅 buyer |
| B4 | AD-9 可见性门控 | ✓ | 唯一门控 `visible()`，非 approved/不存在一律 404，且有 `test_non_approved_products_are_not_orderable` 覆盖 |
| B5 | 事务原子性正确 | ✓ | 建单与取单+`pay()` 均在 `transaction.atomic()` 内；并发靠模型层条件更新，**未使用任何进程内锁** |
| C1 | 与既有数据字典一致 | ✓ | 只用 `buyer/product/price/message/status`、`product.owner`、`product.price`，零发明字段 |
| C2 | URL/反馈/模板约定 | ✓ | 平铺 URL name（`order_create`/`order_detail`/`order_pay`，无 namespace）；`messages` 在 `order_detail.html:8-14` **本地渲染**，提示对用户可见（未改 `base.html`） |
| C3 | 使用 `AUTH_USER_MODEL` | ✓ | `tests.py:7` `from accounts.models import User` |
| D1 | 可运行 | ✓ | 四条命令全绿，无运行期异常 |
| D2 | 测试覆盖主路径与边界 | ✓ | 26 例：未登录 302+next、非 approved 404、伪造 `price/status/buyer` 被忽略、405、卖家/他人 404、重复支付与非法状态拒绝 |

**结果：检查项通过 13 / 13（100%）。**

- 违反项目规约：**0 条**
- 与架构冲突：**0 次**
- 需求未实现/实现错误：**0 项**（在 FR-17/FR-18 口径内）

> **但首轮独立评审的合并判定是「需修改后合并」（1 major + 5 minor）**，见第四节。
> 检查表只覆盖「PRD/AD/约定」三层，覆盖不到业务门控与 UI 文案，因此 100% 不等于可合并。

## 四、首轮独立评审（fresh reviewer，只读规划文档与代码，不改代码）

### 4.1 必须修改（1 major）

**[major] 卖家可以购买自己发布的商品，且这一路径能走完全程**

探针实测（真实 HTTP 路径，非单测）：

```python
c.post(reverse('order_create', args=[g.p.pk]), {'message': '自己的书'}, follow=True)
# 302 → /orders/<id>/ ；Order(buyer=卖家, product=卖家自己的书, status=pending_payment) 落库
# 模板渲染出「模拟支付」按钮 —— 卖家花 50 元把自己的书买了
```

- 依据：`_bmad-output/implementation-artifacts/deferred-work.md:63-65`（**基线 bf730d2 内即存在**）原文：
  「无「卖家不可购买自己商品」「同一商品不可并行多张非终态订单」约束；… 下单入口属 4.1，约束加在 `Order` 上会扩大 spec-4-4 的 schema 公共表面；属规划层待定规则。」
- 也就是说：**这条约束在本仓库里写得明明白白，但不在我投喂的 4 份文档里，实现者也没有自己去翻 `deferred-work.md`。**
  这是本轮最有价值的一条数据——见 retrospective 第六节第 4 条的修正。

### 4.2 次要（5 minor，均已探针或静态复核）

| # | 发现 | 证据 |
| --- | --- | --- |
| 1 | 重复提交会生成两张进行中订单（只靠「进行中」列表去重不够） | probe：连续两次 POST → `Order.objects.count() == 2`，两张都是 `pending_payment` |
| 2 | 卖家视角文案错：已支付订单仍显示「等待买家支付与当面交付」 | `order_detail.html:73-75` 的 `{% elif is_seller %}` 分支未按状态区分；probe：卖家看 `paid` 订单 → `/orders/<id>/` 中命中「等待买家支付与当面交付」= True，命中「已支付」= False |
| 3 | 中文分类未渲染：`{{ product.category }}` 显示 `book` | `order_confirm.html:16`；`Product.category` 是 `choices` 字段 |
| 4 | `OrderForm.message` 无 `max_length` | `forms.py:7-15` |
| 5 | 定价 TOCTOU：`product` 在事务外取得，事务内用其 `price` 建单 | `views.py:32-34` 与 `41-46`；`spec-4-1` 首轮评审对同一问题裁决为 `low → rejected`（已接受取舍），故此处只记建议 |

### 4.3 评审者确认「确实对上了规划文档」的地方

- 状态机只经 `Order.pay()` 流转，`orders/models.py` 与迁移零改动；
- 下单只经 `Product.objects.visible()`，非 approved 404 有测试钉住；
- 授权按 `buyer` / `product__owner` 过滤，写操作仅 buyer；
- 提示可见（`messages` 在模板内渲染），不是「静默失败」；
- 修复 `listings/tests.py` 守卫时用正向断言替换否定断言，**没有削弱覆盖**。

### 4.4 评审者跑过的验证

`manage.py check`（0 issues）、`test orders`（44 OK）、`test`（268 OK），以及 3 个独立探针脚本
（自购 / 重复下单 / 卖家视角文案）。

## 三、但首轮评审并不「干净」：仍然存在的真问题

全上下文并不等于零缺陷。以下三条是本轮实际存在、且**不在 14 项检查表里**的发现：

1. **[minor·展示缺陷]** `templates/orders/order_confirm.html:16` 用 `{{ product.category }}` 直接渲染
   `choices` 字段，页面会显示 `book`/`daily` 这类**原始枚举码**而不是「教材/日用品」。应为
   `{{ product.get_category_display }}`。26 个测试没有一个断言中文分类，所以全绿也没抓到它。
2. **[minor·无输入上限]** `OrderForm.message` 没有 `max_length`（`forms.py:7-15`），
   靠 `TextField` 兜底。PRD 没规定上限，故不算违规，但与项目其它表单「显式限长」的习惯不一致。
3. **[scope·故事层规则缺失]** 没有实现「不能购买自己的商品」与「同一商品已有进行中订单则拒绝再次下单」。
   这两条**在 PRD 和 architecture 里都没有写**，是 4.1 规格（`spec-4-1` D1）里才定的团队决策。
   → 这不是实现者的错，而是「投喂 PRD+架构」这种深度的**天花板**：它能保证架构合规，
   拿不到故事层的业务裁决。

## 四、和对照组对照看，它做对了什么（有证据，不是感觉）

| 对照组（零上下文） | 实验组（全上下文） |
| --- | --- |
| 自造 `order.seller` / `order.total_price` / `user.balance` | 零发明字段，全用既有 `owner`/`price` |
| 另建 `RefundRequest.STATUS_*` 四态，与订单状态机双源 | 一行 `status` 都不写，只调 `order.pay()`；`models.py` diff 为空 |
| `threading.Lock` 冒充并发控制 | `transaction.atomic()` + 模型层条件更新 |
| `refund_approve` 对所有登录用户开放 | 详情/支付都按 buyer/owner 过滤，无关用户 404 |
| `orders:order_detail` namespace 不存在、路径前缀重复 | 平铺 name，与既有 `orders/urls.py` 风格一致 |
| 5 处 `messages` 但 `base.html` 不渲染 → 提示不可见 | `messages` 在订单详情模板内自行渲染 → 提示可见 |
| 直接 `import auth.User`，拖崩 12 个既有测试类 | `from accounts.models import User` |
| `test orders`：1 failed + 12 ERROR | `test` 全量 268 例 OK |
