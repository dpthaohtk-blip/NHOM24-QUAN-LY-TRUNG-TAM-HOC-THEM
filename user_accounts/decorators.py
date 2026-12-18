from functools import wraps
from django.http import HttpResponseForbidden
from django.shortcuts import redirect
from .models import UserProfile


def role_required(allowed_roles=None):
    """
    Decorator kiểm tra vai trò của người dùng trước khi cho phép truy cập view.
    Cách dùng: @role_required(allowed_roles=['admin', 'staff'])
    """
    # Chuyển sang set và tránh dùng list làm giá trị mặc định của tham số
    allowed = set(allowed_roles or ())

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            # 1. Chưa đăng nhập -> chuyển hướng về trang đăng nhập
            if not request.user.is_authenticated:
                return redirect('user_accounts:login')

            # 2. Tài khoản tối cao (superuser) -> luôn được phép truy cập
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)

            # 3. Kiểm tra vai trò trong hồ sơ UserProfile
            try:
                user_role = request.user.userprofile.role
            except UserProfile.DoesNotExist:
                return HttpResponseForbidden(
                    "<h1>403 - Lỗi phân quyền!</h1>"
                    "<p>Tài khoản của bạn chưa được thiết lập hồ sơ phân quyền (UserProfile).</p>"
                )

            if user_role in allowed:
                return view_func(request, *args, **kwargs)

            return HttpResponseForbidden(
                "<h1>403 - Truy cập bị từ chối!</h1>"
                "<p>Bạn không có quyền truy cập vào trang này.</p>"
            )

        return _wrapped_view

    return decorator