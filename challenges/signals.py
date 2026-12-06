from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Achievement, Badge, UserProfile


def sync_badges_for_profile(profile):
    """Automatically award any badges whose point threshold the user has reached."""
    eligible_badges = Badge.objects.filter(points_required__lte=profile.points)
    for badge in eligible_badges:
        Achievement.objects.get_or_create(user=profile.user, badge=badge)


@receiver(post_save, sender=get_user_model())
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        profile = UserProfile.objects.create(user=instance)
        sync_badges_for_profile(profile)


@receiver(post_save, sender=UserProfile)
def award_badges_on_profile_save(sender, instance, **kwargs):
    sync_badges_for_profile(instance)


@receiver(post_save, sender=Badge)
def award_new_badge_to_eligible_users(sender, instance, **kwargs):
    for profile in UserProfile.objects.filter(points__gte=instance.points_required).select_related("user"):
        Achievement.objects.get_or_create(user=profile.user, badge=instance)
