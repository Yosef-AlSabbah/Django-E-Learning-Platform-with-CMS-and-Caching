"""How far students are in their courses."""

from collections import Counter, defaultdict
from dataclasses import dataclass

from django.db.models import Count

from courses.models import Content
from quizzes.models import Attempt, Quiz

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


def _count(queryset, group, item='pk'):
    rows = queryset.order_by().values(group).annotate(n=Count(item, distinct=True))
    return Counter({row[group]: row['n'] for row in rows})


def _totals(courses, group):
    """Lessons plus quizzes, counted for each course or module."""
    lessons = Content.objects.filter(module__course__in=courses)
    quizzes = Quiz.objects.ready().filter(module__course__in=courses)
    return _count(lessons, group) + _count(quizzes, group)


def _done(user, courses, group):
    """Lessons marked as done plus quizzes passed."""
    lessons = Completion.objects.filter(user=user, content__module__course__in=courses)
    quizzes = Attempt.objects.filter(
        user=user, passed=True, quiz__in=Quiz.objects.ready(), quiz__module__course__in=courses
    )
    return _count(lessons, f'content__{group}') + _count(quizzes, f'quiz__{group}', 'quiz')


def progress_by_course(user, courses):
    """Map each course id to the user's progress, in a few queries for any number of courses."""
    ids = [course.pk for course in courses]
    totals = _totals(ids, 'module__course')
    done = _done(user, ids, 'module__course')
    return {pk: Progress(done[pk], totals[pk]) for pk in ids}


def course_progress(user, course):
    return progress_by_course(user, [course])[course.pk]


def progress_by_student(course):
    """Map the id of each student who did something in the course to their progress."""
    total = sum(_totals([course.pk], 'module__course').values())
    lessons = Completion.objects.filter(content__module__course=course)
    quizzes = Attempt.objects.filter(
        passed=True, quiz__in=Quiz.objects.ready(), quiz__module__course=course
    )
    done = _count(lessons, 'user') + _count(quizzes, 'user', 'quiz')
    return defaultdict(
        lambda: Progress(0, total), {pk: Progress(n, total) for pk, n in done.items()}
    )


def progress_by_module(user, course):
    """Map each module id to the user's progress. Modules without lessons are left out."""
    done = _done(user, [course.pk], 'module')
    return {pk: Progress(done[pk], total) for pk, total in _totals([course.pk], 'module').items()}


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
