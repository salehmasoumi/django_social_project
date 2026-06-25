from django.contrib import admin
from .models import Post, Like, Comment


class LikeInLine(admin.TabularInline):
    model = Like
    extra = 0


class CommentInLine(admin.TabularInline):
    model = Comment
    extra = 0
    fk_name = 'post'


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('author', 'created_at', 'is_deleted')
    list_filter = ('is_deleted', 'created_at')
    search_fields = ('author__phone', 'caption')
    inlines = [LikeInLine, CommentInLine]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('user', 'post', 'text', 'created_at', 'is_deleted')
    list_filter = ('is_deleted',)
    search_fields = ('user__phone', 'text')
