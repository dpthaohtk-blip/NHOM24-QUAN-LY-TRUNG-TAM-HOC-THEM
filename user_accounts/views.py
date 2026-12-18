from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from .decorators import role_required
from .models import UserProfile


@role_required(allowed_roles=['admin'])
def user_list_admin(request):
    """Hiển thị toàn bộ tài khoản và cho phép Admin cập nhật vai trò trực tiếp trên bảng."""
    users = User.objects.select_related('userprofile').all().order_by('-date_joined')
    valid_roles = {code for code, _ in UserProfile.ROLE_CHOICES}

    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        new_role = request.POST.get('role', '').strip()

        # Kiểm tra giá trị role gửi lên phải nằm trong 4 vai trò hợp lệ
        if new_role not in valid_roles:
            messages.error(request, "Vai trò được chọn không hợp lệ.")
            return redirect('user_accounts:user_list_admin')

        target_user = get_object_or_404(User, id=user_id)

        # Tránh trường hợp Admin thường tự đổi quyền mình xuống vai trò thấp hơn rồi mất quyền vào trang
        if target_user == request.user and not request.user.is_superuser and new_role != 'admin':
            messages.warning(request, "Bạn không thể tự hạ quyền quản trị của chính mình.")
            return redirect('user_accounts:user_list_admin')

        profile, _ = UserProfile.objects.get_or_create(user=target_user)
        profile.role = new_role
        profile.save()
        messages.success(
            request,
            f"Đã cập nhật quyền của '{target_user.username}' thành {profile.get_role_display()}!",
        )
        return redirect('user_accounts:user_list_admin')

    return render(
        request,
        'user_accounts/user_list_admin.html',
        {'users': users, 'role_choices': UserProfile.ROLE_CHOICES},
    )


@login_required
def home(request):
    """Trang tổng quan sau khi đăng nhập, truyền vai trò để hiển thị menu chức năng phù hợp."""
    profile = getattr(request.user, 'userprofile', None)

    if request.user.is_superuser:
        role = 'admin'
    else:
        role = profile.role if profile else None

    return render(request, 'user_accounts/home.html', {'role': role})