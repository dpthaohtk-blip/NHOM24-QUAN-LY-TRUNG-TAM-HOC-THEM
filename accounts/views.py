from django.shortcuts import render

# Create your views here.
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        if not username or not password:
            messages.error(request, 'Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.')
            return render(request, 'accounts/login.html', {'username': username})

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Đăng nhập thành công. Xin chào {user.username}!')
            next_url = request.GET.get('next') or 'home'
            return redirect(next_url)

        messages.error(request, 'Tên đăng nhập hoặc mật khẩu không chính xác.')
        return render(request, 'accounts/login.html', {'username': username})

    return render(request, 'accounts/login.html')
def logout_view(request):
    logout(request)
    messages.info(request, 'Bạn đã đăng xuất khỏi hệ thống.')
    return redirect('accounts:login')