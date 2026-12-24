from django.conf import settings
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from courses.views import HomeView

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path(
        'accounts/login/',
        auth_views.LoginView.as_view(redirect_authenticated_user=True),
        name='login',
    ),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('admin/', admin.site.urls),
    path('course/', include('courses.urls')),
    path('students/', include('students.urls')),
    path('api/', include('courses.api.urls', namespace='api')),
    path('chat/', include('chat.urls')),
    path('quizzes/', include('quizzes.urls')),
    path('community/', include('community.urls')),
]

if settings.DEBUG_TOOLBAR:
    urlpatterns.append(path('__debug__/', include('debug_toolbar.urls')))

# Uploads are not published under MEDIA_URL: courses.views.ItemFileView serves
# them after checking that the visitor may open the course.
