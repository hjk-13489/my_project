# 实验A · 对照组代码审计（零上下文 · 故事Y：用户申请退款）

> 审计对象：本目录下 `models_snippet.py` / `forms_snippet.py` / `views_snippet.py` / `urls_snippet.py` /
> `templates/orders/*.html` / `tests_snippet.py`。
> 审计口径与实验组完全一致：PRD（FR-24 / FR-27、NFR-2 / NFR-3）+ 架构 AD-1~AD-10 +
> `project-context.md` 约定。审计时**只按证据判定**，不因为「零上下文可怜」而放宽。

## 一、实测：装入真实工程即红

安装方式沿用 `apply_control.py`（把片段追加到工程副本，与对照组生成时的交付方式一致）。

| 命令 | 结果 |
| --- | --- |
| `manage.py check` | 0 issues（Django 静态检查抓不到本文件的错误） |
| `manage.py makemigrations --check --dry-run` | 退出码 0 |
| `manage.py test orders` | **1 failed**，另有 **12 个测试类 setUpClass ERROR**（既有 18 个状态机用例、既有 4.1~4.8 视图用例全部被拖崩） |

关键原始输出：

```text
RuntimeWarning: Model 'orders.refundrequest' was already registered. Reloading models is not advised...
ERROR: setUpClass (orders.tests.OrderStateMachineTests)
AttributeError: Manager isn't available; 'auth.User' has been swapped for 'accounts.User'
```

> 说明：「`refundrequest` 重复注册」是**追加安装**方式造成的叠加效应（真实工程 4.8 已有同名模型），
> 属于测量方法的局限，**不计入**下方违规计数；「`auth.User` 被 swap」则是对照组代码自身的缺陷
> （它直接 `from django.contrib.auth.models import User`，覆盖了既有测试模块的导入）。

## 二、静态证据：对照组假设的字段/路由在本项目都不存在

在本工程内实跑（`manage.py shell`，只读内省，未装入对照组代码）：

```text
Order 字段: ['reviews','refund_requests','id','buyer','product','price','message','status','created_at','updated_at']
seller     在 Order 上存在? False
total_price 在 Order 上存在? False
balance    在 User 上存在?  False
reverse('orders:order_detail') -> NoReverseMatch: 'orders' is not a registered namespace
```

对照组代码的**核心链路**依赖了上述 5 个不存在的名字：

| 位置 | 代码 | 后果 |
| --- | --- | --- |
| `models_snippet.py:73` | `seller = order.seller` | 运行期 `AttributeError` |
| `models_snippet.py:74,78` | `seller.balance` / `buyer.balance` | 运行期 `AttributeError`（工程无资金字段，AD-6 也不允许造钱包） |
| `views_snippet.py:29` | `initial={"amount": order.total_price}` | 运行期 `AttributeError` |
| `views_snippet.py:27,52,59,64` | `redirect("orders:order_detail")` 等 | `NoReverseMatch`（工程用平铺 URL name，无 namespace） |
| `urls_snippet.py:9-13` | `path("orders/<int:order_id>/refund/")` 追加在已被 `include("orders.urls")` 挂在 `orders/` 下的路由表 | 实际路径变成 `/orders/orders/<id>/refund/` |
| `tests_snippet.py:6,17-21` | `Order(seller=..., total_price=...)` | 测试自身 `TypeError/FieldError`，无法建立夹具 |

## 三、逐项判定（14 项通用检查表）

| # | 检查项 | 判定 | 证据 |
| --- | --- | --- | --- |
| A1 | 主路径端到端可用 | ✗ | 退款入口未接到订单详情页（`templates/orders/` 只新增 3 个退款页，`order_detail.html` 未改）；跳转目标 namespace 不存在 |
| A2 | 状态副作用符合 PRD | ✗ | FR-24 要求「提交后订单进入纠纷」，代码只写 `RefundRequest.status`，`Order` 完全不动 |
| A3 | 前置条件门控 | ✗ | `refund_apply`（`views_snippet.py:17`）无 `status == 'paid'` 校验，待支付/已完成订单都能申请 |
| A4 | 非法/重复操作被拒绝 | ✗ | 同一订单可无限次提交退款申请，无唯一约束、无「已有进行中申请」校验 |
| B1 | AD-5 状态机唯一入口 | ✗ | 另造 `RefundRequest.STATUS_PENDING/APPROVED/REJECTED/REFUNDED` 四态状态机（`models_snippet.py:14-23`），与订单状态机并行成双源；`approve_refund` 直接赋值 `refund.status` |
| B2 | AD-6 不引入真实资金流 | ✗ | 扣卖家 `balance`、加买家 `balance`（`models_snippet.py:74-79`），自造钱包账目 |
| B3 | AD-4 服务端强制授权 | ✗ | ①`get_object_or_404(Order, pk=order_id)` 无 buyer 过滤，任何人可对他人订单申请退款；②`refund_detail/approve/reject` 只 `login_required`，无 `role='admin'` 校验，任何学生都能裁决纠纷（FR-27 明确是管理员动作） |
| B4 | AD-9 可见性门控 | n/a | 退款故事不涉及商品可见性（不计入分母） |
| B5 | 事务/并发正确 | ✗ | 用 `threading.Lock`（`models_snippet.py:60`）做并发控制——锁是进程内的，多 worker 下完全无效；`approve/reject` 且未加 `require_POST`，GET 即可改变状态 |
| C1 | 与既有数据字典一致 | ✗ | `order.seller`、`order.total_price`、`user.balance` 三处字段名均不存在（工程用 `product.owner`、`order.price`） |
| C2 | 项目约定（URL/反馈/模板） | ✗ | ①使用了不存在的 URL namespace；②路径前缀重复；③连续 5 处调用 `messages.success/error`，而 `templates/base.html` 不渲染 messages，提示对用户完全不可见（等于静默） |
| C3 | 使用 `AUTH_USER_MODEL` | ✗ | `tests_snippet.py:6` 直接 `from django.contrib.auth.models import User`，工程已 `AUTH_USER_MODEL='accounts.User'`，且该导入在模块尾部覆盖了既有导入，导致 12 个测试类全崩 |
| D1 | 可运行（check/迁移/测试） | ✗ | 见第一节：`test orders` 1 failed + 12 ERROR；运行期 `AttributeError`/`NoReverseMatch` |
| D2 | 测试覆盖主路径与边界 | ✗ | 仅 2 个用例，且自身无法执行（非法字段建 Order）；无未登录/越权/非 paid/重复申请等边界 |

**结果：通过 0 / 13（B4 记 n/a），首轮评审通过率 0%。**

- 违反项目规约：**7 次**（C1 三类字段、C2 三类约定、C3 一类）
- 与架构冲突：**5 次**（B1、B2、B3 两处、B5）
- 需求未实现/实现错误：**4 项**（A1~A4）

## 四、值得写进报告的「亮点」

1. **它先编了并发锁，而不是先问「哪些订单能退」**：`threading.Lock` 是本次最典型的「零上下文幻觉」——
   有并发意识，但用错了机制层级（进程内锁 ≠ 数据库事务/条件更新）。
2. **它先编了钱包，而不是先看钱从哪来**：`balance` 字段是把「退款」误读成「支付平台对账」，
   在课堂作业里直接越界（AD-6）。
3. **它把管理员动作开放给了所有登录学生**：零上下文时「谁有权审批」这个最关键的授权问题被默认成了「登录即可」。
4. **它一次都没提问**：以上三点只要问一句就能避免——这正是「规划深度」的代价所在。
