import json
import time
from collections import deque

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import User
from django.utils import timezone

from chat.models import Message
from courses.models import Course

MAX_MESSAGE_LENGTH = 2000
# At most RATE_LIMIT messages per connection in RATE_WINDOW seconds.
RATE_LIMIT = 10
RATE_WINDOW = 10

NOT_SIGNED_IN = 4401
NOT_ALLOWED = 4403


class ChatConsumer(AsyncWebsocketConsumer):
    room_group_name = None

    async def connect(self):
        self.user = self.scope['user']
        self.course_id = int(self.scope['url_route']['kwargs']['course_id'])
        self.sent_at = deque(maxlen=RATE_LIMIT)

        if not self.user.is_authenticated:
            await self.close(code=NOT_SIGNED_IN)
            return
        if not await self.can_access():
            await self.close(code=NOT_ALLOWED)
            return

        self.room_group_name = f'chat_{self.course_id}'
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if self.room_group_name:
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        try:
            data = json.loads(text_data)
        except (TypeError, ValueError, RecursionError):
            data = None
        if not isinstance(data, dict):
            await self.send_error('invalid')
        elif 'remove' in data:
            await self.remove_message(data['remove'])
        else:
            await self.add_message(data.get('message'))

    async def add_message(self, content):
        if not isinstance(content, str) or not content.strip():
            await self.send_error('invalid')
            return
        content = content.strip()
        if len(content) > MAX_MESSAGE_LENGTH:
            await self.send_error('too_long')
            return
        if self.is_flooding():
            await self.send_error('too_fast')
            return
        # Enrolment can end while the page stays open.
        if not await self.can_access():
            await self.close(code=NOT_ALLOWED)
            return

        # Save first, so nobody sees a message that was never stored.
        message = await Message.objects.acreate(
            user=self.user, course_id=self.course_id, content=content
        )
        await self.channel_layer.group_send(self.room_group_name, message.as_event())

    async def remove_message(self, message_id):
        if not isinstance(message_id, int) or not await self.hide(message_id):
            await self.send_error('not_removed')
            return
        await self.channel_layer.group_send(
            self.room_group_name, {'type': 'chat_removed', 'id': message_id}
        )

    @database_sync_to_async
    def hide(self, message_id):
        """Students remove their own messages; the instructor removes any."""
        course = self.get_course()
        if course is None:
            return False
        messages = course.chat_messages.visible().filter(pk=message_id)
        if not course.can_moderate(self.user):
            messages = messages.filter(user=self.user)
        return messages.update(removed_on=timezone.now(), removed_by=self.user)

    async def chat_message(self, event):
        await self.send(text_data=json.dumps(event))

    async def chat_removed(self, event):
        await self.send(text_data=json.dumps(event))

    async def enrolment_ended(self, event):
        if self.user.pk in event['users'] and not await self.can_access():
            await self.close(code=NOT_ALLOWED)

    async def send_error(self, code):
        await self.send(text_data=json.dumps({'type': 'error', 'code': code}))

    def is_flooding(self):
        now = time.monotonic()
        if len(self.sent_at) == RATE_LIMIT and now - self.sent_at[0] < RATE_WINDOW:
            return True
        self.sent_at.append(now)
        return False

    @database_sync_to_async
    def can_access(self):
        return self.get_course() is not None

    def get_course(self):
        """The course, if the account may still use its chat.

        The account is read again: it can be switched off while the page is open.
        """
        user = User.objects.filter(pk=self.user.pk, is_active=True).first()
        course = Course.objects.filter(pk=self.course_id).first()
        if user is None or course is None or not course.can_access(user):
            return None
        self.user = user
        return course
