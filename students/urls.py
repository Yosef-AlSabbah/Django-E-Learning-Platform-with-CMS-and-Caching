from django.urls import path

from . import views

urlpatterns = [
    path('register/', views.StudentRegistrationView.as_view(), name='student_registration'),
    path('enroll-course/', views.StudentEnrollCourseView.as_view(), name='student_enroll_course'),
    path('courses/', views.StudentCourseListView.as_view(), name='student_course_list'),
    path('course/<int:pk>/', views.StudentCourseDetailView.as_view(), name='student_course_detail'),
    path(
        'course/<int:pk>/<int:module_id>/',
        views.StudentCourseDetailView.as_view(),
        name='student_course_detail_module',
    ),
    path(
        'course/<int:pk>/<int:module_id>/finish/',
        views.ModuleCompletionView.as_view(),
        name='student_module_finish',
    ),
    path('course/<int:pk>/leave/', views.StudentLeaveCourseView.as_view(), name='student_leave'),
    path('lesson/<int:pk>/', views.LessonCompletionView.as_view(), name='student_lesson'),
    path('certificates/<uuid:code>/', views.CertificateView.as_view(), name='certificate'),
]
