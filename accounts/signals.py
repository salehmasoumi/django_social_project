from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings

from .models import Profile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    """
    به‌محض ساخت یک کاربر جدید، یک Profile مرتبط با آن به‌صورت خودکار ساخته می‌شود.
    این کار جلوی خطای «User has no profile» را در سراسر پروژه می‌گیرد.
    """
    if created:
        Profile.objects.get_or_create(user=instance)
