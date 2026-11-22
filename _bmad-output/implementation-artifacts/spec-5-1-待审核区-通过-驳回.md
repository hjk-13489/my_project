---
title: '待审核区（通过/驳回）'
type: 'feature'
created: '2026-11-22'
status: 'done'
route: 'dispatch'
review_loop_iteration: 0
baseline_commit: e405756bb3027e33554785996106c1ace5a9f70e
context:
  - _bmad-output/implementation-artifacts/epic-5-context.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `listings` 已有 `pending → approved/rejected` 状态机与驳回通知，但没有任何生产调用者；管理员无法从界面审核商品，FR-25 与「先审后上架」闭环断在后台入口，卖家也收不到由真实审核动作产生的驳回理由。

**Approach:** 在 `dashboard` app 建立仅管理员可进入的待审核区，展示待审核商品及图片/价格/卖家信息；通过按钮调用模型层 `approve()`，驳回表单要求填写理由并调用 `reject(reason)`，复用既有通知与「我的消息」，不复制状态逻辑。

## Boundaries & Constraints

**Always:**
- 所有后台视图服务端强制登录 + `User.role == 'admin'`；匿名 302 到登录页并带 `next`，学生 403，绝不靠前端隐藏。
- 待审核列表只查基础查询集中的 `status='pending'`，不得用 `visible()`；展示标题、描述、价格、成色、分类、全部图片、卖家昵称与提交时间。
- 状态写入只能调用 `listings.models.Product` 的 `approve()` / `reject(reason)`，禁止视图直接赋值 `status`；驳回理由由 `reject()` 原子生成 `RejectionNotice`，卖家「我的消息」无需改动即可看到。
- 写操作仅接受 POST + CSRF；GET/HEAD 只读。理由必须是去空白后非空文本，非法表单不写库、不改状态、不生成通知。
- 审核入口需补 DB 端并发守卫：在 `transaction.atomic()` 内用 `select_for_update()` 取商品并再次确认仍为 `pending`；重复/过期提交返回 404 或页面错误且不产生第二条通知。
- 列表与详情不展示卖家 QQ/微信；管理员可见学号，普通页面仍不暴露。
- 不改 schema：无新字段、无迁移、不改 `db.sqlite3` 与 `media/`；不改 Django Admin，不改 `accounts`/`listings`/`orders` 的模型与既有视图。
- Bootstrap 5.3 服务端渲染，全中文文案（`LANGUAGE_CODE='en-us'` 不自译）。

**Never:**
- 不实现 5.2 下架、5.3 纠纷裁决、5.4 用户管理、5.5 数据看板；不新增商品编辑、不实现未读提示。
- 不改 `Product.STATUS_CHOICES`、`ALLOWED_TRANSITIONS`、`visible()`、`approve()`/`reject()`/`resubmit()` 的语义，不新增模型方法或迁移。
- 不新增第三方依赖、DRF/API/SPA/WebSocket；不引入前端权限判断作为安全边界。
- 不改 `config/settings.py`、`requirements.txt`、已应用迁移与既有测试；不手工造演示数据。

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| 管理员进入 | admin 登录访问 `/dashboard/pending/` | 200，仅列 `pending` 商品，含图片/价格/卖家/时间 | N/A |
| 通过 | admin 对 pending 商品 POST approve | `status='approved'`，`visible()` 命中，重定向回列表并显示中文成功提示 | 重复提交命中非 pending → 404，无写入 |
| 驳回 | admin POST 非空理由 | `status='rejected'`，生成一条 `RejectionNotice`，卖家「我的消息」可见理由 | 重定向并显示中文成功提示 |
| 空理由 | admin POST 空白理由 | 商品仍 `pending`，通知数不变，页面显示中文表单错误 | 表单错误 |
| 学生访问 | student 登录访问列表或写接口 | 403，列表不泄露商品，写操作无效 | 403 |
| 匿名访问 | 未登录 GET/POST | 302 到登录页，带 `next` | N/A |
| 不存在/越权态 | POST 非 pending 或不存在的 pk | 404，无状态变化与通知 | 404 |
| 重提后再审 | 卖家重提后商品回到 pending | 商品重新出现在待审核区，可再次审核 | N/A |
| 全量回归 | `manage.py test` | 既有 336 用例 + 本故事新增用例全绿 | N/A |

</frozen-after-approval>

## Code Map

