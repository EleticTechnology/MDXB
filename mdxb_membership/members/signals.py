"""Signal handlers."""
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Member


@receiver(post_save, sender=Member)
def member_created_handler(sender, instance, created, **kwargs):
    """Hook to extend with future side-effects on member creation."""
    if created:
        # placeholder — could create welcome notification etc.
        pass
