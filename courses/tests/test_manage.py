import json
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from chat.models import Message
from courses.models import Content, Course, File, Image, Text, Video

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


class TemporaryMediaMixin:
    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        override = override_settings(MEDIA_ROOT=folder.name)
        override.enable()
        self.addCleanup(override.disable)


class InstructorTestCase(TemporaryMediaMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.owner = make_instructor()
        self.course = make_course(self.owner)
        self.module = make_module(self.course, 'One')
        self.client.force_login(self.owner)

    def create_url(self, kind):
        return reverse('module_content_create', args=[self.module.pk, kind])


class AccessTests(InstructorTestCase):
    def pages(self):
        content = make_text(self.module)
        return [
            ('get', reverse('manage_course_list')),
            ('get', reverse('course_create')),
            ('get', reverse('course_edit', args=[self.course.pk])),
            ('get', reverse('course_delete', args=[self.course.pk])),
            ('get', reverse('course_module_update', args=[self.course.pk])),
            ('get', reverse('module_content_list', args=[self.module.pk])),
            ('get', self.create_url('text')),
            (
                'get',
                reverse('module_content_update', args=[self.module.pk, 'text', content.object_id]),
            ),
            ('post', reverse('module_content_delete', args=[content.pk])),
        ]

    def test_owner_can_open_every_page(self):
        for method, url in self.pages():
            with self.subTest(url=url):
                self.assertIn(getattr(self.client, method)(url).status_code, (200, 302))

    def test_visitors_are_sent_to_sign_in(self):
        for method, url in self.pages():
            with self.subTest(url=url):
                response = getattr(Client(), method)(url)
                self.assertRedirects(response, f'{reverse("login")}?next={url}')

    def test_students_are_refused(self):
        self.client.force_login(make_user())
        for method, url in self.pages():
            with self.subTest(url=url):
                self.assertEqual(getattr(self.client, method)(url).status_code, 403)

    def test_other_instructors_cannot_reach_a_course_they_do_not_own(self):
        pages = self.pages()[2:]
        self.client.force_login(make_instructor())
        for method, url in pages:
            with self.subTest(url=url):
                self.assertEqual(getattr(self.client, method)(url).status_code, 404)
        self.assertEqual(Content.objects.count(), 1)


class CourseTests(InstructorTestCase):
    def test_create_edit_and_delete(self):
        data = {'subject': make_subject().pk, 'title': 'New', 'slug': 'new', 'overview': 'Text'}
        self.client.post(reverse('course_create'), data)
        course = Course.objects.get(slug='new')
        self.assertEqual(course.owner, self.owner)
        self.client.post(reverse('course_edit', args=[course.pk]), {**data, 'title': 'Changed'})
        course.refresh_from_db()
        self.assertEqual(course.title, 'Changed')
        self.client.post(reverse('course_delete', args=[course.pk]))
        self.assertFalse(Course.objects.filter(pk=course.pk).exists())

    def test_deleting_a_course_removes_its_chat_and_items(self):
        make_text(self.module)
        Message.objects.create(user=self.owner, course=self.course, content='hello')
        response = self.client.post(reverse('course_delete', args=[self.course.pk]))
        self.assertRedirects(response, reverse('manage_course_list'))
        self.assertEqual((Message.objects.count(), Text.objects.count()), (0, 0))

    def test_modules_are_added_through_the_formset(self):
        self.client.post(
            reverse('course_module_update', args=[self.course.pk]),
            {
                'modules-TOTAL_FORMS': 2,
                'modules-INITIAL_FORMS': 1,
                'modules-0-id': self.module.pk,
                'modules-0-title': 'One',
                'modules-0-description': '',
                'modules-1-id': '',
                'modules-1-title': 'Two',
                'modules-1-description': '',
            },
        )
        self.assertEqual(
            list(self.course.modules.values_list('title', 'order')), [('One', 0), ('Two', 1)]
        )


class ContentTests(InstructorTestCase):
    def test_each_kind_of_content_is_linked_to_the_module(self):
        cases = [
            ('text', Text, {'content': 'Body'}),
            ('video', Video, {'url': 'https://youtu.be/aqz-KE-bpKQ'}),
            ('image', Image, {'file': image_upload()}),
            ('file', File, {'file': SimpleUploadedFile('notes.txt', b'notes')}),
        ]
        for position, (kind, model, data) in enumerate(cases):
            with self.subTest(kind=kind):
                self.assertEqual(self.client.get(self.create_url(kind)).status_code, 200)
                response = self.client.post(self.create_url(kind), {'title': kind, **data})
                self.assertRedirects(
                    response, reverse('module_content_list', args=[self.module.pk])
                )
                content = self.module.contents.last()
                self.assertIsInstance(content.item, model)
                self.assertEqual((content.order, content.item.owner), (position, self.owner))
        self.assertContains(
            self.client.get(reverse('module_content_list', args=[self.module.pk])), 'video'
        )

    def test_unknown_kind_is_not_found(self):
        self.assertEqual(self.client.get(self.create_url('user')).status_code, 404)

    def test_edit_changes_the_item_without_adding_another(self):
        content = make_text(self.module, content='Before')
        url = reverse('module_content_update', args=[self.module.pk, 'text', content.object_id])
        self.assertContains(self.client.get(url), 'Before')
        self.client.post(url, {'title': 'Lesson', 'content': 'After'})
        self.assertEqual(Text.objects.get().content, 'After')
        self.assertEqual(Content.objects.count(), 1)

    def test_item_of_another_module_cannot_be_edited(self):
        other = make_text(make_module())
        url = reverse('module_content_update', args=[self.module.pk, 'text', other.object_id])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_delete_removes_item_and_file(self):
        self.client.post(self.create_url('image'), {'title': 'x', 'file': image_upload()})
        image = Image.objects.get()
        storage, name = image.file.storage, image.file.name
        self.assertTrue(storage.exists(name))
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                reverse('module_content_delete', args=[self.module.contents.get().pk])
            )
        self.assertRedirects(response, reverse('module_content_list', args=[self.module.pk]))
        self.assertFalse(Image.objects.exists())
        self.assertFalse(storage.exists(name))

    def test_replacing_a_file_removes_the_old_one(self):
        self.client.post(self.create_url('image'), {'title': 'x', 'file': image_upload('a.png')})
        image = Image.objects.get()
        old = image.file.name
        self.client.post(
            reverse('module_content_update', args=[self.module.pk, 'image', image.pk]),
            {'title': 'x', 'file': image_upload('b.png')},
        )
        image.refresh_from_db()
        self.assertNotEqual(image.file.name, old)
        self.assertFalse(image.file.storage.exists(old))


