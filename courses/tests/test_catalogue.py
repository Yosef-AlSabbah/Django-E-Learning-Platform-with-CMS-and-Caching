from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from courses.models import Course, Subject

from .factories import make_course, make_module, make_subject, make_user


class CatalogueTests(TestCase):
    def setUp(self):
        cache.clear()

    def titles(self, url=None):
        response = self.client.get(url or reverse('course_list'))
        return [course.title for course in response.context['courses']]

    def test_home_page_opens(self):
        self.assertEqual(self.client.get('/', follow=True).status_code, 200)

    def test_subject_page_only_lists_its_courses(self):
        music, physics = make_subject(title='Music'), make_subject(title='Physics')
        make_course(title='Harmony', subject=music)
        make_course(title='Optics', subject=physics)
        self.assertEqual(
            self.titles(reverse('course_list_subject', args=[music.slug])), ['Harmony']
        )
        self.assertEqual(self.titles(f'/course/?subject={physics.slug}'), ['Optics'])

    def test_unknown_subject_is_not_found(self):
        self.assertEqual(self.client.get('/course/subject/nothing').status_code, 404)

    def test_catalogue_follows_every_change(self):
        self.assertEqual(self.titles(), [])
        with self.captureOnCommitCallbacks(execute=True):
            course = make_course(title='First')
        self.assertEqual(self.titles(), ['First'])
        course.title = 'Renamed'
        with self.captureOnCommitCallbacks(execute=True):
            course.save()
        self.assertEqual(self.titles(), ['Renamed'])
        with self.captureOnCommitCallbacks(execute=True):
            make_module(course)
        response = self.client.get(reverse('course_list'))
        self.assertEqual(response.context['courses'][0].total_modules, 1)
        with self.captureOnCommitCallbacks(execute=True):
            course.delete()
        self.assertEqual(self.titles(), [])

    def test_second_visit_is_served_from_the_cache(self):
        make_course()
        self.client.get(reverse('course_list'))
        with self.assertNumQueries(0):
            self.client.get(reverse('course_list'))

    def test_detail_offers_enrolment_or_lessons(self):
        course, student = make_course(), make_user()
        url = reverse('course_detail', args=[course.slug])
        self.assertContains(self.client.get(url), reverse('student_registration'))
        self.client.force_login(student)
        self.assertContains(self.client.get(url), reverse('student_enroll_course'))
        course.students.add(student)
        self.assertContains(
            self.client.get(url), reverse('student_course_detail', args=[course.pk])
        )

    def test_slugs_that_would_hide_site_pages_are_refused(self):
        course = make_course()
        course.slug = 'mine'
        with self.assertRaises(ValidationError):
            course.full_clean()

    def test_subject_fixture_contains_subjects_only(self):
        call_command('loaddata', 'subjects', verbosity=0)
        self.assertEqual(Subject.objects.count(), 4)
        self.assertEqual(Course.objects.count(), 0)
