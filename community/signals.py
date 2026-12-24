from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from courses.caching import invalidate_catalogue

from .models import Review


@receiver([post_save, post_delete], sender=Review)
def refresh_ratings(**kwargs):
    transaction.on_commit(invalidate_catalogue)
