from django.core.cache import cache
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from courses.models import Course

from .factories import (
    make_course,
    make_instructor,
    make_module,
    make_subject,
    make_text,
    make_user,
)


class DraftTests(TestCase):
    def setUp(self):
        cache.clear()
        self.owner = make_instructor()
        self.draft = make_course(self.owner, title='Secret plan', status='draft')
        self.module = make_module(self.draft)

    def test_new_courses_start_as_drafts(self):
        self.client.force_login(self.owner)
        data = {'subject': make_subject().pk, 'title': 'Fresh', 'overview': 'x'}
        self.client.post(reverse('course_create'), data)
        self.assertEqual(Course.objects.get(title='Fresh').status, 'draft')

    def test_drafts_are_hidden_everywhere(self):
        detail = self.draft.get_absolute_url()
        api = reverse('api:course-detail', args=[self.draft.pk])
        for user in (None, make_user(), make_instructor()):
            if user:
                self.client.force_login(user)
            for url in ('/', '/course/', '/course/?q=secret', reverse('api:course-list')):
                self.assertNotContains(self.client.get(url), 'Secret plan')
            self.assertEqual(self.client.get(detail).status_code, 404)
            self.assertEqual(self.client.get(api).status_code, 404)
        self.client.post(reverse('student_enroll_course'), {'course': self.draft.pk})
        self.client.post(reverse('api:course-enroll', args=[self.draft.pk]))
        self.assertFalse(self.draft.students.exists())

    def test_owner_and_enrolled_students_keep_access(self):
        student = make_user()
        self.draft.students.add(student)
        for user in (self.owner, student):
            self.client.force_login(user)
            self.assertContains(self.client.get(self.draft.get_absolute_url()), 'Draft')

    def test_publishing_needs_a_lesson(self):
        self.client.force_login(self.owner)
        url = reverse('course_publish', args=[self.draft.pk])
        self.client.post(url, {'publish': '1'})
        self.draft.refresh_from_db()
        self.assertFalse(self.draft.is_published)
        make_text(self.module)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(url, {'publish': '1'})
        self.assertContains(self.client.get('/course/'), 'Secret plan')
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(url, {'publish': '0'})
        self.assertNotContains(self.client.get('/course/'), 'Secret plan')

    def test_only_the_owner_can_publish(self):
        url = reverse('course_publish', args=[self.draft.pk])
        self.client.force_login(make_instructor())
        self.assertEqual(self.client.post(url, {'publish': '1'}).status_code, 404)
        self.client.force_login(make_user())
        self.assertEqual(self.client.post(url, {'publish': '1'}).status_code, 403)


class SearchTests(TestCase):
    def setUp(self):
        cache.clear()

    def titles(self, **params):
        response = self.client.get('/course/', params)
        return [course.title for course in response.context['courses']]

    def test_words_are_found_in_every_useful_place(self):
        owner = make_instructor()
        owner.first_name = 'Hypatia'
        owner.save()
        course = make_course(
            owner, title='Night sky', overview='Look up', subject=make_subject(title='Astronomy')
        )
        make_module(course, 'Phases of the Moon')
        make_module(course, 'Moon again')
        make_course(title='Cooking')
        for query in ('NIGHT', 'look', 'astro', 'hypatia', 'moon', 'night moon'):
            with self.subTest(query=query):
                self.assertEqual(self.titles(q=query), ['Night sky'])
        self.assertEqual(self.titles(q='night cooking'), [])
        self.assertContains(self.client.get('/course/?q=zebra'), 'No course matches that')

    def test_search_words_are_escaped(self):
        self.assertNotContains(self.client.get('/course/?q=<script>'), '“<script>')

    def test_popular_order(self):
        crowded = make_course(title='Crowded')
        make_course(title='Quiet')
        crowded.students.add(make_user(), make_user())
        self.assertEqual(self.titles(), ['Quiet', 'Crowded'])
        self.assertEqual(self.titles(order='popular'), ['Crowded', 'Quiet'])
        self.assertEqual(self.titles(order='nonsense'), ['Quiet', 'Crowded'])

    def test_long_catalogues_have_pages(self):
        for _ in range(13):
            make_course()
        self.assertEqual(len(self.titles()), 12)
        self.assertEqual(len(self.titles(page=2)), 1)
        self.assertContains(self.client.get('/course/?order=popular'), 'order=popular&amp;page=2')


class UpgradeTests(TransactionTestCase):
    def test_courses_from_before_drafts_stay_public(self):
        before = [('courses', '0004_upload_and_slug_rules')]
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        try:
            executor.migrate(before)
            apps = executor.loader.project_state(before).apps
            user = apps.get_model('auth', 'User').objects.create(username='old')
            subject = apps.get_model('courses', 'Subject').objects.create(title='S', slug='s')
            apps.get_model('courses', 'Course').objects.create(
                owner=user, subject=subject, title='Old', slug='old', overview='x'
            )
        finally:
            MigrationExecutor(connection).migrate(latest)
        self.assertEqual(Course.objects.get(slug='old').status, 'published')
