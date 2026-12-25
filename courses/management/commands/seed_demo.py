from io import BytesIO

from django.conf import settings
from django.contrib.auth.models import Permission, User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from chat.models import Message
from community.models import Announcement, Review
from courses import demo
from courses.models import Content, Course, File, Image, Module, Subject, Text, Video
from quizzes.models import Choice, Question, Quiz
from students.models import Completion
from students.progress import award_certificate

PASSWORD = 'learn-together'  # noqa: S105 - public on purpose, local use only


class Command(BaseCommand):
    help = 'Fill a local site with example courses and accounts.'

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                'Demo accounts have a public password, so this only runs with DEBUG=True.'
            )
        if Course.objects.filter(slug__in=[c['slug'] for c in demo.COURSES]).exists():
            self.stdout.write('The demo courses are already here. Nothing was changed.')
            return
        with transaction.atomic():
            self.create()
        self.stdout.write(self.style.SUCCESS('Demo site ready. Sign in with:'))
        for username in ('demo-instructor', 'demo-student'):
            self.stdout.write(f'  {username} / {PASSWORD}')

    def create(self):
        subjects = {
            slug: Subject.objects.get_or_create(slug=slug, defaults={'title': title})[0]
            for title, slug in demo.SUBJECTS
        }
        people = {
            username: self.create_user(username, first, last)
            for username, first, last in demo.INSTRUCTORS + demo.STUDENTS
        }
        teaching = Permission.objects.filter(
            content_type__app_label='courses', content_type__model='course'
        )
        for username, _, _ in demo.INSTRUCTORS:
            people[username].user_permissions.add(*teaching)

        students = [people[username] for username, _, _ in demo.STUDENTS]
        for position, data in enumerate(demo.COURSES):
            course = Course.objects.create(
                owner=people[data['owner']],
                subject=subjects[data['subject']],
                status=Course.Status.PUBLISHED,
                **{key: data[key] for key in ('title', 'slug', 'overview')},
            )
            for title, description, items in data['modules']:
                module = Module.objects.create(course=course, title=title, description=description)
                for kind, item_title, value in items:
                    self.create_item(module, kind, item_title, value)
            for module_title, title, questions in demo.QUIZZES.get(course.slug, []):
                self.create_quiz(course.modules.get(title=module_title), title, questions)
            # The student account keeps two courses to discover.
            course.students.add(*(students[1:] if position < 2 else students[: position + 1]))
            for title, body in demo.ANNOUNCEMENTS.get(course.slug, []):
                Announcement.objects.create(course=course, title=title, body=body)
            for username, rating, text in demo.REVIEWS.get(course.slug, []):
                Review.objects.create(
                    course=course, user=people[username], rating=rating, text=text
                )
            for username, text in demo.CHAT.get(course.slug, []):
                Message.objects.create(user=people[username], course=course, content=text)

        self.create_progress(people['demo-student'])

    def create_progress(self, student):
        for slug, share in demo.PROGRESS.items():
            course = student.courses_joined.get(slug=slug)
            contents = list(Content.objects.filter(module__course=course).order_by('module', 'pk'))
            for content in contents[: round(len(contents) * share)]:
                Completion.objects.create(user=student, content=content)
            award_certificate(student, course)

    def create_user(self, username, first_name, last_name):
        user, created = User.objects.get_or_create(
            username=username, defaults={'first_name': first_name, 'last_name': last_name}
        )
        if created:
            user.set_password(PASSWORD)
            user.save()
        return user

    def create_quiz(self, module, title, questions):
        quiz = Quiz.objects.create(module=module, title=title)
        for text, explanation, choices in questions:
            question = Question.objects.create(quiz=quiz, text=text, explanation=explanation)
            for choice, is_correct in choices:
                Choice.objects.create(question=question, text=choice, is_correct=is_correct)

    def create_item(self, module, kind, title, value):
        common = {'owner': module.course.owner, 'title': title}
        if kind == 'text':
            item = Text(content=value, **common)
        elif kind == 'video':
            item = Video(url=value, **common)
        elif kind == 'file':
            item = File(**common)
            item.file.save(value, ContentFile(demo.FILES[value].encode()), save=False)
        else:
            buffer = BytesIO()
            demo.draw(value).save(buffer, 'PNG', optimize=True)
            item = Image(**common)
            item.file.save(f'{value}.png', ContentFile(buffer.getvalue()), save=False)
        item.save()
        Content.objects.create(module=module, item=item)
