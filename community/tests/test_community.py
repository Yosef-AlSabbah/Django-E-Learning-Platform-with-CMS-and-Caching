from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from community.models import Announcement, Review
from courses.tests.factories import make_course, make_instructor, make_module, make_text, make_user
from students.models import Completion


class CommunityTestCase(TestCase):
    def setUp(self):
        self.course = make_course(title='Harmony')
        self.student = make_user('ada', first_name='Ada', last_name='Byron')
        self.course.students.add(self.student)
        self.client.force_login(self.student)

    def url(self, name, *args):
        return reverse(f'community:{name}', args=args or [self.course.pk])


class ReviewTests(CommunityTestCase):
    def test_write_change_and_delete(self):
        url = self.url('review')
        self.assertContains(self.client.get(self.course.get_absolute_url()), 'Write a review')
        self.client.post(url, {'rating': 4, 'text': 'Good <b>work</b>'})
        page = self.client.get(self.course.get_absolute_url())
        self.assertContains(page, 'Good &lt;b&gt;work&lt;/b&gt;')
        self.assertContains(page, 'Change your review')
        self.client.post(url, {'rating': 2, 'text': 'Changed'})
        self.assertEqual(list(Review.objects.values_list('rating', 'text')), [(2, 'Changed')])
        self.client.post(url, {'delete': '1'})
        self.assertFalse(Review.objects.exists())

    def test_rating_must_be_from_1_to_5(self):
        for rating in ('', '0', '6', 'x'):
            response = self.client.post(self.url('review'), {'rating': rating})
            self.assertEqual(response.status_code, 200)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Review.objects.create(course=self.course, user=self.student, rating=9)
        self.assertFalse(Review.objects.exists())

    def test_only_students_of_the_course_review_it(self):
        self.course.students.add(self.course.owner)
        for user in (make_user(), self.course.owner):
            self.client.force_login(user)
            self.assertEqual(self.client.post(self.url('review'), {'rating': 5}).status_code, 404)

    def test_catalogue_shows_and_orders_by_rating(self):
        for number in range(3):
            make_module(self.course, f'Module {number}')
        better = make_course(title='Melody')
        make_course(title='Unrated')
        self.client.get(reverse('course_list'), {'order': 'rated'})  # fills the cache
        with self.captureOnCommitCallbacks(execute=True):
            Review.objects.create(course=self.course, user=self.student, rating=2)
            Review.objects.create(course=self.course, user=make_user(), rating=5)
            Review.objects.create(course=better, user=self.student, rating=4)
        courses = self.client.get(reverse('course_list'), {'order': 'rated'}).context['courses']
        self.assertEqual([c.title for c in courses], ['Melody', 'Harmony', 'Unrated'])
        self.assertEqual(
            (courses[1].rating, courses[1].total_reviews, courses[1].total_modules), (3.5, 2, 3)
        )


class AnnouncementTests(CommunityTestCase):
    def test_instructor_posts_and_students_read(self):
        self.client.force_login(self.course.owner)
        self.client.post(self.url('announcements'), {'title': 'Exam', 'body': 'On **Monday**'})
        item = Announcement.objects.get()
        self.client.force_login(self.student)
        page = self.client.get(self.url('announcements'))
        self.assertContains(page, '<strong>Monday</strong>')
        self.assertNotContains(page, 'Post to the class')
        self.assertContains(self.client.get(reverse('student_course_list')), 'Exam')
        self.assertEqual(
            self.client.post(self.url('announcements'), {'title': 'x', 'body': 'x'}).status_code,
            404,
        )
        self.client.force_login(make_user())
        self.assertEqual(self.client.get(self.url('announcements')).status_code, 404)
        self.assertNotContains(self.client.get(reverse('student_course_list')), 'Exam')
        self.assertEqual(str(item), 'Exam')

    def test_only_the_instructor_edits_and_deletes(self):
        item = Announcement.objects.create(course=self.course, title='Old', body='Text')
        edit, delete = (self.url(f'announcement_{name}', item.pk) for name in ('edit', 'delete'))
        for user, status in ((self.student, 403), (make_instructor(), 404)):
            self.client.force_login(user)
            data = {'title': 'New', 'body': 'x'}
            self.assertEqual(self.client.post(edit, data).status_code, status)
            self.assertEqual(self.client.post(delete).status_code, status)
        self.client.force_login(self.course.owner)
        self.client.post(edit, {'title': 'New', 'body': 'x'})
        item.refresh_from_db()
        self.assertEqual(item.title, 'New')
        self.client.post(delete)
        self.assertFalse(Announcement.objects.exists())


class RosterTests(CommunityTestCase):
    def test_students_and_their_progress(self):
        module = make_module(self.course)
        lessons = [make_text(module), make_text(module)]
        Completion.objects.create(user=self.student, content=lessons[0])
        self.course.students.add(make_user('bob'))
        self.client.force_login(self.course.owner)
        page = self.client.get(self.url('roster'))
        self.assertEqual((page.context['total'], page.context['average']), (2, 25))
        self.assertContains(page, 'Ada Byron')

    def test_remove_student(self):
        remove = self.url('remove_student', self.course.pk, self.student.pk)
        for user, status in ((self.student, 403), (make_instructor(), 404)):
            self.client.force_login(user)
            self.assertEqual(self.client.post(remove).status_code, status)
            self.assertEqual(self.client.get(self.url('roster')).status_code, status)
        self.client.force_login(self.course.owner)
        self.client.post(remove)
        self.assertFalse(self.course.students.exists())
        self.assertTrue(User.objects.filter(pk=self.student.pk).exists())
        self.assertContains(self.client.get(self.url('roster')), 'No students yet')


class FormerInstructorTests(CommunityTestCase):
    def test_cannot_post_announcements(self):
        self.course.owner.groups.clear()
        self.course.owner.user_permissions.clear()
        self.client.force_login(User.objects.get(pk=self.course.owner_id))
        url = self.url('announcements')
        self.assertNotContains(self.client.get(url), 'Post to the class')
        response = self.client.post(url, {'title': 'Hi', 'body': 'There'})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Announcement.objects.exists())
