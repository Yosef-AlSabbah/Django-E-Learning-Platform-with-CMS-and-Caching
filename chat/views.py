from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, render

from courses.models import Course


@login_required
def course_chat_room(request, course_id):
    course = get_object_or_404(Course, pk=course_id)
    if not course.can_access(request.user):
        return HttpResponseForbidden()

    latest_messages = course.chat_messages.select_related('user').order_by('-id')[:50]
    return render(
        request,
        'chat/chat_room.html',
        {
            'course': course,
            'latest_messages': reversed(latest_messages),
        },
    )
