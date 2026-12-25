from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from django.views.i18n import set_language

from courses.views import HomeView

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('accounts/', include('accounts.urls')),
    path('language/', set_language, name='set_language'),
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
