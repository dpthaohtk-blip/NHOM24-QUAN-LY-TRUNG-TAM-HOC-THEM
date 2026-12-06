from functools import wraps
from django.shortcuts import redirect
from django.http import HttpResponseForbidden
from .models import UserProfile

def role_required(allowed_roles=[]):
    """
    Decorator kiểm tra vai trò của người dùng.
    Cách dùng: @role_required(allowed_roles=['admin', 'staff'])
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            # 1. Nếu chưa đăng nhập -> đẩy về trang login
            if not request.user.is_authenticated:
                return redirect('user_accounts:login')
            
            # 2. Nếu là tài khoản tối cao (superuser) -> luôn cho phép qua
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            
            # 3. Kiểm tra vai trò trong UserProfile
            try:
                user_role = request.user.userprofile.role
                if user_role in allowed_roles:
                    return view_func(request, *args, **kwargs)
                else:
                    return HttpResponseForbidden("<h1>403 - Truy cập bị từ chối!</h1><p>Bạn không có quyền truy cập vào trang này.</p>")
            except UserProfile.DoesNotExist:
                return HttpResponseForbidden("<h1>403 - Lỗi phân quyền!</h1><p>Tài khoản của bạn chưa được thiết lập hồ sơ phân quyền (UserProfile).</p>")
                
        return _wrapped_view
    return decorator