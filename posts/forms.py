from django import forms
from .models import Post, Comment


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['image', 'caption']
        widgets = {
            'image': forms.ClearableFileInput(attrs={'id': 'id_image', 'accept': 'image/*'}),
            'caption': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'یک توضیح برای پست خود بنویسید...',
            }),
        }
        labels = {
            'image': 'تصویر پست',
            'caption': 'کپشن',
        }

    def clean(self):
        cleaned_data = super().clean()
        image = cleaned_data.get('image')
        caption = cleaned_data.get('caption')
        # FIX: جلوگیری از ساخت پست کاملاً خالی (بدون تصویر و بدون متن)
        if not image and not caption:
            raise forms.ValidationError('پست باید حداقل شامل تصویر یا کپشن باشد')
        return cleaned_data


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['text']
        widgets = {
            'text': forms.TextInput(attrs={'placeholder': 'دیدگاه خود را بنویسید...'}),
        }
        labels = {'text': ''}
