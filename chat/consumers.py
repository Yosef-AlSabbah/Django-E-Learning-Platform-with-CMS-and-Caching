import json
import time
from collections import deque

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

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
            content = json.loads(text_data)['message']
        except (TypeError, ValueError, KeyError):
            await self.send_error('invalid')
            return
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
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'id': message.pk,
                'message': message.content,
                'user': self.user.get_username(),
                'name': self.user.get_full_name() or self.user.get_username(),
                'datetime': message.sent_on.isoformat(),
            },
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps(event))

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
        course = Course.objects.filter(pk=self.course_id).first()
        return course is not None and course.can_access(self.user)
