from django.test import TestCase
from django.urls import reverse

from courses.tests.factories import make_course, make_module, make_text, make_user
from students.models import Certificate, Completion


class ProgressTestCase(TestCase):
    def setUp(self):
        self.course = make_course(title='Harmony')
        self.first, self.second = make_module(self.course, 'One'), make_module(self.course, 'Two')
        self.lessons = [make_text(self.first), make_text(self.first), make_text(self.second)]
        self.student = make_user('ada', first_name='Ada', last_name='Byron')
        self.course.students.add(self.student)
        self.client.force_login(self.student)

    def mark(self, content, done='1'):
        return self.client.post(reverse('student_lesson', args=[content.pk]), {'done': done})

    def open(self, *args):
        name = 'student_course_detail_module' if args else 'student_course_detail'
        return self.client.get(reverse(name, args=[self.course.pk, *args]))


class CompletionTests(ProgressTestCase):
    def test_progress_moves_both_ways(self):
        self.mark(self.lessons[0])
        self.mark(self.lessons[0])
        progress = self.open().context['progress']
        self.assertEqual((progress.done, progress.total, progress.percent), (1, 3, 33))
        self.mark(self.lessons[0], done='0')
        self.assertEqual(self.open().context['progress'].done, 0)

    def test_finishing_a_module_opens_the_next(self):
        url = reverse('student_module_finish', args=[self.course.pk, self.first.pk])
        self.assertRedirects(
            self.client.post(url),
            reverse('student_course_detail_module', args=[self.course.pk, self.second.pk]),
        )
        modules = self.open().context['modules']
        self.assertEqual([module.is_finished for module in modules], [True, False])

    def test_course_opens_where_the_student_left(self):
        self.assertEqual(self.open().context['module'], self.first)
        self.open(self.second.pk)
        self.assertEqual(self.open().context['module'], self.second)
        self.second.delete()
        self.assertEqual(self.open().context['module'], self.first)

    def test_only_enrolled_students_have_progress(self):
        self.client.force_login(make_user())
        self.assertEqual(self.mark(self.lessons[0]).status_code, 404)
        url = reverse('student_module_finish', args=[self.course.pk, self.first.pk])
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_login(self.course.owner)
        self.assertEqual(self.mark(self.lessons[0]).status_code, 404)
        self.assertNotContains(self.open(), 'Mark as done')
        self.assertFalse(Completion.objects.exists())

    def test_module_of_another_course_cannot_be_finished(self):
        url = reverse('student_module_finish', args=[make_course().pk, self.first.pk])
        self.assertEqual(self.client.post(url).status_code, 404)

    def test_my_learning_separates_finished_courses(self):
        empty = make_course(title='Empty')
        empty.students.add(self.student)
        done = make_course(title='Done')
        lesson = make_text(make_module(done))
        done.students.add(self.student)
        self.mark(lesson)
        self.open()
        context = self.client.get(reverse('student_course_list')).context
        self.assertEqual([c.title for c in context['current']], ['Harmony', 'Empty'])
        self.assertEqual([c.title for c in context['finished']], ['Done'])

    def test_leaving_keeps_progress(self):
        self.mark(self.lessons[0])
        self.client.post(reverse('student_leave', args=[self.course.pk]))
        self.assertEqual(self.open().status_code, 404)
        self.course.students.add(self.student)
        self.assertEqual(self.open().context['progress'].done, 1)


class CertificateTests(ProgressTestCase):
    def finish(self):
        for lesson in self.lessons:
            response = self.mark(lesson)
        return response

    def test_certificate_comes_with_the_last_lesson_only_once(self):
        self.mark(self.lessons[0])
        self.assertFalse(Certificate.objects.exists())
        certificate_page = self.finish()
        certificate = Certificate.objects.get()
        self.assertRedirects(certificate_page, certificate.get_absolute_url())
        self.assertEqual(certificate.student_name, 'Ada Byron')
        self.mark(self.lessons[0], done='0')
        self.mark(self.lessons[0])
        self.assertEqual(Certificate.objects.count(), 1)

    def test_anyone_with_the_link_can_check_it(self):
        self.finish()
        self.client.logout()
        response = self.client.get(Certificate.objects.get().get_absolute_url())
        self.assertContains(response, 'Ada Byron')
        self.assertNotContains(response, 'ada</')
        self.assertEqual(
            self.client.get(
                reverse('certificate', args=['00000000-0000-0000-0000-000000000000'])
            ).status_code,
            404,
        )

    def test_certificate_outlives_the_course(self):
        self.finish()
        self.course.delete()
        certificate = Certificate.objects.get()
        self.assertContains(self.client.get(certificate.get_absolute_url()), 'Harmony')
        self.assertContains(
            self.client.get(reverse('student_course_list')), certificate.get_absolute_url()
        )

    def test_course_without_lessons_gives_no_certificate(self):
        empty = make_course()
        module = make_module(empty)
        empty.students.add(self.student)
        self.client.post(reverse('student_module_finish', args=[empty.pk, module.pk]))
        self.assertFalse(Certificate.objects.exists())
