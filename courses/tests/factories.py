"""Small helpers that build test data. Used by the tests of every app."""

import itertools
from io import BytesIO

from django.contrib.auth.models import Permission, User
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image as PillowImage

from courses.models import Content, Course, Module, Subject, Text

PASSWORD = 'correct-horse-battery'
_numbers = itertools.count(1)


def make_user(username=None, **kwargs):
    username = username or f'user{next(_numbers)}'
    return User.objects.create_user(username, password=PASSWORD, **kwargs)


def make_instructor(username=None):
    user = make_user(username)
    user.user_permissions.set(
        Permission.objects.filter(
            content_type__app_label='courses',
            codename__in=['view_course', 'add_course', 'change_course', 'delete_course'],
        )
    )
    return user


def make_subject(**kwargs):
    number = next(_numbers)
    kwargs.setdefault('title', f'Subject {number}')
    kwargs.setdefault('slug', f'subject-{number}')
    return Subject.objects.create(**kwargs)


def make_course(owner=None, **kwargs):
    number = next(_numbers)
    kwargs.setdefault('title', f'Course {number}')
    kwargs.setdefault('slug', f'course-{number}')
    kwargs.setdefault('overview', 'An overview.')
    kwargs.setdefault('status', Course.Status.PUBLISHED)
    kwargs.setdefault('subject', None)
    kwargs['subject'] = kwargs['subject'] or make_subject()
    return Course.objects.create(owner=owner or make_instructor(), **kwargs)


def make_module(course=None, title='Module', **kwargs):
    return Module.objects.create(course=course or make_course(), title=title, **kwargs)


def make_text(module, title='Lesson', content='Lesson body'):
    item = Text.objects.create(owner=module.course.owner, title=title, content=content)
    return Content.objects.create(module=module, item=item)


def image_upload(name='picture.png', image_format='PNG'):
    buffer = BytesIO()
    PillowImage.new('RGB', (4, 4), 'navy').save(buffer, image_format)
    return SimpleUploadedFile(name, buffer.getvalue())
