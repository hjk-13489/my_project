# ---------------------------------------------------------------------------
# 退款功能测试 —— 追加到 orders/tests.py
# ---------------------------------------------------------------------------
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Order, RefundRequest, approve_refund


class RefundFlowTests(TestCase):
    def setUp(self):
        self.buyer = User.objects.create_user(username="buyer01", password="pass1234")
        self.seller = User.objects.create_user(username="seller01", password="pass1234")
        self.order = Order.objects.create(
            buyer=self.buyer,
            seller=self.seller,
            total_price=Decimal("20.00"),
            status="paid",
        )

    def test_apply_refund_creates_record(self):
        self.client.login(username="buyer01", password="pass1234")
        resp = self.client.post(
            reverse("orders:refund_apply", args=[self.order.pk]),
            {"reason": "书有破损", "amount": "20.00"},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(RefundRequest.objects.count(), 1)
        refund = RefundRequest.objects.first()
        self.assertEqual(refund.status, RefundRequest.STATUS_PENDING)

    def test_approve_refund_returns_money(self):
        refund = RefundRequest.objects.create(
            order=self.order,
            applicant=self.buyer,
            reason="书有破损",
            amount=Decimal("20.00"),
        )
        ok, _ = approve_refund(refund.pk, self.seller)
        self.assertTrue(ok)
        refund.refresh_from_db()
        self.assertEqual(refund.status, RefundRequest.STATUS_REFUNDED)