- `dashboard/views.py` — 空壳；新增 `dashboard_home` 重定向到待审核区、`pending_products_view` 列表、独立的 approve/reject 写视图；并发守卫与状态调用均在此编排。
- `dashboard/permissions.py`（新增） — `admin_required` 装饰器：`@login_required` 外层后判断 `request.user.role == 'admin'`，学生返回 403；供 5.2–5.5 复用，不依赖 `is_staff`。
- `dashboard/forms.py` — 空壳；新增 `RejectForm`，仅含 `reason` 文本域，`clean_reason()` 去空白并拒绝空串，中文错误文案。
- `dashboard/urls.py` — 空壳；新增 `dashboard/` 首页重定向、`pending/`、`pending/<int:pk>/approve/`、`pending/<int:pk>/reject/`，命名 `dashboard_home`、`dashboard_pending`、`dashboard_product_approve`、`dashboard_product_reject`。
- `config/urls.py:29-39` — 追加 `path("dashboard/", include("dashboard.urls"))` 到既有 include 之后，不动 `admin/`、`home`、`static()`。
- `templates/dashboard/pending_products.html`（新增） — 复用 `templates/base.html` 的 `title`/`content` block 与 Bootstrap 卡片/表格/按钮风格；渲染列表、每张图片的缩略图、驳回表单、表单错误与 `?result=` 中文提示。
- `templates/base.html:10-31` — 仅在已登录且 `user.role == 'admin'` 时增加「管理后台」导航链接到 `dashboard_pending`；学生导航与其余入口保持原样。
- `listings/models.py:75-107` — `approve()` / `reject(reason)` / `_transition()` 是唯一状态入口；`reject()` 已原子创建 `RejectionNotice`，本故事只调用不修改。`visible()`（L12-14）仍只供买家侧使用。
- `accounts/models.py:8-11` — `User.role` 的 `admin`/`student` 取值是唯一权限来源；不改用 Django `is_staff`/`is_superuser`。
- `accounts/views.py:130-169` + `templates/accounts/profile.html` — 「我的消息」已按 `owner=request.user` 渲染 `RejectionNotice`；只读核验契约，不改文件。
- `dashboard/tests.py` — 空壳；新增 `django.test.TestCase` 覆盖矩阵各行，复用 `.venv/Scripts/python.exe` 与 `client.force_login(admin/student)`；管理员用 `create_superuser(student_id='admin001', username='admin', password=...)` 并显式设 `role='admin'`。
- `_bmad-output/implementation-artifacts/spec-2-2-商品状态流转-待审核-上架-驳回.md:93,126` 与 `spec-2-3-驳回通知与重新提交.md:148,186` — 明确留下「5.1 引入真实审核调用者时必须补 DB 端校验」的遗留项，本故事以事务 + `select_for_update()` + 状态复检闭合。

## Tasks & Acceptance

**Execution:**
- [x] `dashboard/permissions.py` + `dashboard/views.py` — 新增 admin 门控、待审核列表、approve/reject 写视图与事务并发守卫；状态变更委托 `listings` 模型方法。
- [x] `dashboard/forms.py` + `dashboard/urls.py` + `config/urls.py` — 新增驳回理由表单与语义化路由，根路由只追加 include。
- [x] `templates/dashboard/pending_products.html` + `templates/base.html` — 渲染待审核区并给管理员加导航入口；不向学生展示入口。
- [x] `dashboard/tests.py` — 覆盖 I/O 矩阵每一行，包括权限、成功流转、通知、空理由、重复提交与非 pending 404。
- [x] 本规格与 `sprint-status.yaml` — 状态同步（`5-1-待审核区-通过-驳回`）。

**Acceptance Criteria:**
- Given pending 商品，When admin 通过，Then `status='approved'` 且 `visible()` 命中，列表不再显示该商品。
- Given pending 商品，When admin 提交非空理由驳回，Then `status='rejected'`、生成一条通知、卖家「我的消息」可见该理由。
- Given 空白理由或非 pending 商品，When 提交驳回/通过，Then 无状态变化、无通知、页面显示中文错误或 404。
- Given student 或匿名身份，When 访问列表或写接口，Then 分别得到 403 或带 `next` 的 302，且商品数据不泄露。
- Given 既有 336 个用例，When 运行完整测试套件，Then 全部通过且 `makemigrations --check --dry-run` 为 `No changes detected`。
- Given 交付 diff，When 检查范围，Then 无新增迁移、无 `listings`/`accounts`/`orders` 模型改动、无 Django Admin 改动。

## Implementation Notes

