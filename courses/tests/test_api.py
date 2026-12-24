from django.urls import reverse
from rest_framework.test import APITestCase

from .factories import PASSWORD, make_course, make_module, make_text, make_user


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
