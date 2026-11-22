from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def admin_required(view_func):
    """后台视图统一门控：匿名 302 到登录页（带 next），学生 403。

    @login_required 为外层，先处理未登录；认证后再判断 role。角色唯一来源为
    accounts.User.role，不依赖 Django 的 is_staff / is_superuser。
    """

    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if request.user.role != 'admin':
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return _wrapped
