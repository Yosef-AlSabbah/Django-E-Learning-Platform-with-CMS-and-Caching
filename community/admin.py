from django.contrib import admin

from .models import Announcement, Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['course', 'user', 'rating', 'updated']
    list_filter = ['rating', 'updated']
    search_fields = ['text', 'course__title', 'user__username']
    raw_id_fields = ['course', 'user']


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ['title', 'course', 'created']
    search_fields = ['title', 'body', 'course__title']
    raw_id_fields = ['course']
