from django.conf import settings
from django.db import models


class MessageQuerySet(models.QuerySet):
    def visible(self):
        return self.filter(removed_on=None)


class Message(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='chat_messages',
        on_delete=models.CASCADE,
    )
    course = models.ForeignKey(
        'courses.Course',
        related_name='chat_messages',
        on_delete=models.CASCADE,
    )
    content = models.TextField()
    sent_on = models.DateTimeField(auto_now_add=True)
    # Removed messages are hidden, not deleted, so the site's administrator can
    # still look into a complaint.
    removed_on = models.DateTimeField(null=True, blank=True)
    removed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='+',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )

    objects = MessageQuerySet.as_manager()

    class Meta:
        # For the newest messages of one course.
        indexes = [models.Index(fields=['course', '-id'])]

    def __str__(self):
        return f'{self.user} on {self.course} at {self.sent_on}'

    def as_event(self):
        """The message as the chat page receives it."""
        return {
            'type': 'chat_message',
            'id': self.pk,
            'message': self.content,
            'user': self.user.get_username(),
            'name': self.user.get_full_name() or self.user.get_username(),
            'datetime': self.sent_on.isoformat(),
        }
