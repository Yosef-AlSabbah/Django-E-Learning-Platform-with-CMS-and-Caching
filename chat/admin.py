from django.contrib import admin

from chat.models import Message


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['sent_on', 'user', 'course', 'content', 'removed_on']
    list_filter = ['sent_on', 'removed_on', 'course']
    search_fields = ['content']
    raw_id_fields = ['user', 'removed_by']
