from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy
from . import views

app_name = 'user_accounts'

urlpatterns = [
    # Trang chủ tổng quan sau khi đăng nhập
    path('', views.home, name='home'),

    # Đăng nhập & Đăng xuất (sử dụng Auth Views có sẵn của Django)
    path(
        'login/',
        auth_views.LoginView.as_view(template_name='user_accounts/login.html'),
        name='login',
    ),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Đổi mật khẩu (dùng reverse_lazy để khớp đúng route dù gắn ở tiền tố nào trong config/urls.py)
    path(
        'password_change/',
        auth_views.PasswordChangeView.as_view(
            template_name='user_accounts/password_change.html',
            success_url=reverse_lazy('user_accounts:password_change_done'),
        ),
        name='password_change',
    ),
    path(
        'password_change/done/',
        auth_views.PasswordChangeDoneView.as_view(
            template_name='user_accounts/password_change_done.html',
        ),
        name='password_change_done',
    ),

    # Trang quản lý danh sách & phân quyền tài khoản (chỉ dành cho Admin)
    path('manage-users/', views.user_list_admin, name='user_list_admin'),
]