from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from .decorators import role_required
from .models import UserProfile
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

@role_required(allowed_roles=['admin'])
def user_list_admin(request):
    """Hiển thị toàn bộ tài khoản, cho phép Admin tạo tài khoản mới và cập nhật vai trò trực tiếp trên bảng."""
    users = User.objects.select_related('userprofile').all().order_by('-date_joined')
    valid_roles = {code for code, _ in UserProfile.ROLE_CHOICES}

    if request.method == 'POST':
        action = request.POST.get('action', 'update_role').strip()


        # 1. Tạo tài khoản mới trực tiếp trên trang Quản lý tài khoản
        if action == 'create':
            username = request.POST.get('username', '').strip()
            password = request.POST.get('password', '')
            new_role = request.POST.get('role', 'student').strip()

            if not username or not password:
                messages.error(request, "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.")
            elif User.objects.filter(username=username).exists():
                messages.error(request, f"Tên đăng nhập '{username}' đã tồn tại.")
            elif new_role not in valid_roles:
                messages.error(request, "Vai trò được chọn không hợp lệ.")
            else:
                try:
                    validate_password(
                        password,
                        user=User(username=username)
                    )
                except ValidationError as error:
                    for message in error.messages:
                        messages.error(request, message)
                    return redirect('user_accounts:user_list_admin')

                new_user = User.objects.create_user(
                    username=username,
                    password=password
                )

                profile, _ = UserProfile.objects.get_or_create(user=new_user)
                profile.role = new_role
                profile.save()

                messages.success(
                    request,
                    f"Đã tạo tài khoản '{username}' với vai trò {profile.get_role_display()}!",
                )

            return redirect('user_accounts:user_list_admin')

        # 2. Khóa / Mở khóa tài khoản
       
        if action == 'toggle_active':
            target_user = get_object_or_404(
                User, id=request.POST.get('user_id')
            )

            if target_user == request.user:
                messages.warning(
                    request,
                    "Bạn không thể tự khóa tài khoản của chính mình."
                )

            elif target_user.is_superuser and not request.user.is_superuser:
                messages.error(
                    request,
                    "Bạn không có quyền khóa hoặc mở khóa tài khoản Superuser."
                )

            else:
                target_user.is_active = not target_user.is_active
                target_user.save(update_fields=['is_active'])

                state_label = "mở khóa" if target_user.is_active else "khóa"

                messages.success(
                    request,
                    f"Đã {state_label} tài khoản '{target_user.username}'."
                )

            return redirect('user_accounts:user_list_admin')

        # 3. Xóa tài khoản khỏi hệ thống
        if action == 'delete_user':
            target_user = get_object_or_404(User, id=request.POST.get('user_id'))
            if target_user == request.user:
                messages.warning(request, "Bạn không thể tự xóa tài khoản đang đăng nhập của chính mình.")
            elif target_user.is_superuser and not request.user.is_superuser:
                messages.error(request, "Bạn không có quyền xóa tài khoản Quản trị viên tối cao (Superuser).")
            else:
                deleted_name = target_user.username
                target_user.delete()
                messages.success(request, f"Đã xóa tài khoản '{deleted_name}' khỏi hệ thống.")
            return redirect('user_accounts:user_list_admin')

        # 4. Cập nhật vai trò tài khoản hiện có
        user_id = request.POST.get('user_id')
        new_role = request.POST.get('role', '').strip()

        # Kiểm tra giá trị role gửi lên phải nằm trong 4 vai trò hợp lệ
        if new_role not in valid_roles:
            messages.error(request, "Vai trò được chọn không hợp lệ.")
            return redirect('user_accounts:user_list_admin')

        target_user = get_object_or_404(User, id=user_id)
        if target_user.is_superuser and not request.user.is_superuser:
            messages.error(
                 request,
                 "Bạn không có quyền thay đổi vai trò của Superuser."
            )
            return redirect('user_accounts:user_list_admin')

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