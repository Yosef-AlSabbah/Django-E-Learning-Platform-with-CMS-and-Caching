from django.db.models import Count, Prefetch
from django.http import Http404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.serializers import AuthTokenSerializer
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from students.models import Completion
from students.progress import award_certificate, course_progress

from ..models import Content, Course, Subject
from ..views import published_courses, serve_upload
from .pagination import StandardPagination
from .permissions import IsEnrolled
from .schema import EnrolledSerializer, ProgressSerializer, TokenSerializer
from .serializers import (
    ContentSerializer,
    CourseSerializer,
    CourseWithModulesSerializer,
    SubjectSerializer,
)


class TokenView(APIView):
    """Exchange a username and password for a token, or throw the token away.

    Send it with every request as `Authorization: Token <token>`.
    """

    def get_authenticators(self):
        # Old or wrong credentials must not stop anyone from asking for a token.
        if self.request is not None and self.request.method == 'POST':
            return []
        return super().get_authenticators()

    def get_permissions(self):
        return [AllowAny() if self.request.method == 'POST' else IsAuthenticated()]

    @extend_schema(request=AuthTokenSerializer, responses=TokenSerializer, auth=[])
    def post(self, request):
        serializer = AuthTokenSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        token, _ = Token.objects.get_or_create(user=serializer.validated_data['user'])
        return Response({'token': token.key})

    @extend_schema(request=None, responses={204: None})
    def delete(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class SubjectViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Subject.objects.annotate(total_courses=published_courses()).prefetch_related(
        Prefetch(
            'courses',
            queryset=Course.objects.published()
            .annotate(total_students=Count('students'))
            .order_by('-total_students', 'title')[:3],
            to_attr='popular',
        )
    )
    serializer_class = SubjectSerializer
    pagination_class = StandardPagination


class CourseViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Course.objects.prefetch_related('modules')
    serializer_class = CourseSerializer
    pagination_class = StandardPagination

    def get_queryset(self):
        courses = super().get_queryset()
        if self.action == 'list':
            return courses.published()
        if self.action == 'contents':
            courses = courses.prefetch_related('modules__contents__item')
        return courses.visible_to(self.request.user)

    @extend_schema(responses=CourseSerializer(many=True))
    @action(detail=False, permission_classes=[IsAuthenticated])
    def joined(self, request):
        """The courses you are enrolled in."""
        page = self.paginate_queryset(
            request.user.courses_joined.prefetch_related('modules').order_by('-created', '-pk')
        )
        return self.get_paginated_response(self.get_serializer(page, many=True).data)

    @extend_schema(request=None, responses=EnrolledSerializer)
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def enroll(self, request, *args, **kwargs):
        """Join a course."""
        course = self.get_object()
        course.students.add(request.user)
        return Response({'enrolled': True})

    @extend_schema(request=None, responses=EnrolledSerializer)
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def leave(self, request, *args, **kwargs):
        """Leave a course. Progress is kept in case you come back."""
        self.get_object().students.remove(request.user)
        return Response({'enrolled': False})

    @action(
        detail=True,
        serializer_class=CourseWithModulesSerializer,
        permission_classes=[IsAuthenticated, IsEnrolled],
    )
    def contents(self, request, *args, **kwargs):
        """A course with its lessons. For enrolled students and the instructor."""
        return self.retrieve(request, *args, **kwargs)

    @extend_schema(responses=ProgressSerializer)
    @action(detail=True, permission_classes=[IsAuthenticated, IsEnrolled])
    def progress(self, request, *args, **kwargs):
        """How far you are in a course."""
        return Response(ProgressSerializer(course_progress(request.user, self.get_object())).data)


class LessonViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Single lessons, by the `id` found in the contents of a course."""

    queryset = Content.objects.select_related('module__course', 'content_type')
    serializer_class = ContentSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        lesson = get_object_or_404(self.get_queryset(), pk=self.kwargs['pk'])
        if not lesson.module.course.can_access(self.request.user):
            raise Http404
        return lesson

    @extend_schema(methods=['POST', 'DELETE'], request=None, responses=ProgressSerializer)
    @action(detail=True, methods=['post', 'delete'])
    def done(self, request, *args, **kwargs):
        """Mark a lesson as done, or as not done. Answers with your progress."""
        lesson = self.get_object()
        course = lesson.module.course
        if not course.students.filter(pk=request.user.pk).exists():
            raise Http404
        if request.method == 'POST':
            Completion.objects.get_or_create(user=request.user, content=lesson)
            award_certificate(request.user, course)
        else:
            Completion.objects.filter(user=request.user, content=lesson).delete()
        return Response(ProgressSerializer(course_progress(request.user, course)).data)

    @extend_schema(responses={(200, 'application/octet-stream'): OpenApiTypes.BINARY})
    @action(detail=True)
    def file(self, request, *args, **kwargs):
        """Download the image or file of a lesson."""
        lesson = self.get_object()
        if lesson.content_type.model not in ('image', 'file') or lesson.item is None:
            raise Http404
        return serve_upload(request, lesson.item)
