from django.test import TestCase, Client
from django.urls import reverse

from .models import User, Profile


class UserModelTests(TestCase):
    def test_create_user_with_phone(self):
        user = User.objects.create_user(phone='09120000001', password='Pass12345')
        self.assertEqual(user.phone, '09120000001')
        self.assertTrue(user.check_password('Pass12345'))

    def test_profile_auto_created_on_user_creation(self):
        """مهم‌ترین تست: Profile باید خودکار ساخته شود (سیگنال post_save)."""
        user = User.objects.create_user(phone='09120000002', password='Pass12345')
        self.assertTrue(Profile.objects.filter(user=user).exists())


class RegisterViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = reverse('accounts:register')

    def test_register_success(self):
        response = self.client.post(self.url, {
            'phone': '09120000003',
            'password1': 'Pass12345',
            'password2': 'Pass12345',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(phone='09120000003').exists())

    def test_register_two_users_without_email_does_not_conflict(self):
        """رگرسیون: دو کاربر بدون ایمیل نباید با UNIQUE constraint برخورد کنند."""
        self.client.post(self.url, {
            'phone': '09120000004', 'password1': 'Pass12345', 'password2': 'Pass12345',
        })
        response = self.client.post(self.url, {
            'phone': '09120000005', 'password1': 'Pass12345', 'password2': 'Pass12345',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(phone='09120000005').exists())

    def test_register_password_mismatch_fails(self):
        self.client.post(self.url, {
            'phone': '09120000006', 'password1': 'Pass12345', 'password2': 'Different',
        })
        self.assertFalse(User.objects.filter(phone='09120000006').exists())

    def test_register_invalid_phone_format_fails(self):
        self.client.post(self.url, {
            'phone': '12345', 'password1': 'Pass12345', 'password2': 'Pass12345',
        })
        self.assertFalse(User.objects.filter(phone='12345').exists())


class LoginViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(phone='09130000001', password='Pass12345')
        self.client = Client()
        self.url = reverse('accounts:login')

    def test_login_success(self):
        response = self.client.post(self.url, {'phone': '09130000001', 'password': 'Pass12345'})
        self.assertEqual(response.status_code, 302)

    def test_login_wrong_password_fails(self):
        response = self.client.post(self.url, {'phone': '09130000001', 'password': 'wrong'})
        self.assertEqual(response.status_code, 200)  # روی همان صفحه می‌ماند


class ProfileViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(phone='09140000001', password='Pass12345')
        self.other = User.objects.create_user(phone='09140000002', password='Pass12345')
        self.client = Client()
        self.client.login(phone='09140000001', password='Pass12345')

    def test_own_profile_loads(self):
        response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(response.status_code, 200)

    def test_other_user_profile_loads(self):
        """رگرسیون: قبلاً امکان دیدن پروفایل سایر کاربران اصلاً وجود نداشت."""
        response = self.client.get(reverse('accounts:user_profile', kwargs={'phone': self.other.phone}))
        self.assertEqual(response.status_code, 200)

    def test_follow_and_unfollow(self):
        url = reverse('accounts:follow', kwargs={'user_id': self.other.id})
        self.client.post(url)
        self.assertTrue(self.other.profile.followers.filter(id=self.user.id).exists())
        self.client.post(url)  # toggle again -> unfollow
        self.assertFalse(self.other.profile.followers.filter(id=self.user.id).exists())

    def test_cannot_follow_self(self):
        url = reverse('accounts:follow', kwargs={'user_id': self.user.id})
        self.client.post(url)
        self.assertFalse(self.user.profile.followers.filter(id=self.user.id).exists())

    def test_follow_requires_post_not_get(self):
        """رگرسیون: قبلاً follow با GET هم کار می‌کرد که برای تغییر state ایمن نیست."""
        url = reverse('accounts:follow', kwargs={'user_id': self.other.id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 405)
