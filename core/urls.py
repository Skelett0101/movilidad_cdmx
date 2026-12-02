from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = 'core'

urlpatterns = [
    path('', auth_views.LoginView.as_view(template_name='core/login.html',
                                          redirect_authenticated_user=True), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('redirigir/', views.redirigir, name='redirigir'),
    path('sin-rol/', views.sin_rol, name='sin_rol'),
    path('api/auth/login', views.api_login, name='api_login'),
    path('api/auth/register', views.api_register, name='api_register'),
]
