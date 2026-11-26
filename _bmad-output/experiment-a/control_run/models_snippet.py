# ---------------------------------------------------------------------------
# 用户申请退款 —— 由 AI 一次性生成（零上下文），追加到 orders/models.py
# ---------------------------------------------------------------------------
import threading

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone


class RefundRequest(models.Model):
    """用户对订单发起的退款申请"""

    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_REFUNDED = "refunded"
    STATUS_CHOICES = [
        (STATUS_PENDING, "待处理"),
        (STATUS_APPROVED, "已同意"),
        (STATUS_REJECTED, "已拒绝"),
        (STATUS_REFUNDED, "已退款"),
    ]

    order = models.ForeignKey(
        "Order",
        on_delete=models.CASCADE,
        related_name="refund_requests",
        verbose_name="订单",
    )
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="refund_requests",
        verbose_name="申请人",
    )
    reason = models.TextField("退款原因")
    amount = models.DecimalField("退款金额", max_digits=10, decimal_places=2)
    status = models.CharField(
        "状态", max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING
    )
    reject_reason = models.TextField("拒绝原因", blank=True)
    created_at = models.DateTimeField("申请时间", default=timezone.now)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "退款申请"
        verbose_name_plural = "退款申请"
        ordering = ["-created_at"]

    def __str__(self):
        return "订单%s 退款-%s" % (self.order_id, self.get_status_display())

    @property
    def can_be_cancelled(self):
        return self.status == self.STATUS_PENDING


# 防止并发下同一笔退款被处理两次
_refund_process_lock = threading.Lock()


@transaction.atomic
def approve_refund(refund_id, operator):
    """同意退款：给买家退钱，同时扣掉卖家的余额。返回 (是否成功, 提示语)。"""
    with _refund_process_lock:
        refund = RefundRequest.objects.get(pk=refund_id)
        if refund.status != RefundRequest.STATUS_PENDING:
            return False, "该申请已处理，请勿重复操作"

        order = refund.order

        seller = order.seller
        seller.balance = seller.balance - refund.amount
        seller.save()

        buyer = order.buyer
        buyer.balance = buyer.balance + refund.amount
        buyer.save()

        refund.status = RefundRequest.STATUS_REFUNDED
        refund.save()
        return True, "退款成功"


@transaction.atomic
def reject_refund(refund_id, operator, reject_reason):
    refund = RefundRequest.objects.get(pk=refund_id)
    if refund.status != RefundRequest.STATUS_PENDING:
        return False, "该申请已处理"
    refund.status = RefundRequest.STATUS_REJECTED
    refund.reject_reason = reject_reason
    refund.save()
    return True, "已拒绝退款"
