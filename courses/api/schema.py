from rest_framework import serializers


class EnrolledSerializer(serializers.Serializer):
    enrolled = serializers.BooleanField()


class ProgressSerializer(serializers.Serializer):
    done = serializers.IntegerField(help_text='Lessons done and quizzes passed.')
    total = serializers.IntegerField()
    percent = serializers.IntegerField()
    finished = serializers.BooleanField()


class TokenSerializer(serializers.Serializer):
    token = serializers.CharField()
