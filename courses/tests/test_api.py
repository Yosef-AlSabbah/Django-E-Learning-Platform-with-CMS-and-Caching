from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from courses.models import Content, Course, Image
from students.models import Certificate

from .factories import PASSWORD, image_upload, make_course, make_module, make_text, make_user


class ApiTests(APITestCase):
    def setUp(self):
        self.course = make_course(title='Harmony')
        make_text(
            make_module(self.course, 'Chords'), 'Triads', '**Three** notes <script>x</script>'
        )
        self.student = make_user('ada')

    def test_catalogue_is_public(self):
        response = self.client.get(reverse('api:course-list'))
        self.assertEqual(response.data['results'][0]['modules'][0]['title'], 'Chords')

    def test_popular_courses_come_first(self):
        crowded = make_course(title='Counterpoint', subject=self.course.subject)
        crowded.students.add(self.student)
        response = self.client.get(reverse('api:subject-detail', args=[self.course.subject_id]))
        self.assertEqual(response.data['popular_courses'], ['Counterpoint (1)', 'Harmony (0)'])

    def test_enrol_then_read_contents(self):
        enroll = reverse('api:course-enroll', args=[self.course.pk])
        contents = reverse('api:course-contents', args=[self.course.pk])
        self.assertEqual(self.client.post(enroll).status_code, 401)
        self.assertEqual(self.client.get(contents).status_code, 401)

        self.client.login(username='ada', password=PASSWORD)
        self.assertEqual(self.client.get(contents).status_code, 403)
        self.assertEqual(self.client.post(enroll).data, {'enrolled': True})
        module = self.client.get(contents).data['modules'][0]
        self.assertEqual(module['title'], 'Chords')
        self.assertIn('<strong>Three</strong> notes', module['contents'][0]['item'])
        self.assertNotIn('<script>', module['contents'][0]['item'])


class TokenApiTests(APITestCase):
    def setUp(self):
        self.course = make_course()
        self.module = make_module(self.course)
        self.lesson = make_text(self.module, 'Triads')
        self.student = make_user('ada')

    def sign_in(self):
        response = self.client.post(reverse('api:token'), {'username': 'ada', 'password': PASSWORD})
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {response.data["token"]}')

    def url(self, name, pk=None):
        return reverse(f'api:{name}', args=[pk or self.course.pk])

    def test_token_lifecycle(self):
        url = reverse('api:token')
        wrong = self.client.post(url, {'username': 'ada', 'password': 'wrong'})
        self.assertEqual(wrong.status_code, 400)
        self.client.credentials(HTTP_AUTHORIZATION='Token old')
        self.sign_in()
        self.assertEqual(self.client.get(reverse('api:course-joined')).status_code, 200)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(reverse('api:course-joined')).status_code, 401)
        self.assertFalse(Token.objects.exists())

    def test_learning_from_start_to_certificate(self):
        self.sign_in()
        self.client.post(self.url('course-enroll'))
        joined = self.client.get(reverse('api:course-joined')).data['results']
        self.assertEqual([course['id'] for course in joined], [self.course.pk])
        lesson = self.client.get(self.url('course-contents')).data['modules'][0]['contents'][0]
        self.assertEqual(
            (lesson['kind'], lesson['title'], lesson['file']), ('text', 'Triads', None)
        )
        self.assertEqual(self.client.get(self.url('course-progress')).data['percent'], 0)
        done = self.url('lesson-done', lesson['id'])
        self.assertEqual(
            self.client.post(done).data, {'done': 1, 'total': 1, 'percent': 100, 'finished': True}
        )
        self.assertTrue(Certificate.objects.filter(user=self.student).exists())
        self.assertEqual(self.client.delete(done).data['done'], 0)
        self.assertEqual(self.client.post(self.url('course-leave')).data, {'enrolled': False})
        self.assertEqual(self.client.get(self.url('course-contents')).status_code, 403)

    def test_lessons_are_for_the_class(self):
        lesson, done = (self.url(f'lesson-{name}', self.lesson.pk) for name in ('detail', 'done'))
        self.assertEqual(self.client.get(lesson).status_code, 401)
        self.sign_in()
        self.assertEqual(self.client.get(lesson).status_code, 404)
        self.assertEqual(self.client.post(done).status_code, 404)
        self.client.force_authenticate(self.course.owner)
        self.assertEqual(self.client.get(lesson).data['title'], 'Triads')
        self.assertEqual(self.client.post(done).status_code, 404)

    def test_files(self):
        image = Image.objects.create(owner=self.course.owner, title='Staff', file=image_upload())
        self.addCleanup(image.file.delete, save=False)
        content = Content.objects.create(module=self.module, item=image)
        self.sign_in()
        url = self.url('lesson-file', content.pk)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.course.students.add(self.student)
        response = self.client.get(url)
        self.assertTrue(response.getvalue().startswith(b'\x89PNG'))
        self.assertEqual(self.client.get(self.url('lesson-file', self.lesson.pk)).status_code, 404)

    def test_drafts_cannot_be_joined(self):
        Course.objects.update(status=Course.Status.DRAFT)
        self.sign_in()
        self.assertEqual(self.client.post(self.url('course-enroll')).status_code, 404)

    def test_documentation(self):
        self.assertContains(self.client.get(reverse('api:docs')), 'swagger')
        self.assertContains(self.client.get(reverse('api:schema')), '/api/lessons/{id}/done/')