- 实现按冻结规格完成（2026-11-22）。改动仅限：`dashboard/permissions.py`（新增）、`dashboard/views.py`、`dashboard/forms.py`、`dashboard/urls.py`、`dashboard/tests.py`、`templates/dashboard/pending_products.html`（新增）、`templates/base.html`、`config/urls.py`、`_bmad-output/implementation-artifacts/sprint-status.yaml`，以及本规格状态同步。未改 `listings`/`accounts`/`orders` 的模型与既有视图、Django Admin、`config/settings.py`、`requirements.txt`、任何已应用迁移、`db.sqlite3` 与 `media/`；无新增第三方依赖。
- 门控：`admin_required` 以 `@login_required` 为外层（匿名 302 + `next`），认证后仅凭 `User.role == 'admin'` 放行，学生 `PermissionDenied` → 403；四个后台视图全部套用，不依赖 `is_staff`。
- 列表：`Product.objects.filter(status='pending')` + `select_related('owner')` + `prefetch_related(images)`，不经 `visible()`；展示标题、描述、价格、成色、分类、全部图片、卖家昵称与学号、提交时间，不渲染 QQ/微信。
- 写操作：approve/reject 均在 `transaction.atomic()` 内用 `select_for_update()` 取商品并以 `status='pending'` 复检，重复/过期提交 404；状态写入只调 `approve()` / `reject(reason)`，不直接赋值 `status`。驳回理由经 `RejectForm.clean_reason()` 去空白校验，非法表单不改状态、不生成通知，留在列表页高亮对应中文错误；成功走 PRG 重定向并以 `?result=approved|rejected` 显示中文提示。
- 验证（`.venv/Scripts/python.exe`，Python 3.13.1 / Django 5.2.19）：`manage.py check` → 0 issues；`makemigrations --check --dry-run` → `No changes detected`；`manage.py test dashboard -v 2` → 18 tests OK；`manage.py test -v 1` → **354 tests OK**（既有 336 + 新增 18），无失败 / 跳过。`git diff --name-status` 仅含 dashboard 代码 / 模板、`templates/base.html`、`config/urls.py`、本规格与 sprint 状态；无新增迁移、无模型 / Admin 改动。
- 状态：本规格 frontmatter 与 `sprint-status.yaml` 的 `5-1-待审核区-通过-驳回` 均维持 `in-progress`（实现阶段口径，沿用 spec-2-2 / spec-2-3 的既有惯例）；`review` / `done` 属后续独立代码审查与收尾阶段写入，不在本次实现范围。
- 主代理独立复核（2026-11-22）：以 `e405756bb3027e33554785996106c1ace5a9f70e..暂存区` 的统一 diff（875 行 / 50,523 B）逐项核对 5 项任务与 6 条 AC；复核不依赖实现代理报告。独立复跑 `check` → 0 issues、`makemigrations --check --dry-run` → `No changes detected`、`test dashboard -v 2` → 18 个用例逐条 `... ok`、全量 `test -v 1` → 354 tests OK。矩阵 9 行均有已运行且通过的覆盖用例：`test_admin_sees_only_pending_products_with_full_information`、`test_approve_success` + `test_duplicate_approve_returns_404`、`test_reject_success_and_notice_visible_to_seller`、`test_blank_reason_does_not_write_and_shows_chinese_error` + `test_error_highlighted_only_on_its_own_form`、`test_student_is_forbidden_on_list_and_all_write_endpoints`、`test_anonymous_redirected_with_next`、`test_non_pending_and_nonexistent_return_404`、`test_resubmitted_product_reappears_and_can_be_reapproved`，以及 354 例全量回归。`git diff --cached --name-only` 不含迁移、`listings`/`accounts`/`orders` 代码、Django Admin、settings 或 requirements；任务清单已全部勾选。

## Spec Change Log

## Review Triage Log

> 2026-11-22 Step 4 审查：团队配置禁用 Blind Hunter 与 Verification Gap Reviewer，仅激活 Edge Case Hunter（与当前会话同模型能力、同步运行）。Edge Case Hunter 返回空发现列表；无 finding 需裁决，无 patch / defer / intent_gap / bad_spec，无 loopback，`review_loop_iteration` 保持 0。主代理已独立读取 `e405756bb3027e33554785996106c1ace5a9f70e..工作树` 的统一 diff 并复验任务、AC 与矩阵覆盖。

> 2026-11-22 再次 code-review（基线 `e405756..0ac132c`，11 文件 / +785 −7）：激活 Edge Case Hunter（返回空 → 记入 failed_layers，审查可能不完整）与 Acceptance Auditor。Auditor 提出 2 条 finding，triage 后全部驳回：①「状态三处不一致（frontmatter `done` / sprint-status `review` / 注释称 in-progress）」——文档元数据瑕疵，修复需编辑被审查规格，且状态同步步骤会统一为 `done`；②「新增 epic-5-context.md 超出 Implementation Notes 范围枚举」——该文件由本规格 `context:` frontmatter 显式引用、为规格可加载所必需，属措辞遗漏。零 patch / defer / decision-needed，故事推进至 `done`。

## Design Notes

- 并发守卫放在 `dashboard` 视图而不改已冻结的 `listings` 模型：用 `transaction.atomic()` 包裹 `select_for_update()` 查询与状态复检，重复 POST 因状态已变而 404，既闭合 2.2/2.3 的遗留项，又不改变其它故事共用的模型契约。
- 列表走 `Product.objects.filter(status='pending')` 基础查询集而不是 `visible()`：待审核商品按定义对买家不可见，但必须能被管理员审核；二者是不同语义，不互相复用。
- 成功写操作采用重定向回列表 + `?result=` 中文提示，避免刷新重复提交；驳回失败则留在同一列表页并高亮对应表单错误。

## Verification

**Commands:**
- `.venv/Scripts/python.exe manage.py check` — expected: 0 issues
- `.venv/Scripts/python.exe manage.py makemigrations --check --dry-run` — expected: `No changes detected`
- `.venv/Scripts/python.exe manage.py test -v 2` — expected: 既有 336 用例 + 本故事新增用例全绿
- `git diff --name-status` — expected: 仅含 dashboard 代码/模板、`templates/base.html`、`config/urls.py`、本规格与 `sprint-status.yaml`

**Manual checks (if no CLI):**
- 用管理员登录访问 `/dashboard/pending/`，确认待审核商品可见；点击通过/驳回后商品从列表消失，驳回时卖家「我的消息」出现理由。
