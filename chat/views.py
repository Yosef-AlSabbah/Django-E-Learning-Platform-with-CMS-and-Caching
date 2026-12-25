from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _

from courses.models import Course


@login_required
def course_chat_room(request, course_id):
    course = get_object_or_404(Course, pk=course_id)
    if not course.can_access(request.user):
        raise PermissionDenied

    latest_messages = list(course.chat_messages.select_related('user').order_by('-id')[:50])
    for message in latest_messages:
        message.is_mine = message.user_id == request.user.pk
    return render(
        request,
        'chat/chat_room.html',
        {
            'course': course,
            'latest_messages': reversed(latest_messages),
            'texts': {
                'connecting': _('Connecting…'),
                'open': _('Connected'),
                'closed': _('Disconnected'),
                'me': _('You'),
                'invalid': _('That message could not be sent.'),
                'too_long': _('That message is too long.'),
                'too_fast': _('You are sending messages too quickly. Wait a few seconds.'),
            },
        },
    )
