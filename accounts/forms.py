from django import forms
from django.core.validators import RegexValidator
from .models import User, Profile


phone_validator = RegexValidator(
    regex=r'^09\d{9}$',
    message='شماره موبایل باید با 09 شروع شود و ۱۱ رقم باشد (مثال: 09123456789)'
)


class LoginForm(forms.Form):
    phone = forms.CharField(max_length=11, label='شماره موبایل', validators=[phone_validator])
    password = forms.CharField(widget=forms.PasswordInput, label='رمز عبور')


class RegisterForm(forms.ModelForm):
    phone = forms.CharField(max_length=11, label='شماره موبایل', validators=[phone_validator])
    password1 = forms.CharField(label='رمز عبور', widget=forms.PasswordInput, min_length=6)
    password2 = forms.CharField(label='تکرار رمز عبور', widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ['phone']

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        if User.objects.filter(phone=phone).exists():
            raise forms.ValidationError('این شماره موبایل قبلاً ثبت‌نام کرده است')
        return phone

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('password1')
        p2 = cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError('رمزهای عبور مطابقت ندارند')
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        # FIX: ModelForm بدون فیلد email مقدار آن را '' می‌گذارد که چون
        # email یک‌منحصر (unique) است، دومین ثبت‌نام بدون ایمیل با
        # IntegrityError مواجه می‌شد. با None این تناقض پیش نمی‌آید.
        if not user.email:
            user.email = None
        if commit:
            user.save()
        return user


class ChangePasswordForm(forms.Form):
    old_password = forms.CharField(label='رمز عبور فعلی', widget=forms.PasswordInput)
    new_password1 = forms.CharField(label='رمز عبور جدید', widget=forms.PasswordInput, min_length=6)
    new_password2 = forms.CharField(label='تکرار رمز عبور جدید', widget=forms.PasswordInput)

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('new_password1')
        p2 = cleaned_data.get('new_password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("رمزهای عبور جدید مطابقت ندارند")
        return cleaned_data


class ResetPasswordRequestForm(forms.Form):
    phone = forms.CharField(max_length=11, label='شماره موبایل', validators=[phone_validator])


class EditProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['full_name', 'bio', 'avatar', 'birth_date', 'location']
        widgets = {
            'birth_date': forms.DateInput(attrs={'type': 'date'}),
            'bio': forms.Textarea(attrs={'rows': 3}),
        }
        labels = {
            'full_name': 'نام و نام خانوادگی',
            'bio': 'بیوگرافی',
            'avatar': 'تصویر پروفایل',
            'birth_date': 'تاریخ تولد',
            'location': 'موقعیت مکانی',
        }
