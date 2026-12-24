from django.urls import path

from . import views

app_name = 'chat'
urlpatterns = [
    path('room/<int:course_id>/', views.course_chat_room, name='course_chat_room'),
    path('room/<int:course_id>/messages/', views.course_messages, name='course_messages'),
]
