from django.test import TestCase, Client
from django.urls import reverse

from accounts.models import User
from .models import Post, Comment, Like


class PostModelTests(TestCase):
    def test_slug_auto_generated(self):
        user = User.objects.create_user(phone='09150000001', password='Pass12345')
        post = Post.objects.create(author=user, caption='تست')
        self.assertTrue(post.slug.startswith('09150000001'))

    def test_liked_count(self):
        user = User.objects.create_user(phone='09150000002', password='Pass12345')
        post = Post.objects.create(author=user, caption='تست')
        self.assertEqual(post.liked_count(), 0)
        Like.objects.create(user=user, post=post)
        self.assertEqual(post.liked_count(), 1)


class CreatePostViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(phone='09160000001', password='Pass12345')
        self.client = Client()
        self.client.login(phone='09160000001', password='Pass12345')

    def test_create_post_with_caption_only(self):
        """رگرسیون: قبلاً هیچ راهی برای ساخت پست وجود نداشت."""
        response = self.client.post(reverse('posts:create_post'), {'caption': 'یک کپشن ساده'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Post.objects.filter(caption='یک کپشن ساده').exists())

    def test_create_post_empty_fails(self):
        response = self.client.post(reverse('posts:create_post'), {'caption': ''})
        self.assertEqual(response.status_code, 200)  # برمی‌گردد به فرم با خطا
        self.assertFalse(Post.objects.filter(caption='').exists())

    def test_create_post_requires_login(self):
        anon_client = Client()
        response = anon_client.get(reverse('posts:create_post'))
        self.assertEqual(response.status_code, 302)  # ریدایرکت به صفحه‌ی ورود


class CommentViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(phone='09170000001', password='Pass12345')
        self.post = Post.objects.create(author=self.user, caption='پست تستی')
        self.client = Client()
        self.client.login(phone='09170000001', password='Pass12345')

    def test_add_comment(self):
        """رگرسیون: قبلاً ارسال دیدگاه فقط در جاوااسکریپت شبیه‌سازی می‌شد."""
        url = reverse('posts:add_comment', kwargs={'slug': self.post.slug})
        response = self.client.post(url, {'text': 'دیدگاه تستی'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Comment.objects.filter(text='دیدگاه تستی', post=self.post).exists())

    def test_reply_to_comment(self):
        parent = Comment.objects.create(user=self.user, post=self.post, text='کامنت اصلی')
        url = reverse('posts:add_comment', kwargs={'slug': self.post.slug})
        self.client.post(url, {'text': 'پاسخ', 'parent_id': parent.id})
        reply = Comment.objects.get(text='پاسخ')
        self.assertEqual(reply.parent_id, parent.id)

    def test_delete_own_comment(self):
        comment = Comment.objects.create(user=self.user, post=self.post, text='حذف شو')
        url = reverse('posts:delete_comment', kwargs={'comment_id': comment.id})
        self.client.post(url)
        comment.refresh_from_db()
        self.assertTrue(comment.is_deleted)

    def test_cannot_delete_others_comment(self):
        other = User.objects.create_user(phone='09170000002', password='Pass12345')
        comment = Comment.objects.create(user=other, post=self.post, text='کامنت دیگری')
        url = reverse('posts:delete_comment', kwargs={'comment_id': comment.id})
        self.client.post(url)
        comment.refresh_from_db()
        self.assertFalse(comment.is_deleted)


class DeletePostViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(phone='09180000001', password='Pass12345')
        self.other = User.objects.create_user(phone='09180000002', password='Pass12345')
        self.post = Post.objects.create(author=self.user, caption='پست تستی')
        self.client = Client()
        self.client.login(phone='09180000001', password='Pass12345')

    def test_owner_can_delete(self):
        url = reverse('posts:delete_post', kwargs={'slug': self.post.slug})
        self.client.post(url)
        self.post.refresh_from_db()
        self.assertTrue(self.post.is_deleted)

    def test_deleted_post_returns_404(self):
        self.post.is_deleted = True
        self.post.save()
        url = reverse('posts:posts_detail', kwargs={'slug': self.post.slug})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_non_owner_cannot_delete(self):
        other_client = Client()
        other_client.login(phone='09180000002', password='Pass12345')
        url = reverse('posts:delete_post', kwargs={'slug': self.post.slug})
        other_client.post(url)
        self.post.refresh_from_db()
        self.assertFalse(self.post.is_deleted)


class LikePostViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(phone='09190000001', password='Pass12345')
        self.post = Post.objects.create(author=self.user, caption='پست تستی')
        self.client = Client()
        self.client.login(phone='09190000001', password='Pass12345')

    def test_like_and_unlike_toggle(self):
        url = reverse('posts:like_post')
        self.client.post(url, {'post_id': self.post.id})
        self.assertTrue(Like.objects.filter(post=self.post, user=self.user).exists())
        self.client.post(url, {'post_id': self.post.id})
        self.assertFalse(Like.objects.filter(post=self.post, user=self.user).exists())

    def test_like_via_ajax_returns_json(self):
        url = reverse('posts:like_post')
        response = self.client.post(
            url, {'post_id': self.post.id},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('liked', response.json())

    def test_like_via_normal_form_redirects(self):
        """رگرسیون: قبلاً فرم HTML معمولی JSON خام برمی‌گرداند به‌جای ریدایرکت."""
        url = reverse('posts:like_post')
        response = self.client.post(url, {'post_id': self.post.id})
        self.assertEqual(response.status_code, 302)
