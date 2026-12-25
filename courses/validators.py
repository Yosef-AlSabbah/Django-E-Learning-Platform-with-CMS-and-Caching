from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.template.defaultfilters import filesizeformat
from django.utils.deconstruct import deconstructible
from django.utils.translation import gettext_lazy as _
from PIL import Image, UnidentifiedImageError

# Image formats browsers display and that cannot carry scripts (no SVG).
IMAGE_FORMATS = {
    'JPEG': {'.jpg', '.jpeg'},
    'PNG': {'.png'},
    'GIF': {'.gif'},
    'WEBP': {'.webp'},
}

FILE_EXTENSIONS = {
    '.csv',
    '.doc',
    '.docx',
    '.epub',
    '.gz',
    '.ipynb',
    '.json',
    '.md',
    '.mp3',
    '.mp4',
    '.odp',
    '.ods',
    '.odt',
    '.pdf',
    '.ppt',
    '.pptx',
    '.py',
    '.rtf',
    '.tar',
    '.tex',
    '.txt',
    '.wav',
    '.webm',
    '.xls',
    '.xlsx',
    '.zip',
}


@deconstructible
class MaxSizeValidator:
    """Limit an upload to the number of bytes in a named setting."""

    def __init__(self, setting_name):
        self.setting_name = setting_name

    def __call__(self, upload):
        limit = getattr(settings, self.setting_name)
        if upload.size > limit:
            raise ValidationError(
                _('This file is too large. The limit is %(limit)s.'),
                code='file_too_large',
                params={'limit': filesizeformat(limit)},
            )

    def __eq__(self, other):
        return isinstance(other, MaxSizeValidator) and self.setting_name == other.setting_name


def validate_document(upload):
    if Path(upload.name).suffix.lower() not in FILE_EXTENSIONS:
        raise ValidationError(
            _('This file type is not allowed. Allowed types: %(types)s.'),
            code='file_type',
            params={'types': ', '.join(sorted(FILE_EXTENSIONS))},
        )


def validate_image(upload):
    """Check the bytes, not only the name, and that the two agree."""
    error = ValidationError(_('Upload a valid JPEG, PNG, GIF or WebP image.'), code='image_type')
    try:
        upload.seek(0)
        with Image.open(upload, formats=list(IMAGE_FORMATS)) as image:
            image_format = image.format
            image.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise error from None
    finally:
        # verify() may close the underlying file; reopen it for saving.
        upload.open()
    if Path(upload.name).suffix.lower() not in IMAGE_FORMATS.get(image_format, ()):
        raise error


# Words used by other pages under /course/, which a course slug would shadow.
RESERVED_SLUGS = {'content', 'create', 'files', 'mine', 'module', 'subject'}


def validate_course_slug(value):
    if value in RESERVED_SLUGS:
        raise ValidationError(
            _('“%(slug)s” is used by the site itself. Choose another one.'),
            code='reserved_slug',
            params={'slug': value},
        )
