from asgiref.sync import async_to_sync
from channels.db import database_sync_to_async
from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import AnonymousUser
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from chat.consumers import MAX_MESSAGE_LENGTH, RATE_LIMIT, ChatConsumer
from chat.models import Message
from courses.tests.factories import make_course, make_user

IN_MEMORY = {'default': {'BACKEND': 'channels.layers.InMemoryChannelLayer'}}


class ChatPageTests(TestCase):
    def setUp(self):
        self.course = make_course()
        self.student = make_user()
        self.course.students.add(self.student)
        self.url = reverse('chat:course_chat_room', args=[self.course.pk])

    def test_only_the_class_can_open_the_room(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)
        for user, status in ((self.student, 200), (self.course.owner, 200), (make_user(), 403)):
            self.client.force_login(user)
            self.assertEqual(self.client.get(self.url).status_code, status)

    def test_history_is_escaped(self):
        Message.objects.create(user=self.student, course=self.course, content='<script>x</script>')
        self.client.force_login(self.student)
        self.assertContains(self.client.get(self.url), '&lt;script&gt;x&lt;/script&gt;')

    def test_earlier_and_missed_messages(self):
        messages = [
            Message.objects.create(user=self.student, course=self.course, content=f'Line {n}')
            for n in range(55)
        ]
        messages[3].removed_on = timezone.now()
        messages[3].save()
        Message.objects.create(user=self.student, course=make_course(), content='Elsewhere')
        self.client.force_login(self.student)
        page = self.client.get(self.url)
        self.assertContains(page, 'Show earlier messages')
        self.assertNotContains(page, 'Line 3<')
        url = reverse('chat:course_messages', args=[self.course.pk])
        earlier = self.client.get(url, {'before': messages[5].pk}).json()
        self.assertEqual(
            [item['message'] for item in earlier['messages']],
            ['Line 0', 'Line 1', 'Line 2', 'Line 4'],
        )
        self.assertFalse(earlier['more'])
        missed = self.client.get(url, {'after': messages[53].pk}).json()
        self.assertEqual([item['message'] for item in missed['messages']], ['Line 54'])
        self.assertEqual(self.client.get(url, {'before': 'x'}).status_code, 400)
        self.assertEqual(self.client.get(url, {'before': '9' * 40}).status_code, 200)
        self.client.force_login(make_user())
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_unknown_course(self):
        client = Client()
        client.force_login(self.student)
        self.assertEqual(
            client.get(reverse('chat:course_chat_room', args=[999999])).status_code, 404
        )


@override_settings(CHANNEL_LAYERS=IN_MEMORY)
class ChatSocketTests(TransactionTestCase):
    def setUp(self):
        self.course = make_course()
        self.student = make_user('ada')
        self.course.students.add(self.student)

    def socket(self, user):
        socket = WebsocketCommunicator(ChatConsumer.as_asgi(), f'/ws/chat/room/{self.course.pk}/')
        socket.scope['user'] = user
        socket.scope['url_route'] = {'kwargs': {'course_id': str(self.course.pk)}}
        return socket

    @async_to_sync
    async def test_strangers_and_visitors_cannot_connect(self):
        for user in (AnonymousUser(), await database_sync_to_async(make_user)()):
            connected, _ = await self.socket(user).connect()
            self.assertFalse(connected)

    @async_to_sync
    async def test_message_is_saved_and_reaches_the_class(self):
        sender, reader = self.socket(self.student), self.socket(self.course.owner)
        for socket in (sender, reader):
            connected, _ = await socket.connect()
            self.assertTrue(connected)
        await sender.send_json_to({'message': '  Hello  '})
        received = await reader.receive_json_from()
        stored = await Message.objects.aget()
        self.assertEqual((received['message'], received['user']), ('Hello', 'ada'))
        self.assertEqual((stored.content, stored.pk), ('Hello', received['id']))
        await sender.disconnect()
        await reader.disconnect()

    @async_to_sync
    async def test_removing_messages(self):
        create = Message.objects.acreate
        mine = await create(user=self.student, course=self.course, content='Mine')
        other = await create(user=self.course.owner, course=self.course, content='Not mine')
        student, owner = self.socket(self.student), self.socket(self.course.owner)
        await student.connect()
        await owner.connect()
        for bad in (other.pk, 'x', 10**30, None):
            await student.send_json_to({'remove': bad})
            self.assertEqual((await student.receive_json_from())['code'], 'not_removed')
        await student.send_json_to({'remove': mine.pk})
        for socket in (student, owner):
            self.assertEqual(
                await socket.receive_json_from(), {'type': 'chat_removed', 'id': mine.pk}
            )
        mine2 = await create(user=self.student, course=self.course, content='Rude')
        await owner.send_json_to({'remove': mine2.pk})
        self.assertEqual((await student.receive_json_from())['id'], mine2.pk)
        await mine2.arefresh_from_db()
        self.assertEqual(mine2.removed_by_id, self.course.owner_id)
        self.assertEqual(await Message.objects.visible().acount(), 1)
        await student.disconnect()
        await owner.disconnect()

    @async_to_sync
    async def test_chat_closes_when_a_student_leaves(self):
        student, owner = self.socket(self.student), self.socket(self.course.owner)
        await student.connect()
        await owner.connect()
        await database_sync_to_async(self.course.students.remove)(self.student)
        closed = await student.receive_output()
        self.assertEqual((closed['type'], closed['code']), ('websocket.close', 4403))
        self.assertTrue(await owner.receive_nothing())
        await owner.disconnect()

    @async_to_sync
    async def test_bad_messages_are_refused(self):
        socket = self.socket(self.student)
        await socket.connect()
        for text, code in (
            ('nonsense', 'invalid'),
            ('[]', 'invalid'),
            ('{"message": 3}', 'invalid'),
            ('{"message": "   "}', 'invalid'),
            (f'{{"message": "{"x" * (MAX_MESSAGE_LENGTH + 1)}"}}', 'too_long'),
        ):
            await socket.send_to(text_data=text)
            self.assertEqual(await socket.receive_json_from(), {'type': 'error', 'code': code})
        self.assertEqual(await Message.objects.acount(), 0)
        await socket.disconnect()

    @async_to_sync
    async def test_floods_are_slowed_down(self):
        socket = self.socket(self.student)
        await socket.connect()
        for _ in range(RATE_LIMIT):
            await socket.send_json_to({'message': 'x'})
            await socket.receive_json_from()
        await socket.send_json_to({'message': 'x'})
        self.assertEqual((await socket.receive_json_from())['code'], 'too_fast')
        await socket.disconnect()

    @async_to_sync
    async def test_leaving_the_course_ends_the_connection(self):
        socket = self.socket(self.student)
        await socket.connect()
        await database_sync_to_async(self.course.students.remove)(self.student)
        await socket.send_json_to({'message': 'still here?'})
        self.assertEqual((await socket.receive_output())['type'], 'websocket.close')
        self.assertEqual(await Message.objects.acount(), 0)

    @async_to_sync
    async def test_switching_off_an_account_closes_its_chat(self):
        socket = self.socket(self.student)
        await socket.connect()
        self.student.is_active = False
        await self.student.asave()
        self.assertEqual((await socket.receive_output())['type'], 'websocket.close')
        self.assertFalse((await self.socket(self.student).connect())[0])
