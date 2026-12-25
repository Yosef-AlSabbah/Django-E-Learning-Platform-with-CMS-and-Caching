from django.contrib.contenttypes.models import ContentType
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers
from rest_framework.reverse import reverse

from courses.models import Content, Course, Module, Subject


class SubjectSerializer(serializers.ModelSerializer):
    total_courses = serializers.IntegerField(read_only=True)
    popular_courses = serializers.SerializerMethodField()

    def get_popular_courses(self, obj) -> list[str]:
        return [f'{course.title} ({course.total_students})' for course in obj.popular]

    class Meta:
        model = Subject
        fields = ['id', 'title', 'slug', 'total_courses', 'popular_courses']


class ModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Module
        fields = ['order', 'title', 'description']


class CourseSerializer(serializers.ModelSerializer):
    modules = ModuleSerializer(many=True, read_only=True)

    class Meta:
        model = Course
        fields = ['id', 'subject', 'title', 'slug', 'overview', 'created', 'owner', 'modules']


@extend_schema_field(str)
class ItemRelatedField(serializers.RelatedField):
    """The lesson as HTML, cleaned of scripts."""

    def to_representation(self, value) -> str:
        return value.render()


class ContentSerializer(serializers.ModelSerializer):
    kind = serializers.SerializerMethodField(help_text='text, video, image or file')
    title = serializers.CharField(source='item.title', read_only=True)
    item = ItemRelatedField(read_only=True)
    file = serializers.SerializerMethodField(help_text='Where to download an image or file.')

    def get_kind(self, content) -> str:
        # Content types are cached, unlike the relation itself.
        return ContentType.objects.get_for_id(content.content_type_id).model

    def get_file(self, content) -> str | None:
        if self.get_kind(content) not in ('image', 'file'):
            return None
        return reverse('api:lesson-file', args=[content.pk], request=self.context.get('request'))

    class Meta:
        model = Content
        fields = ['id', 'order', 'kind', 'title', 'item', 'file']


class ModuleWithContentsSerializer(serializers.ModelSerializer):
    contents = ContentSerializer(many=True, read_only=True)

    class Meta:
        model = Module
        fields = ['order', 'title', 'description', 'contents']


class CourseWithModulesSerializer(serializers.ModelSerializer):
    modules = ModuleWithContentsSerializer(many=True, read_only=True)

    class Meta:
        model = Course
        fields = ['id', 'subject', 'title', 'slug', 'overview', 'created', 'owner', 'modules']
