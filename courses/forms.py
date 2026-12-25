import secrets

from django import forms
from django.forms.models import inlineformset_factory
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _

from .models import Course, Module
from .validators import RESERVED_SLUGS


def free_course_slug(title):
    """A course address made from the title, changed until nobody else has it."""
    base = slugify(title)[:180] or f'course-{secrets.token_hex(3)}'
    slug, number = base, 2
    while slug in RESERVED_SLUGS or Course.objects.filter(slug=slug).exists():
        slug = f'{base}-{number}'
        number += 1
    return slug


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ['subject', 'title', 'slug', 'overview']
        labels = {
            'subject': _('Subject'),
            'title': _('Title'),
            'slug': _('Address'),
            'overview': _('Overview'),
        }
        help_texts = {
            'slug': _('The last part of the course link. Leave empty to make one from the title.'),
            'overview': _('What will students be able to do afterwards? Who is it for?'),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['slug'].required = False

    def clean(self):
        data = super().clean()
        if not data.get('slug') and 'slug' not in self.errors and data.get('title'):
            data['slug'] = free_course_slug(data['title'])
        return data


ModuleFormSet = inlineformset_factory(
    Course,
    Module,
    fields=['title', 'description'],
    labels={'title': _('Title'), 'description': _('Description')},
    widgets={'description': forms.Textarea(attrs={'rows': 2})},
    extra=2,
    can_delete=True,
    can_delete_extra=False,
)

# What the forms for each kind of lesson say.
ITEM_LABELS = {
    'title': _('Title'),
    'content': _('Text'),
    'url': _('Video address'),
    'file': _('File'),
}
ITEM_HELP_TEXTS = {
    'text': {
        'content': _(
            'You can use Markdown: **bold**, *italic*, # headings, - lists and ``` for code.'
        )
    },
    'video': {'url': _('A YouTube or Vimeo link, or the address of an MP4 or WebM file.')},
    'image': {'title': _('Also read aloud to people who cannot see the picture.')},
}


def item_form(model):
    return forms.modelform_factory(
        model,
        exclude=['owner', 'created', 'updated'],
        labels=ITEM_LABELS,
        help_texts=ITEM_HELP_TEXTS.get(model._meta.model_name),
        widgets={'content': forms.Textarea(attrs={'rows': 14})},
    )
