"""Turn lesson text into safe HTML."""

import markdown
import nh3
from django.utils.safestring import mark_safe

TAGS = {
    'a', 'blockquote', 'br', 'code', 'del', 'em', 'h3', 'h4', 'h5', 'h6', 'hr', 'img', 'li',
    'ol', 'p', 'pre', 'strong', 'sub', 'sup', 'table', 'tbody', 'td', 'th', 'thead', 'tr', 'ul',
}  # fmt: skip
ATTRIBUTES = {
    'a': {'href', 'title'},
    'code': {'class'},
    'img': {'src', 'alt', 'title'},
    'ol': {'start'},
}


def render_markdown(text):
    html = markdown.markdown(
        text,
        extensions=['fenced_code', 'nl2br', 'sane_lists', 'tables', 'toc'],
        # The page title and the lesson title take levels one and two.
        extension_configs={'toc': {'baselevel': 3}},
        output_format='html',
    )
    clean = nh3.clean(
        html,
        tags=TAGS,
        attributes=ATTRIBUTES,
        url_schemes={'http', 'https', 'mailto'},
        # Wide code scrolls, so the keyboard must be able to reach it.
        set_tag_attribute_values={'pre': {'tabindex': '0'}},
        link_rel='noopener noreferrer nofollow',
    )
    return mark_safe(clean)
