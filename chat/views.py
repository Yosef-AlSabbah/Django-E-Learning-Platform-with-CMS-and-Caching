from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _

from courses.models import Course

PAGE_SIZE = 50


def get_course(request, course_id):
    course = get_object_or_404(Course, pk=course_id)
    if not course.can_access(request.user):
        raise PermissionDenied
    return course


def get_messages(course, **filters):
    """The newest messages first, and whether there are more."""
    messages = course.chat_messages.visible().filter(**filters).select_related('user')
    messages = list(messages.order_by('-id')[: PAGE_SIZE + 1])
    return messages[:PAGE_SIZE], len(messages) > PAGE_SIZE


@login_required
def course_messages(request, course_id):
    """Earlier messages (?before=id), or those missed while offline (?after=id)."""
    course = get_course(request, course_id)
    filters = {}
    for name, lookup in (('before', 'id__lt'), ('after', 'id__gt')):
        if name in request.GET:
            try:
                filters[lookup] = min(int(request.GET[name]), 2**63 - 1)
            except ValueError:
                return HttpResponseBadRequest()
    messages, more = get_messages(course, **filters)
    return JsonResponse(
        {'messages': [message.as_event() for message in reversed(messages)], 'more': more}
    )


@login_required
def course_chat_room(request, course_id):
    course = get_course(request, course_id)
    latest_messages, has_earlier = get_messages(course)
    for message in latest_messages:
        message.is_mine = message.user_id == request.user.pk
        message.is_removable = message.is_mine or course.can_moderate(request.user)
    return render(
        request,
        'chat/chat_room.html',
        {
            'course': course,
            'can_moderate': course.can_moderate(request.user),
            'has_earlier': has_earlier,
            'latest_messages': reversed(latest_messages),
            'texts': {
                'connecting': _('Connecting…'),
                'open': _('Connected'),
                'closed': _('Disconnected'),
                'me': _('You'),
                'invalid': _('That message could not be sent.'),
                'confirm_remove': _('Remove this message for everyone?'),
                'not_removed': _('That message could not be removed.'),
                'not_loaded': _('Earlier messages could not be loaded. Try again.'),
                'too_long': _('That message is too long.'),
                'too_fast': _('You are sending messages too quickly. Wait a few seconds.'),
            },
        },
    )
