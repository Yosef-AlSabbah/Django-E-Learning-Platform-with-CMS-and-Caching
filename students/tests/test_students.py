from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from courses.tests.factories import PASSWORD, make_course, make_module, make_text, make_user


class RegistrationTests(TestCase):
    url = '/students/register/'

    def test_sign_up_creates_an_account_and_signs_in(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)
        data = {'username': 'grace', 'password1': PASSWORD, 'password2': PASSWORD}
        response = self.client.post(self.url, data)
        self.assertRedirects(response, reverse('student_course_list'))
        self.assertEqual(int(self.client.session['_auth_user_id']), User.objects.get().pk)

    def test_mistakes_are_shown(self):
        response = self.client.post(self.url, {'username': 'x', 'password1': 'a', 'password2': 'b'})
        self.assertIn('password2', response.context['form'].errors)


class LessonTests(TestCase):
    def setUp(self):
        self.course = make_course()
        self.module = make_module(self.course, 'Introduction')
        make_text(self.module, content='Only in the first course')
        self.student = make_user()
        self.client.force_login(self.student)

    def url(self, course, *args):
        name = 'student_course_detail_module' if args else 'student_course_detail'
        return reverse(name, args=[course.pk, *args])

    def test_enrol_and_open_lessons(self):
        self.assertEqual(self.client.get(self.url(self.course)).status_code, 404)
        response = self.client.post(reverse('student_enroll_course'), {'course': self.course.pk})
        self.assertRedirects(response, self.url(self.course))
        self.assertContains(self.client.get(self.url(self.course)), 'Only in the first course')
        self.assertContains(self.client.get(reverse('student_course_list')), self.course.title)

    def test_access_ends_with_enrolment(self):
        self.course.students.add(self.student)
        self.assertEqual(self.client.get(self.url(self.course)).status_code, 200)
        self.course.students.remove(self.student)
        self.assertEqual(self.client.get(self.url(self.course)).status_code, 404)

    def test_modules_with_the_same_name_keep_their_own_lessons(self):
        other = make_course()
        module = make_module(other, 'Introduction')
        self.course.students.add(self.student)
        other.students.add(self.student)
        self.client.get(self.url(self.course, self.module.pk))
        self.assertNotContains(
            self.client.get(self.url(other, module.pk)), 'Only in the first course'
        )

    def test_module_of_another_course_is_not_found(self):
        self.course.students.add(self.student)
        self.assertEqual(self.client.get(self.url(self.course, make_module().pk)).status_code, 404)

    def test_course_without_modules_opens(self):
        empty = make_course()
        empty.students.add(self.student)
        self.assertEqual(self.client.get(self.url(empty)).status_code, 200)

    def test_visitor_who_signs_in_from_the_enrol_button_lands_on_a_page(self):
        visitor = Client()
        self.assertEqual(visitor.post(reverse('student_enroll_course')).status_code, 302)
        self.assertRedirects(
            self.client.get(reverse('student_enroll_course')), reverse('course_list')
        )
