from pathlib import Path

from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.core.files.images import get_image_dimensions
from django.db import models
from django.db.models import Q
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from .fields import OrderField
from .validators import (
    MaxSizeValidator,
    validate_course_slug,
    validate_document,
    validate_image,
)
from .video import parse_video


class Subject(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title


class CourseQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=Course.Status.PUBLISHED)

    def visible_to(self, user):
        """Published courses, plus drafts the user teaches or already joined."""
        if not user.is_authenticated:
            return self.published()
        if user.is_superuser:
            return self
        # A subquery keeps later joins and counts free of duplicate rows.
        joined = Course.students.through.objects.filter(user=user).values('course')
        return self.filter(Q(status=Course.Status.PUBLISHED) | Q(owner=user) | Q(pk__in=joined))


class Course(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', _('Draft')
        PUBLISHED = 'published', _('Published')

    owner = models.ForeignKey(User, related_name='courses_created', on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, related_name='courses', on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, validators=[validate_course_slug])
    overview = models.TextField()
    status = models.CharField(max_length=10, choices=Status, default=Status.DRAFT, db_index=True)
    created = models.DateTimeField(auto_now_add=True)
    students = models.ManyToManyField(User, related_name='courses_joined', blank=True)

    objects = CourseQuerySet.as_manager()

    class Meta:
        ordering = ['-created']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('course_detail', args=[self.slug])

    @property
    def is_published(self):
        return self.status == self.Status.PUBLISHED

    def can_moderate(self, user):
        return user.is_superuser or self.owner_id == user.pk

    def can_access(self, user):
        """Whether the user may open the lessons, files and chat."""
        if not user.is_authenticated:
            return False
        return (
            user.is_superuser
            or self.owner_id == user.pk
            or self.students.filter(pk=user.pk).exists()
        )


class Module(models.Model):
    course = models.ForeignKey(Course, related_name='modules', on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    order = OrderField(blank=True, for_fields=['course'])

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f'{self.order}. {self.title}'


class ItemBase(models.Model):
    owner = models.ForeignKey(User, related_name='%(class)s_related', on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    def __str__(self):
        return self.title

    def render(self):
        return render_to_string(
            template_name=f'courses/content/{self._meta.model_name}.html',
            context={
                'item': self,
            },
        )


class Content(models.Model):
    module = models.ForeignKey(Module, related_name='contents', on_delete=models.CASCADE)
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        limit_choices_to={'model__in': ('text', 'video', 'image', 'file')},
    )
    object_id = models.PositiveIntegerField()
    item = GenericForeignKey('content_type', 'object_id')
    order = OrderField(blank=True, for_fields=['module'])

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f'{self.order}. {self.item}'


class Text(ItemBase):
    content = models.TextField()


class UploadedItem(ItemBase):
    class Meta:
        abstract = True

    def get_file_url(self):
        """Address that checks access, unlike a direct link to the media folder."""
        return reverse('course_item_file', args=[self._meta.model_name, self.pk])

    @property
    def filename(self):
        return Path(self.file.name).name


class File(UploadedItem):
    file = models.FileField(
        upload_to='files',
        validators=[MaxSizeValidator('MAX_FILE_UPLOAD_SIZE'), validate_document],
    )


class Image(UploadedItem):
    file = models.FileField(
        upload_to='images',
        validators=[MaxSizeValidator('MAX_IMAGE_UPLOAD_SIZE'), validate_image],
    )
    # Lets the browser keep the space free while a picture loads. Empty for
    # pictures from before these columns existed.
    width = models.PositiveIntegerField(null=True, editable=False)
    height = models.PositiveIntegerField(null=True, editable=False)

    def save(self, *args, **kwargs):
        if self.file and not self.file._committed:
            try:
                self.width, self.height = get_image_dimensions(self.file)
            except (OSError, ValueError):
                self.width = self.height = None
        super().save(*args, **kwargs)


class Video(ItemBase):
    url = models.URLField()

    @property
    def player(self):
        return parse_video(self.url)
