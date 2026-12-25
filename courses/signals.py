from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .caching import invalidate_catalogue
from .models import Content, Course, File, Image, Module, Subject


@receiver([post_save, post_delete], sender=Subject)
@receiver([post_save, post_delete], sender=Course)
@receiver([post_save, post_delete], sender=Module)
def refresh_catalogue(sender, **kwargs):
    transaction.on_commit(invalidate_catalogue)


@receiver(post_delete, sender=Content)
def delete_item(sender, instance, **kwargs):
    """Remove the item itself; a generic relation does not cascade to it."""
    model = instance.content_type.model_class()
    if model is not None:
        for item in model.objects.filter(pk=instance.object_id):
            item.delete()


@receiver(post_delete, sender=File)
@receiver(post_delete, sender=Image)
def delete_uploaded_file(sender, instance, **kwargs):
    if instance.file:
        name, storage = instance.file.name, instance.file.storage
        transaction.on_commit(lambda: storage.delete(name))
