"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView

urlpatterns = [
    path(
        "",
        login_required(
            TemplateView.as_view(template_name="catalog/home.html"),
            login_url="login",
        ),
        name="home",
    ),      
      path(
        "accounts/login/",
        LoginView.as_view(
            template_name="user_accounts/login.html",
            next_page="home",
        ),
        name="login",
    ),
    path("catalog/", include("catalog.urls")),
    path('admin/', admin.site.urls),
    path('finance/', include('finance.urls')),
]
