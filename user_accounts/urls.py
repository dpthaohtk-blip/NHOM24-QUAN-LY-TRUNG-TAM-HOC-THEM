from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'user_accounts'

urlpatterns = [
    # Trang đăng nhập và đăng xuất
    path('login/', auth_views.LoginView.as_view(template_name='user_accounts/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
        path('', views.home, name='home'),
    # Chức năng đổi mật khẩu
    path('password_change/', auth_views.PasswordChangeView.as_view(
        template_name='user_accounts/password_change.html',
        success_url='/accounts/password_change/done/'
    ), name='password_change'),
    path('password_change/done/', auth_views.PasswordChangeDoneView.as_view(
        template_name='user_accounts/password_change_done.html'
    ), name='password_change_done'),

    # Trang quản lý tài khoản dành riêng cho Admin
    path('manage-users/', views.user_list_admin, name='user_list_admin'),
]