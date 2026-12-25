import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse


class Completion(models.Model):
    """A lesson that a student has marked as done."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name='completions', on_delete=models.CASCADE
    )
    content = models.ForeignKey(
        'courses.Content', related_name='completions', on_delete=models.CASCADE
    )
    completed_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'content'], name='one_completion_per_lesson')
        ]

    def __str__(self):
        return f'{self.user}: {self.content}'


class Bookmark(models.Model):
    """The module a student opened last in a course."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name='bookmarks', on_delete=models.CASCADE
    )
    course = models.ForeignKey('courses.Course', related_name='bookmarks', on_delete=models.CASCADE)
    module = models.ForeignKey('courses.Module', related_name='bookmarks', on_delete=models.CASCADE)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'course'], name='one_bookmark_per_course')
        ]

    def __str__(self):
        return f'{self.user}: {self.module}'


class Certificate(models.Model):
    """Proof that a student finished a course.

    Names are copied, so a certificate stays true when a course is renamed or
    deleted later.
    """

    code = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name='certificates', on_delete=models.CASCADE
    )
    course = models.ForeignKey(
        'courses.Course', related_name='certificates', null=True, on_delete=models.SET_NULL
    )
    student_name = models.CharField(max_length=310)
    course_title = models.CharField(max_length=200)
    instructor_name = models.CharField(max_length=310)
    issued_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-issued_on']
        constraints = [
            models.UniqueConstraint(fields=['user', 'course'], name='one_certificate_per_course')
        ]

    def __str__(self):
        return f'{self.student_name}: {self.course_title}'

    def get_absolute_url(self):
        return reverse('certificate', args=[self.code])
