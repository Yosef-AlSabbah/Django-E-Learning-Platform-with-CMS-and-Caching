"""How far students are in their courses."""

from dataclasses import dataclass

from django.db.models import Count

from courses.models import Content

from .models import Certificate, Completion


@dataclass(frozen=True)
class Progress:
    done: int = 0
    total: int = 0

    @property
    def percent(self):
        return self.done * 100 // self.total if self.total else 0

    @property
    def finished(self):
        return self.total > 0 and self.done >= self.total


def _count(queryset, course_field):
    rows = queryset.order_by().values(course_field).annotate(n=Count('pk', distinct=True))
    return {row[course_field]: row['n'] for row in rows}


def progress_by_course(user, courses):
    """Map each course id to the user's progress, in two queries for any number of courses."""
    ids = [course.pk for course in courses]
    totals = _count(Content.objects.filter(module__course__in=ids), 'module__course')
    done = _count(
        Completion.objects.filter(user=user, content__module__course__in=ids),
        'content__module__course',
    )
    return {pk: Progress(done.get(pk, 0), totals.get(pk, 0)) for pk in ids}


def course_progress(user, course):
    return progress_by_course(user, [course])[course.pk]


def finished_modules(user, course):
    """Ids of the modules in which nothing is left to do."""
    totals = _count(Content.objects.filter(module__course=course), 'module')
    done = _count(
        Completion.objects.filter(user=user, content__module__course=course), 'content__module'
    )
    return {pk for pk, total in totals.items() if done.get(pk, 0) >= total}


def award_certificate(user, course):
    """Give the certificate once everything is done. Returns it when it is new."""
    if not course_progress(user, course).finished:
        return None
    certificate, created = Certificate.objects.get_or_create(
        user=user,
        course=course,
        defaults={
            'student_name': user.get_full_name() or user.get_username(),
            'course_title': course.title,
            'instructor_name': course.owner.get_full_name() or course.owner.get_username(),
        },
    )
    return certificate if created else None
