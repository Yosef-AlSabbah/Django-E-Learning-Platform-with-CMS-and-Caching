from django import template
from django.templatetags.static import static
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from courses.covers import cloth_for, draw_cover
from courses.markdown import render_markdown

register = template.Library()


@register.filter
def model_name(obj):
    try:
        return obj._meta.model_name
    except AttributeError:
        return None


@register.filter
def markdown(text):
    return render_markdown(text)


@register.filter
def person(user):
    """The name to show for a user."""
    return user.get_full_name() or user.get_username()


@register.filter
def cloth(subject_id):
    """The dark colour of a subject's covers, for white text."""
    return cloth_for(subject_id)[2]


@register.simple_tag
def cover_art(seed, subject_id=0):
    # Built from fixed shapes and numbers; no text from people ends up in it.
    return mark_safe(draw_cover(str(seed), subject_id))


@register.simple_tag
def icon(name):
    """A decorative icon from ``static/icons.svg``. Put a label next to it."""
    direction = ' flip' if name in ('next', 'previous', 'send') else ''
    return format_html(
        '<svg class="icon{}" aria-hidden="true" focusable="false"><use href="{}#{}"/></svg>',
        direction,
        static('icons.svg'),
        name,
    )
