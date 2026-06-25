from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserCreationForm, UserChangeForm

from .models import User, Profile


class CustomUserCreationForm(UserCreationForm):
    """
    فرم پیش‌فرض جنگو برای ساخت کاربر در پنل ادمین به فیلد username نیاز دارد.
    این فرم برای هماهنگی با USERNAME_FIELD='phone' بازنویسی شده است.
    """
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('phone',)


class CustomUserChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User
        fields = '__all__'


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'پروفایل'


class UserAdmin(BaseUserAdmin):
    add_form = CustomUserCreationForm
    form = CustomUserChangeForm
    model = User
    inlines = [ProfileInline]

    list_display = ('phone', 'email', 'is_active', 'is_staff', 'date_joined')
    list_filter = ('is_staff', 'is_active')

    fieldsets = (
        (None, {'fields': ('phone', 'password', 'email')}),
        ('دسترسی‌ها', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('تاریخ‌ها', {'fields': ('last_login', 'date_joined')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('phone', 'email', 'password1', 'password2', 'is_staff', 'is_superuser'),
        }),
    )

    search_fields = ('phone', 'email')
    ordering = ('-date_joined',)
    filter_horizontal = ('groups', 'user_permissions',)


# ثبت مدل‌ها در ادمین
admin.site.register(User, UserAdmin)