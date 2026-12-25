import tempfile
from io import StringIO

from django.core.management import CommandError, call_command
from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from chat.models import Message
from courses.covers import draw_cover
from courses.forms import free_course_slug
from courses.markdown import render_markdown
from courses.models import Course, Image

from .factories import (
    PASSWORD,
    image_upload,
    make_course,
    make_instructor,
    make_module,
    make_subject,
    make_text,
    make_user,
)


class MarkdownTests(SimpleTestCase):
    def test_formatting(self):
        html = render_markdown('# Title\n\n**bold**\n\n```python\na < b\n```')
        self.assertIn('<h3>Title</h3>', html)
        self.assertIn('<strong>bold</strong>', html)
        self.assertIn('a &lt; b', html)

    def test_unsafe_html_is_removed(self):
        for text in (
            '<script>alert(1)</script>',
            '<img src=x onerror=alert(1)>',
            '[x](javascript:alert(1))',
            '<iframe src="https://example.com"></iframe>',
            '<p style="position:fixed" onclick="alert(1)">x</p>',
        ):
            with self.subTest(text=text):
                html = render_markdown(text)
                for bad in ('<script', 'onerror', 'javascript:', '<iframe', 'onclick', 'style='):
                    self.assertNotIn(bad, html)


class CoverTests(SimpleTestCase):
    def test_cover_is_stable_and_different_for_each_course(self):
        self.assertEqual(draw_cover('a', 1), draw_cover('a', 1))
        self.assertNotEqual(draw_cover('a', 1), draw_cover('b', 1))

    def test_text_never_reaches_the_markup(self):
        self.assertNotIn('script', draw_cover('<script>', 1))


class SlugTests(TestCase):
    def test_address_is_made_from_the_title(self):
        make_course(slug='night-sky')
        self.assertEqual(free_course_slug('Night sky'), 'night-sky-2')
        self.assertEqual(free_course_slug('Mine'), 'mine-2')
        self.assertTrue(free_course_slug('السماء').startswith('course-'))

    def test_course_form_accepts_an_empty_address(self):
        self.client.force_login(make_instructor())
        self.client.post(
            reverse('course_create'),
            {'subject': make_subject().pk, 'title': 'Night sky', 'overview': 'x'},
        )
        self.assertTrue(Course.objects.filter(slug='night-sky').exists())


class PageTests(TestCase):
    def test_error_pages_are_friendly(self):
        response = self.client.get('/nothing-here/')
        self.assertContains(response, 'This page is missing', status_code=404)

    def test_sign_up_returns_to_the_course_but_never_leaves_the_site(self):
        for number, (target, expected) in enumerate(
            (('/course/', '/course/'), ('https://evil.example/', '/students/courses/'))
        ):
            data = {'username': f'new{number}', 'password1': PASSWORD, 'password2': PASSWORD}
            response = self.client.post(reverse('student_registration'), {**data, 'next': target})
            self.assertRedirects(response, expected)
            self.client.logout()

    def test_teaching_link_is_only_for_instructors(self):
        link = reverse('manage_course_list')
        self.client.force_login(make_user())
        self.assertNotContains(self.client.get('/'), link)
        self.client.force_login(make_instructor())
        self.assertContains(self.client.get('/'), link)


class DemoTests(TestCase):
    def seed(self):
        output = StringIO()
        with (
            tempfile.TemporaryDirectory() as folder,
            override_settings(DEBUG=True, MEDIA_ROOT=folder),
        ):
            call_command('seed_demo', stdout=output)
        return output.getvalue()

    def test_demo_fills_the_site_once(self):
        self.assertIn('demo-student', self.seed())
        self.assertEqual(Course.objects.count(), 6)
        self.assertTrue(Message.objects.exists())
        self.assertIn('Nothing was changed', self.seed())
        self.assertTrue(self.client.login(username='demo-student', password='learn-together'))
        page = self.client.get(reverse('student_course_list'))
        self.assertContains(page, 'Python')
        self.assertEqual(len(page.context['finished']), 1)

    def test_demo_is_refused_on_a_public_site(self):
        with self.assertRaises(CommandError):
            call_command('seed_demo')
        self.assertEqual(Course.objects.count(), 0)


class SpeedTests(TestCase):
    """Guards against pages that get slower with every lesson or course."""

    def test_pages_are_compressed_but_downloads_are_not(self):
        headers = {'accept-encoding': 'gzip'}
        page = self.client.get(reverse('course_list'), headers=headers)
        self.assertEqual(page['Content-Encoding'], 'gzip')

        course = make_course()
        image = Image.objects.create(owner=course.owner, title='Moon', file=image_upload())
        self.addCleanup(image.file.delete, save=False)
        self.client.force_login(course.owner)
        response = self.client.get(image.get_file_url(), headers=headers)
        self.assertNotIn('Content-Encoding', response)
        self.assertTrue(response.getvalue())
        again = self.client.get(
            image.get_file_url(), headers={'if-modified-since': response['Last-Modified']}
        )
        self.assertEqual(again.status_code, 304)
        self.assertEqual((image.width, image.height), (4, 4))
        self.assertIn('width="4" height="4"', image.render())

    def test_lesson_page_does_not_ask_once_per_lesson(self):
        course, student = make_course(), make_user()
        course.students.add(student)
        self.client.force_login(student)
        module = make_module(course)
        make_text(module)

        def count(url):
            self.client.get(url)
            with CaptureQueriesContext(connection) as queries:
                self.client.get(url)
            return len(queries)

        urls = [
            reverse('student_course_detail', args=[course.pk]),
            reverse('api:course-contents', args=[course.pk]),
        ]
        before = [count(url) for url in urls]
        for number in range(5):
            make_text(module)
            make_text(make_module(course, f'Module {number}'))
        self.assertEqual([count(url) for url in urls], before)
