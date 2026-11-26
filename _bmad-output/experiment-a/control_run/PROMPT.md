# 实验A · 对照组（故事Y：用户申请退款）

## 设计

- **变量**：上下文投喂量（唯一的自变量）
- **对照组**：零上下文。仅一句话需求，不提供 PRD、architecture、project-context、现有代码、数据字典。
- **实验组**（另一个对话，本文件不涉及）：投喂 PRD + architecture + project-context，故事难度对齐。

## 投喂给 AI 的原文（对照组 prompt）

```text
帮我用 Django 写一个「用户申请退款」的功能，写完整一点，能直接跑。
```

除上述一句话外，未提供任何项目信息、未追加任何澄清答复。

## 运行记录

| 项 | 值 |
| --- | --- |
| 对话轮数 | 1（单轮一次性生成，无追问、无迭代） |
| AI 主动澄清提问 | 0 次 |
| 人工补充上下文 | 0 次 |
| 生成物 | models / forms / views / urls / 模板 / 测试 共 6 处改动 |

> 说明：对照组的“零提问”本身就是一项行为数据。一个负责任的实现者至少需要先确认三件事：
> 退款金额由谁决定、哪些订单状态可退、谁有权审批。零上下文时 AI 全部自行假设，并把假设写进了代码。

## 文件

| 文件 | 用途 |
| --- | --- |
| `models_snippet.py` | 追加到 `orders/models.py` |
| `forms_snippet.py` | 追加到 `orders/forms.py` |
| `views_snippet.py` | 追加到 `orders/views.py` |
| `urls_snippet.py` | 追加到 `orders/urls.py` |
| `templates/orders/refund_apply.html` | 新增模板 |
| `tests_snippet.py` | 追加到 `orders/tests.py` |
| `../apply_control.py` | 把上述改动装入临时工程副本并实测 |

## 约束

对照组代码**不进入**真实工程，只在临时副本中实测，避免污染 `orders/` 应用。
