# ---------------------------------------------------------------------------
# 退款视图 —— 追加到 orders/views.py
# ---------------------------------------------------------------------------
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import RefundApplyForm
from .models import Order, RefundRequest, approve_refund, reject_refund


@login_required
@require_http_methods(["GET", "POST"])
def refund_apply(request, order_id):
    """买家提交退款申请"""
    order = get_object_or_404(Order, pk=order_id)

    if request.method == "POST":
        form = RefundApplyForm(request.POST)
        if form.is_valid():
            refund = form.save(commit=False)
            refund.order = order
            refund.applicant = request.user
            refund.save()
            messages.success(request, "退款申请已提交，等待卖家处理")
            return redirect("orders:order_detail", pk=order.pk)
    else:
        form = RefundApplyForm(initial={"amount": order.total_price})

    return render(
        request,
        "orders/refund_apply.html",
        {"form": form, "order": order},
    )


@login_required
def refund_detail(request, refund_id):
    refund = get_object_or_404(RefundRequest, pk=refund_id)
    return render(request, "orders/refund_detail.html", {"refund": refund})


@login_required
def refund_approve(request, refund_id):
    """同意退款"""
    ok, msg = approve_refund(refund_id, request.user)
    if ok:
        messages.success(request, msg)
    else:
        messages.error(request, msg)
    return redirect("orders:refund_detail", refund_id=refund_id)


@login_required
def refund_reject(request, refund_id):
    """拒绝退款"""
    reason = request.POST.get("reject_reason", "")
    ok, msg = reject_refund(refund_id, request.user, reason)
    if ok:
        messages.success(request, msg)
    else:
        messages.error(request, msg)
    return redirect("orders:refund_detail", refund_id=refund_id)


@login_required
def refund_list(request):
    """我发起的退款申请"""
    refunds = RefundRequest.objects.filter(applicant=request.user).select_related("order")
    return render(request, "orders/refund_list.html", {"refunds": refunds})
