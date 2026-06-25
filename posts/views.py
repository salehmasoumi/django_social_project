from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Comment, Post, Like
from .forms import PostForm, CommentForm
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.http import JsonResponse


def post_list(request):
    posts = Post.objects.filter(is_deleted=False).order_by('-created_at')
    return render(request, 'posts/post_list.html', {'posts': posts})


def post_detail(request, slug):
    post = get_object_or_404(Post, slug=slug, is_deleted=False)
    comments = Comment.objects.filter(
        post=post, parent=None, is_deleted=False
    ).order_by('-created_at')
    comment_form = CommentForm()
    # FIX: نام متغیر از posts (که برای یک شیء تکی گمراه‌کننده بود) به post تغییر کرد
    context = {'post': post, 'comments': comments, 'comment_form': comment_form}
    return render(request, 'posts/post_details.html', context)


@login_required
@require_POST
def like_post(request):
    post_id = request.POST.get('post_id')
    if post_id is not None:
        post = get_object_or_404(Post, id=post_id)
        user = request.user
        existing_like = Like.objects.filter(post=post, user=user)
        if existing_like.exists():
            existing_like.delete()
            liked = False
        else:
            Like.objects.create(post=post, user=user)
            liked = True

        # FIX: قبلاً فقط JsonResponse برمی‌گشت در حالی که فرم HTML معمولی
        # (بدون AJAX) صفحه را reload می‌کرد و کاربر JSON خام می‌دید.
        # حالا برای درخواست‌های معمولی (non-AJAX) به همان صفحه بازمی‌گردیم.
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'liked': liked, 'likes_count': post.liked_count()})
        return redirect(request.META.get('HTTP_REFERER', 'posts:post_list'))

    return JsonResponse({'error': 'post_id missing'}, status=400)


@login_required
def create_post(request):
    """
    FIX: این view اصلاً در پروژه وجود نداشت — کاربران هیچ راهی
    برای ساخت پست جدید نداشتند.
    """
    form = PostForm(request.POST or None, request.FILES or None)

    if request.method == 'POST':
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            messages.success(request, 'پست با موفقیت منتشر شد')
            return redirect('posts:posts_detail', slug=post.slug)
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{error}')

    return render(request, 'posts/post_form.html', {'form': form})


@login_required
@require_POST
def add_comment(request, slug):
    """
    FIX: ارسال کامنت قبلاً فقط در جاوااسکریپت سمت کلاینت شبیه‌سازی می‌شد
    و هیچ‌چیزی واقعاً در دیتابیس ذخیره نمی‌شد.
    """
    post = get_object_or_404(Post, slug=slug, is_deleted=False)
    form = CommentForm(request.POST)
    parent_id = request.POST.get('parent_id')

    if form.is_valid():
        comment = form.save(commit=False)
        comment.user = request.user
        comment.post = post
        if parent_id:
            comment.parent = get_object_or_404(Comment, id=parent_id, post=post)
        comment.save()
        messages.success(request, 'دیدگاه شما ثبت شد')
    else:
        messages.error(request, 'متن دیدگاه نمی‌تواند خالی باشد')

    return redirect('posts:posts_detail', slug=post.slug)


@login_required
@require_POST
def delete_post(request, slug):
    """
    FIX: حذف پست (فقط توسط نویسنده‌ی همان پست) — soft delete با is_deleted
    """
    post = get_object_or_404(Post, slug=slug)
    if post.author != request.user:
        messages.error(request, 'شما اجازه‌ی حذف این پست را ندارید')
        return redirect('posts:posts_detail', slug=slug)

    post.is_deleted = True
    post.save(update_fields=['is_deleted'])
    messages.success(request, 'پست حذف شد')
    return redirect('posts:post_list')


@login_required
@require_POST
def delete_comment(request, comment_id):
    """
    FIX: حذف کامنت (فقط توسط نویسنده‌ی همان کامنت) — soft delete با is_deleted
    """
    comment = get_object_or_404(Comment, id=comment_id)
    if comment.user != request.user:
        messages.error(request, 'شما اجازه‌ی حذف این دیدگاه را ندارید')
        return redirect('posts:posts_detail', slug=comment.post.slug)

    comment.is_deleted = True
    comment.save(update_fields=['is_deleted'])
    messages.success(request, 'دیدگاه حذف شد')
    return redirect('posts:posts_detail', slug=comment.post.slug)