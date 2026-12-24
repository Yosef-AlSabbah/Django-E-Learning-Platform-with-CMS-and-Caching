from django.urls import path

from . import views

app_name = 'community'
urlpatterns = [
    path('courses/<int:pk>/review/', views.ReviewView.as_view(), name='review'),
    path(
        'courses/<int:pk>/announcements/',
        views.AnnouncementListView.as_view(),
        name='announcements',
    ),
    path(
        'announcements/<int:pk>/edit/',
        views.AnnouncementUpdateView.as_view(),
        name='announcement_edit',
    ),
    path(
        'announcements/<int:pk>/delete/',
        views.AnnouncementDeleteView.as_view(),
        name='announcement_delete',
    ),
    path('courses/<int:pk>/students/', views.RosterView.as_view(), name='roster'),
    path(
        'courses/<int:pk>/students/<int:user_id>/remove/',
        views.RemoveStudentView.as_view(),
        name='remove_student',
    ),
]
