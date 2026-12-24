from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _


class Review(models.Model):
    """What a student thinks of a course. One per student and course."""

    course = models.ForeignKey('courses.Course', related_name='reviews', on_delete=models.CASCADE)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name='reviews', on_delete=models.CASCADE
    )
    rating = models.PositiveSmallIntegerField(
        _('Rating'), validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    text = models.TextField(_('Your review'), blank=True, max_length=2000)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated', '-pk']
        constraints = [
            models.UniqueConstraint(fields=['course', 'user'], name='one_review_per_student'),
            models.CheckConstraint(
                condition=models.Q(rating__range=(1, 5)), name='rating_from_1_to_5'
            ),
        ]

    def __str__(self):
        return f'{self.user}, {self.course}: {self.rating}'


class Announcement(models.Model):
    """News from the instructor to everyone in a course."""

    course = models.ForeignKey(
        'courses.Course', related_name='announcements', on_delete=models.CASCADE
    )
    title = models.CharField(_('Title'), max_length=200)
    body = models.TextField(_('Message'), help_text=_('You can use Markdown.'))
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created', '-pk']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        url = reverse('community:announcements', args=[self.course_id])
        return f'{url}#announcement-{self.pk}'
