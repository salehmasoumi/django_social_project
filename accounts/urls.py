from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    path('changepassword/', views.change_password_view, name='changepassword'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.edit_profile_view, name='edit_profile'),
    # FIX: مسیر جدید برای دیدن پروفایل سایر کاربران بر اساس شماره موبایل
    path('profile/<str:phone>/', views.profile_view, name='user_profile'),
    path('password_reset/', views.password_reset_request_view, name='password_reset'),
    path('password_reset_confirm/<uidb64>/<token>/', views.password_reset_confirm_view, name='password_reset_confirm'),
    path('follow/<int:user_id>/', views.follow, name='follow'),
]