class UploadRuleTests(InstructorTestCase):
    def assertRefused(self, kind, upload):
        response = self.client.post(self.create_url(kind), {'title': 'x', 'file': upload})
        self.assertEqual(response.status_code, 200)
        self.assertIn('file', response.context['form'].errors)
        self.assertFalse(Content.objects.exists())

    def test_svg_and_disguised_images_are_refused(self):
        svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
        self.assertRefused('image', SimpleUploadedFile('a.svg', svg))
        self.assertRefused('image', SimpleUploadedFile('a.png', svg))
        self.assertRefused('image', image_upload('a.html'))

    def test_web_pages_and_programs_are_refused_as_files(self):
        for name in ('a.html', 'a.svg', 'a.exe', 'a'):
            with self.subTest(name=name):
                self.assertRefused('file', SimpleUploadedFile(name, b'x'))

    @override_settings(MAX_FILE_UPLOAD_SIZE=3, MAX_IMAGE_UPLOAD_SIZE=3)
    def test_large_uploads_are_refused(self):
        self.assertRefused('file', SimpleUploadedFile('a.txt', b'four'))
        self.assertRefused('image', image_upload())


class FileAccessTests(InstructorTestCase):
    def setUp(self):
        super().setUp()
        self.client.post(self.create_url('image'), {'title': 'x', 'file': image_upload()})
        self.client.post(
            self.create_url('file'), {'title': 'x', 'file': SimpleUploadedFile('n.txt', b'notes')}
        )
        self.image, self.file = Image.objects.get(), File.objects.get()

    def test_only_people_in_the_course_can_download(self):
        student, stranger = make_user(), make_user()
        self.course.students.add(student)
        for item in (self.image, self.file):
            url = item.get_file_url()
            self.assertEqual(Client().get(url).status_code, 302)
            for user, status in ((self.owner, 200), (student, 200), (stranger, 404)):
                with self.subTest(url=url, status=status):
                    self.client.force_login(user)
                    response = self.client.get(url)
                    self.assertEqual(response.status_code, status)
                    if status == 200:
                        self.assertTrue(response.getvalue())

    def test_documents_download_and_images_display(self):
        file, image = (
            self.client.get(self.file.get_file_url()),
            self.client.get(self.image.get_file_url()),
        )
        self.assertTrue(file['Content-Disposition'].startswith('attachment'))
        self.assertTrue(image['Content-Disposition'].startswith('inline'))
        self.assertEqual(file['X-Content-Type-Options'], 'nosniff')
        # Reading a file to the end also closes it.
        self.assertEqual(file.getvalue(), b'notes')
        self.assertTrue(image.getvalue())

    def test_media_folder_is_not_published(self):
        self.assertEqual(self.client.get(f'/media/{self.file.file.name}').status_code, 404)


