# ---------------------------------------------------------------------------
# 退款路由 —— 追加到 orders/urls.py 的 urlpatterns
# ---------------------------------------------------------------------------
from django.urls import path

from . import views

urlpatterns += [
    path("orders/<int:order_id>/refund/", views.refund_apply, name="refund_apply"),
    path("refunds/", views.refund_list, name="refund_list"),
    path("refunds/<int:refund_id>/", views.refund_detail, name="refund_detail"),
    path("refunds/<int:refund_id>/approve/", views.refund_approve, name="refund_approve"),
    path("refunds/<int:refund_id>/reject/", views.refund_reject, name="refund_reject"),
]
