from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerSplitView
from rest_framework import routers

from . import views

router = routers.DefaultRouter()
router.register('courses', views.CourseViewSet)
router.register('subjects', views.SubjectViewSet)
router.register('lessons', views.LessonViewSet, basename='lesson')

app_name = 'courses'
urlpatterns = [
    path('auth/token/', views.TokenView.as_view(), name='token'),
    path('schema/', SpectacularAPIView.as_view(), name='schema'),
    path('docs/', SpectacularSwaggerSplitView.as_view(url_name='api:schema'), name='docs'),
    path('', include(router.urls)),
]
