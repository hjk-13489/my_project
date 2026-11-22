from django.db import transaction
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST, require_safe

from listings.models import Product, ProductImage

from .forms import RejectForm
from .permissions import admin_required


def _render_pending(request, reject_form=None, error_product_pk=None):
    """渲染待审核列表；待审核商品按基础查询集的 status='pending' 取回，不经 visible()。"""
    products = list(
        Product.objects.filter(status='pending')
        .select_related('owner')
        .prefetch_related(
            Prefetch('images', queryset=ProductImage.objects.order_by('pk'))
        )
    )
    return render(request, 'dashboard/pending_products.html', {
        'products': products,
        'products_empty': not products,
        'reject_form': reject_form or RejectForm(),
        'error_product_pk': error_product_pk,
        'result': request.GET.get('result', ''),
    })


@admin_required
@require_safe
def dashboard_home(request):
    """后台首页：重定向到待审核区。"""
    return redirect('dashboard_pending')


@admin_required
@require_safe
def pending_products_view(request):
    """待审核区：管理员只读查看全部 pending 商品的信息、图片、价格与卖家。"""
    return _render_pending(request)


@admin_required
@require_POST
def approve_product_view(request, pk):
    """审核通过：在事务内加锁取商品并复检仍为 pending，状态变更委托模型层。"""
    with transaction.atomic():
        # select_for_update() 取锁 + status 复检：重复/过期提交命中非 pending 即 404，无写入。
        product = get_object_or_404(
            Product.objects.select_for_update(), pk=pk, status='pending'
        )
        product.approve()
    return redirect(reverse('dashboard_pending') + '?result=approved')


@admin_required
@require_POST
def reject_product_view(request, pk):
    """审核驳回：理由非空校验 + 事务加锁复检，状态/通知均由 reject() 原子生成。"""
    form = RejectForm(request.POST)
    invalid = not form.is_valid()
    with transaction.atomic():
        # 无论表单是否合法，先加锁复检；非 pending / 不存在一律 404，且不产生写入或通知。
        product = get_object_or_404(
            Product.objects.select_for_update(), pk=pk, status='pending'
        )
        if not invalid:
            # reject() 内部同事务生成 RejectionNotice，卖家「我的消息」无需改动即可见。
            product.reject(form.cleaned_data['reason'])
    if invalid:
        # 空理由：留在同一列表页高亮对应表单错误，商品仍 pending、通知数不变。
        return _render_pending(request, reject_form=form, error_product_pk=product.pk)
    return redirect(reverse('dashboard_pending') + '?result=rejected')