class OrderTests(InstructorTestCase):
    def setUp(self):
        super().setUp()
        self.second = make_module(self.course, 'Two')
        self.third = make_module(self.course, 'Three')

    def send(self, name, data, client=None, **extra):
        body = data if isinstance(data, str) else json.dumps(data)
        return (client or self.client).post(
            reverse(name), body, content_type='application/json', **extra
        )

    def test_every_module_is_moved(self):
        response = self.send(
            'module_order', {self.third.pk: 0, self.module.pk: 1, self.second.pk: 2}
        )
        self.assertEqual(response.json(), {'saved': 'OK'})
        self.assertEqual(
            list(self.course.modules.values_list('title', flat=True)), ['Three', 'One', 'Two']
        )

    def test_every_content_is_moved(self):
        first, second = make_text(self.module, 'A'), make_text(self.module, 'B')
        self.send('content_order', {second.pk: 0, first.pk: 1})
        self.assertEqual([c.item.title for c in self.module.contents.all()], ['B', 'A'])

    def test_bad_data_is_refused(self):
        for data in ('nonsense', '[]', {}, {'x': 1}, {self.module.pk: -1}, {self.module.pk: 'a'}):
            with self.subTest(data=data):
                self.assertEqual(self.send('module_order', data).status_code, 400)

    def test_modules_of_others_stay_put(self):
        other = make_module()
        response = self.send('module_order', {self.module.pk: 5, other.pk: 9})
        self.assertEqual(response.status_code, 404)
        self.module.refresh_from_db()
        other.refresh_from_db()
        self.assertEqual((self.module.order, other.order), (0, 0))

    def test_csrf_token_is_required(self):
        strict = Client(enforce_csrf_checks=True)
        strict.login(username=self.owner.username, password=PASSWORD)
        self.assertEqual(self.send('module_order', {self.module.pk: 3}, strict).status_code, 403)
        strict.get(reverse('module_content_list', args=[self.module.pk]))
        token = strict.cookies['csrftoken'].value
        response = self.send(
            'module_order', {self.module.pk: 3}, strict, headers={'X-CSRFToken': token}
        )
        self.assertEqual(response.status_code, 200)
