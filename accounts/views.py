from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from .models import User, Profile
from .forms import (
    LoginForm, RegisterForm, ChangePasswordForm,
    ResetPasswordRequestForm, EditProfileForm,
)
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.urls import reverse
from django.core.mail import send_mail

token_generator = PasswordResetTokenGenerator()


def password_reset_request_view(request):
    form = ResetPasswordRequestForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            phone = form.cleaned_data['phone']
            try:
                user = User.objects.get(phone=phone)
            except User.DoesNotExist:
                messages.error(request, 'کاربر یافت نشد')
                return redirect('posts:post_list')

            if not user.email:
                # FIX: اگر کاربر ایمیلی ثبت نکرده باشد send_mail با خطا متوقف می‌شد
                messages.error(
                    request,
                    'برای این حساب ایمیلی ثبت نشده است. لطفاً با پشتیبانی تماس بگیرید.'
                )
                return redirect('posts:post_list')

            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = token_generator.make_token(user)
            reset_link = request.build_absolute_uri(
                reverse('accounts:password_reset_confirm',
                        kwargs={'uidb64': uid, 'token': token})
            )
            send_mail(
                "بازیابی رمز عبور",
                f'برای بازیابی رمز عبور روی لینک زیر کلیک کنید:\n{reset_link}',
                'mpubgsm1399@gmail.com',
                [user.email],
                fail_silently=False,
            )
            messages.success(request, 'لینک بازیابی رمز عبور به ایمیل شما ارسال شد')
            return redirect('posts:post_list')
    return render(request, 'accounts/password_reset.html', {'form': form})


def password_reset_confirm_view(request, uidb64, token):
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and token_generator.check_token(user, token):
        form = ChangePasswordForm(request.POST or None)
        if request.method == 'POST':
            if form.is_valid():
                user.set_password(form.cleaned_data['new_password1'])
                user.save()
                messages.success(request, 'رمز عبور با موفقیت تغییر کرد')
                return redirect('accounts:login')
        return render(request, 'accounts/password_reset_confirm.html', {'form': form})
    else:
        messages.error(request, 'لینک بازیابی نامعتبر یا منقضی شده است')
        return redirect('posts:post_list')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('posts:post_list')

    form = LoginForm(request.POST or None)

    if request.method == 'POST':
        if form.is_valid():
            phone = form.cleaned_data['phone']
            password = form.cleaned_data['password']
            user = authenticate(request, phone=phone, password=password)

            if user is not None:
                login(request, user)
                messages.success(request, 'با موفقیت وارد شدید')
                return redirect('posts:post_list')
            else:
                messages.error(request, 'رمز عبور یا شماره موبایل اشتباه است')

    return render(request, 'account/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.success(request, 'با موفقیت خارج شدید')
    return redirect('posts:post_list')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('posts:post_list')

    form = RegisterForm(request.POST or None)

    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, 'ثبت‌نام با موفقیت انجام شد. اکنون می‌توانید وارد شوید')
            return redirect('accounts:login')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{error}')

    return render(request, 'account/register.html', {'form': form})


@login_required
def change_password_view(request):
    form = ChangePasswordForm(request.POST or None)

    if request.method == 'POST':
        if form.is_valid():
            if not request.user.check_password(form.cleaned_data['old_password']):
                messages.error(request, "رمز عبور فعلی اشتباه است")
            else:
                request.user.set_password(form.cleaned_data['new_password1'])
                request.user.save()
                messages.success(request, 'رمز عبور با موفقیت تغییر یافت')
                return redirect('posts:post_list')

    return render(request, 'accounts/change_password.html', {'form': form})


@login_required
def profile_view(request, phone=None):
    """
    اگر phone ارسال شود پروفایل همان کاربر نمایش داده می‌شود،
    در غیر این صورت پروفایل کاربر لاگین‌شده نمایش داده می‌شود.
    FIX: قبلاً این view همیشه فقط پروفایل request.user را نشان می‌داد
    و امکان دیدن پروفایل سایر کاربران اصلاً وجود نداشت.
    """
    if phone:
        target_user = get_object_or_404(User, phone=phone)
    else:
        target_user = request.user

    profile, _ = Profile.objects.get_or_create(user=target_user)
    posts = target_user.posts.filter(is_deleted=False).order_by('-created_at')
    is_own_profile = target_user == request.user
    is_following = profile.followers.filter(id=request.user.id).exists()

    context = {
        'profile': profile,
        'posts': posts,
        'is_own_profile': is_own_profile,
        'is_following': is_following,
    }
    return render(request, 'accounts/profile.html', context)


@login_required
def edit_profile_view(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    form = EditProfileForm(request.POST or None, request.FILES or None, instance=profile)

    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, 'پروفایل با موفقیت بروزرسانی شد')
            return redirect('accounts:profile')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{error}')

    return render(request, 'accounts/edit_profile.html', {'form': form})


@login_required
@require_POST
def follow(request, user_id):
    # FIX: تبدیل به POST-only برای جلوگیری از تغییر وضعیت با درخواست GET
    user = request.user
    to_follow = get_object_or_404(User, id=user_id)

    if user == to_follow:
        messages.error(request, 'شما نمی‌توانید خودتان را دنبال کنید')
        return redirect('accounts:profile')

    target_profile, _ = Profile.objects.get_or_create(user=to_follow)

    if target_profile.followers.filter(id=user.id).exists():
        target_profile.followers.remove(user)
        messages.success(request, f'دنبال کردن {to_follow.phone} لغو شد')
    else:
        target_profile.followers.add(user)
        messages.success(request, f'{to_follow.phone} را دنبال کردید')

    return redirect('accounts:user_profile', phone=to_follow.phone)
