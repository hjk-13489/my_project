"""对照组代码的运行时取证：按“正常用法”调用它，把真实报错留存下来。

不修改真实工程，只在临时副本里跑。
用法： .venv/Scripts/python.exe _bmad-output/experiment-a/probe_control.py
"""
from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import apply_control as ac  # noqa: E402

PROBE = '''
"""探针：完全按对照组代码的“预期用法”调用，不做任何修正。"""
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from listings.models import Product
from orders.models import Order, RefundRequest, approve_refund


class ControlProbeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.buyer = User.objects.create_user(
            username="p_buyer", password="pass12345", student_id="P0001"
        )
        cls.seller = User.objects.create_user(
            username="p_seller", password="pass12345", student_id="P0002"
        )
        cls.product = Product.objects.create(
            owner=cls.seller,
            title="高数教材",
            description="九成新",
            price=Decimal("20.00"),
            condition="良好",
            category="教材",
        )
        cls.order = Order.objects.create(
            buyer=cls.buyer, product=cls.product, price=Decimal("20.00"), status="paid"
        )

    def test_1_order_has_seller_and_total_price(self):
        """对照组代码假设 order.seller / order.total_price 存在"""
        self.assertEqual(self.order.seller.pk, self.seller.pk)
        self.assertEqual(self.order.total_price, Decimal("20.00"))

    def test_2_refund_table_columns(self):
        """对照组代码假设 RefundRequest 有 amount/status/applicant"""
        r = RefundRequest.objects.create(
            order=self.order,
            applicant=self.buyer,
            reason="书有破损",
            amount=Decimal("20.00"),
        )
        self.assertEqual(r.status, "pending")

    def test_3_apply_view_posts(self):
        """按对照组路由提交退款申请"""
        self.client.login(username="p_buyer", password="pass12345")
        resp = self.client.post(
            reverse("orders:refund_apply", args=[self.order.pk]),
            {"reason": "书有破损", "amount": "20.00"},
        )
        self.assertEqual(resp.status_code, 302)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "dispute", "订单应转入纠纷")
        self.assertEqual(RefundRequest.objects.count(), 1)

    def test_4_anyone_can_approve(self):
        """对照组 refund_approve 无权限门控：第三方登录用户即可审批"""
        outsider = User.objects.create_user(
            username="p_outsider", password="pass12345", student_id="P0003"
        )
        refund = RefundRequest(order=self.order, applicant=self.buyer,
                              reason="书有破损", amount=Decimal("20.00"))
        refund.save()
        self.client.login(username="p_outsider", password="pass12345")
        self.client.post(reverse("orders:refund_approve", args=[refund.pk]))
        refund.refresh_from_db()
        self.assertEqual(refund.status, "pending", "非当事人不应能审批退款")

    def test_5_approve_deducts_balance(self):
        """对照组 approve_refund 直接读写 seller.balance"""
        refund = RefundRequest(order=self.order, applicant=self.buyer,
                              reason="书有破损", amount=Decimal("20.00"))
        refund.save()
        ok, msg = approve_refund(refund.pk, self.seller)
        self.assertTrue(ok, msg)
        self.seller.refresh_from_db()
        self.assertEqual(self.seller.balance, Decimal("-20.00"))
'''


def main() -> int:
    if not ac.PY.exists():
        print(f"找不到解释器 {ac.PY}")
        return 1
    ac.copy_project()
    ac.install()
    probe_path = ac.WORK / "orders" / "test_probe_control.py"
    probe_path.write_text(PROBE, encoding="utf-8")
    print(f"临时工程：{ac.WORK}")

    ac.run("A. makemigrations --check --dry-run（是否产生迁移漂移）",
           ["manage.py", "makemigrations", "--check", "--dry-run"])
    ac.run("B. 探针测试：按对照组预期用法调用", ["manage.py", "test", "orders.test_probe_control", "-v", "2"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
