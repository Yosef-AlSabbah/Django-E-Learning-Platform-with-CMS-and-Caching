from functools import partial

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Q
from django.db.models.signals import m2m_changed, post_save
from django.dispatch import receiver

from courses.models import Course


def close_chats(course_ids, user_ids):
    send = async_to_sync(get_channel_layer().group_send)
    for course_id in course_ids:
        send(f'chat_{course_id}', {'type': 'enrolment_ended', 'users': list(user_ids)})


@receiver(m2m_changed, sender=Course.students.through)
def leave_chat(instance, action, reverse, pk_set, **kwargs):
    """Someone who is no longer in a course must not keep reading its chat."""
    if action != 'post_remove' or not pk_set:
        return
    courses, users = (pk_set, [instance.pk]) if reverse else ([instance.pk], pk_set)
    # Robust: leaving a course works even when Redis is down.
    transaction.on_commit(partial(close_chats, courses, users), robust=True)


@receiver(post_save, sender=User)
def close_chats_of_inactive_account(instance, **kwargs):
    if instance.is_active:
        return
    courses = Course.objects.filter(Q(owner=instance) | Q(students=instance))
    courses = list(courses.values_list('pk', flat=True).distinct())
    transaction.on_commit(partial(close_chats, courses, [instance.pk]), robust=True)
