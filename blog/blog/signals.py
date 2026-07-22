from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import UserProfile


@receiver(post_save, sender=User)
def manage_user_profile(sender, instance, created, **kwargs):
    """用户保存时自动管理资料"""
    if created:
        UserProfile.objects.create(user=instance)
    elif hasattr(instance, 'userprofile'):
        instance.userprofile.save()
