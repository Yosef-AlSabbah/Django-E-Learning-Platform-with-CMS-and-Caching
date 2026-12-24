from django.contrib import admin

from .models import Attempt, Choice, Question, Quiz


class ChoiceInline(admin.TabularInline):
    model = Choice


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ['title', 'module', 'pass_mark', 'max_attempts']
    search_fields = ['title']
    raw_id_fields = ['module']


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'quiz']
    search_fields = ['text']
    raw_id_fields = ['quiz']
    inlines = [ChoiceInline]


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ['quiz', 'user', 'score', 'total', 'passed', 'submitted_on']
    list_filter = ['passed', 'submitted_on']
    raw_id_fields = ['quiz', 'user']
