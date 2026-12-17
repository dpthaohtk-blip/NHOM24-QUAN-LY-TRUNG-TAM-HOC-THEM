from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib import messages
from .models import UserProfile
from .decorators import role_required
from django.contrib.auth.decorators import login_required
@role_required(allowed_roles=['admin'])
def user_list_admin(request):
    # Lấy danh sách tất cả tài khoản kèm thông tin phân quyền
    users = User.objects.select_related('userprofile').all().order_by('-date_joined')
    
    # Xử lý khi Admin đổi vai trò trực tiếp trên bảng
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        new_role = request.POST.get('role')
        target_user = get_object_or_404(User, id=user_id)
        
        profile, _ = UserProfile.objects.get_or_create(user=target_user)
        profile.role = new_role
        profile.save()
        messages.success(request, f"Đã cập nhật quyền của '{target_user.username}' thành {profile.get_role_display()}!")
        return redirect('user_accounts:user_list_admin')

    return render(request, 'user_accounts/user_list_admin.html', {'users': users})

@login_required
def home(request):
    profile = getattr(request.user, 'userprofile', None)

    if request.user.is_superuser:
        role = 'admin'
    else:
        role = profile.role if profile else None

    return render(request, 'user_accounts/home.html', {
        'role': role
    })