import base64
import re

from django.contrib.auth.models import Group, User
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.authtoken.models import Token

from accounts.backends import MAX_FAILURES
from accounts.instructors import create_instructor_group
from courses.tests.factories import PASSWORD, make_user

NEW_PASSWORD = 'another-horse-entirely'


class AccountTestCase(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.user = make_user('ada', email='ada@example.com')

    def sign_in(self, password=PASSWORD, **extra):
        return self.client.post(
            reverse('login'), {'username': 'ada', 'password': password}, **extra
        )


class PasswordTests(AccountTestCase):
    def test_reset_by_mail(self):
        Token.objects.create(user=self.user)
        self.client.post(reverse('password_reset'), {'email': 'ADA@example.com'})
        message = mail.outbox[0]
        self.assertIn('ada', message.body)
        link = re.search(r'http://testserver(\S+)', message.body)[1]
        page = self.client.get(link, follow=True)
        self.assertContains(page, 'Choose a new password')
        data = {'new_password1': NEW_PASSWORD, 'new_password2': NEW_PASSWORD}
        self.assertRedirects(
            self.client.post(page.request['PATH_INFO'], data), reverse('password_reset_complete')
        )
        self.assertFalse(Token.objects.exists())
        self.assertEqual(self.sign_in(NEW_PASSWORD).status_code, 302)
        self.client.logout()
        self.assertContains(self.client.get(link, follow=True), 'no longer works')

    def test_reset_does_not_tell_who_has_an_account(self):
        answers = [
            self.client.post(reverse('password_reset'), {'email': email})
            for email in ('ada@example.com', 'nobody@example.com')
        ]
        self.assertEqual(answers[0].url, answers[1].url)
        self.assertEqual(len(mail.outbox), 1)

    def test_change(self):
        Token.objects.create(user=self.user)
        self.sign_in()
        data = {
            'old_password': PASSWORD,
            'new_password1': NEW_PASSWORD,
            'new_password2': NEW_PASSWORD,
        }
        self.assertRedirects(self.client.post(reverse('password_change'), data), reverse('profile'))
        self.assertFalse(Token.objects.exists())


class GuessingTests(AccountTestCase):
    def fail(self, times, **extra):
        for _ in range(times):
            response = self.sign_in('wrong', **extra)
        return response

    def test_locks_after_many_failures(self):
        self.fail(MAX_FAILURES)
        response = self.sign_in()
        self.assertContains(response, 'Too many attempts')
        token = self.client.post(reverse('api:token'), {'username': 'ada', 'password': PASSWORD})
        self.assertEqual(token.status_code, 400)
        # Other addresses are not affected.
        self.assertEqual(self.sign_in(REMOTE_ADDR='10.0.0.9').status_code, 302)

    def test_success_starts_over(self):
        self.fail(MAX_FAILURES - 1)
        self.assertEqual(self.sign_in().status_code, 302)
        self.client.logout()
        self.assertNotContains(self.fail(1), 'Too many attempts')

    def test_basic_authentication_is_limited_too(self):
        def call(password):
            key = base64.b64encode(f'ada:{password}'.encode()).decode()
            url = reverse('api:course-joined')
            return self.client.get(url, headers={'authorization': f'Basic {key}'}).status_code

        for _ in range(MAX_FAILURES):
            self.assertEqual(call('wrong'), 401)
        self.assertEqual(call(PASSWORD), 401)


class ProfileTests(AccountTestCase):
    def test_edit(self):
        url = reverse('profile')
        self.assertEqual(self.client.get(url).status_code, 302)
        self.sign_in()
        data = {'first_name': 'Ada', 'last_name': 'Byron', 'email': 'x', 'is_staff': 'on'}
        self.assertEqual(self.client.post(url, data).status_code, 200)
        self.client.post(url, {**data, 'email': 'new@example.com'})
        self.user.refresh_from_db()
        self.assertEqual(
            (self.user.get_full_name(), self.user.email, self.user.is_staff),
            ('Ada Byron', 'new@example.com', False),
        )

    def test_registration_keeps_name_and_mail(self):
        data = {
            'username': 'grace',
            'first_name': 'Grace',
            'email': 'grace@example.com',
            'password1': NEW_PASSWORD,
            'password2': NEW_PASSWORD,
        }
        self.client.post(reverse('student_registration'), data)
        self.assertEqual(User.objects.get(username='grace').first_name, 'Grace')

    def test_revoke_token(self):
        Token.objects.create(user=self.user)
        self.sign_in()
        self.assertContains(self.client.get(reverse('profile')), 'Sign apps out')
        self.client.post(reverse('revoke_token'))
        self.assertFalse(Token.objects.exists())


class InstructorTests(AccountTestCase):
    def test_becoming_an_instructor_is_off_by_default(self):
        self.sign_in()
        self.assertNotContains(self.client.get(reverse('profile')), 'Become an instructor')
        self.assertEqual(self.client.post(reverse('become_instructor')).status_code, 404)

    @override_settings(INSTRUCTOR_SELF_SIGNUP=True)
    def test_become_an_instructor(self):
        self.sign_in()
        self.assertContains(self.client.get(reverse('profile')), 'Become an instructor')
        self.client.post(reverse('become_instructor'))
        self.assertEqual(self.client.get(reverse('course_create')).status_code, 200)

    def test_group_changed_by_the_site_is_left_alone(self):
        group = Group.objects.get(name='Instructors')
        self.assertEqual(group.permissions.count(), 4)
        group.permissions.clear()
        create_instructor_group(using='default')
        self.assertFalse(group.permissions.exists())


class SafetyTests(AccountTestCase):
    def test_password_set_by_an_administrator_signs_apps_out(self):
        Token.objects.create(user=self.user)
        self.user.first_name = 'Ada'
        self.user.save()
        self.assertTrue(Token.objects.exists())
        self.user.set_password(NEW_PASSWORD)
        self.user.save()
        self.assertFalse(Token.objects.exists())

    def test_inbox_is_not_flooded(self):
        for _ in range(3):
            response = self.client.post(reverse('password_reset'), {'email': 'ada@example.com'})
            self.assertRedirects(response, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)

    @override_settings(BEHIND_PROXY=True)
    def test_strangers_behind_the_same_proxy_do_not_lock_anyone_out(self):
        for number in range(MAX_FAILURES + 1):
            # The first address is made up by the attacker, the last is the proxy's.
            self.sign_in('wrong', HTTP_X_FORWARDED_FOR=f'10.1.1.{number}, 203.0.113.9')
        blocked = self.sign_in(HTTP_X_FORWARDED_FOR='203.0.113.9')
        self.assertContains(blocked, 'Too many attempts')
        self.assertEqual(self.sign_in(HTTP_X_FORWARDED_FOR='198.51.100.7').status_code, 302)

    def test_forwarded_addresses_are_ignored_without_a_proxy(self):
        for number in range(MAX_FAILURES):
            self.sign_in('wrong', HTTP_X_FORWARDED_FOR=f'10.1.1.{number}')
        self.assertContains(self.sign_in(), 'Too many attempts')
