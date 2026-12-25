from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Count, Max
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.utils.translation import gettext as _
from django.views.generic import CreateView, DeleteView, DetailView, TemplateView, UpdateView
from django.views.generic.base import TemplateResponseMixin, View

from courses.models import Module
from courses.views import InstructorMixin
from students.views import ProgressMixin

from .forms import ChoiceFormSet, QuestionForm, QuizForm, TakeQuizForm
from .models import Answer, Attempt, Question, Quiz

# For students


class TakeQuizView(ProgressMixin, TemplateResponseMixin, View):
    template_name = 'quizzes/take.html'

    def get_quiz(self):
        quiz = get_object_or_404(
            Quiz.objects.ready().select_related('module__course'), pk=self.kwargs['pk']
        )
        self.course = quiz.module.course
        if not self.course.can_access(self.request.user):
            raise Http404
        return quiz

    def show(self, quiz, form):
        user = self.request.user
        return self.render_to_response(
            {
                'quiz': quiz,
                'module': quiz.module,
                'course': self.course,
                'form': form,
                'attempts': quiz.attempts.filter(user=user),
                'attempts_left': quiz.attempts_left(user),
                'enrolled': self.course.students.filter(pk=user.pk).exists(),
            }
        )

    def get(self, request, *args, **kwargs):
        quiz = self.get_quiz()
        return self.show(quiz, TakeQuizForm(quiz))

    def post(self, request, *args, **kwargs):
        quiz = self.get_quiz()
        if not self.course.students.filter(pk=request.user.pk).exists():
            messages.error(request, _('Only enrolled students can hand in answers.'))
            return redirect(quiz)
        form = TakeQuizForm(quiz, request.POST)
        if not form.is_valid():
            return self.show(quiz, form)
        with transaction.atomic():
            # Two answers sent at the same moment must not beat the limit.
            Quiz.objects.select_for_update().get(pk=quiz.pk)
            if quiz.attempts_left(request.user) == 0:
                messages.error(request, _('You have no attempts left.'))
                return redirect(quiz)
            attempt = self.grade(quiz, form)
        if attempt.passed:
            response = self.celebrate(self.course)
            if response:
                return response
        return redirect(attempt)

    def grade(self, quiz, form):
        chosen = {question: form.chosen(question) for question in form.questions}
        score = sum(question.right_choices == picks for question, picks in chosen.items())
        attempt = Attempt.objects.create(
            quiz=quiz,
            user=self.request.user,
            score=score,
            total=len(chosen),
            passed=score * 100 >= quiz.pass_mark * len(chosen),
        )
        for question, picks in chosen.items():
            answer = Answer.objects.create(
                attempt=attempt, question=question, is_correct=question.right_choices == picks
            )
            answer.choices.set(picks)
        return attempt


class ResultView(LoginRequiredMixin, DetailView):
    model = Attempt
    context_object_name = 'attempt'
    template_name = 'quizzes/result.html'

    def get_queryset(self):
        return self.request.user.quiz_attempts.select_related('quiz__module__course')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        quiz, user = self.object.quiz, self.request.user
        course = quiz.module.course
        if not course.can_access(user):
            raise Http404
        left = quiz.attempts_left(user)
        answers = list(self.object.answers.prefetch_related('choices', 'question__choices'))
        for answer in answers:
            answer.picked = {choice.pk for choice in answer.choices.all()}
        context.update(
            quiz=quiz,
            module=quiz.module,
            course=course,
            answers=answers,
            attempts_left=left,
            # Showing answers earlier would give away the next attempt.
            show_answers=left == 0 or quiz.attempts.filter(user=user, passed=True).exists(),
        )
        return context


# For instructors


class QuizMixin(InstructorMixin):
    def get_queryset(self):
        return Quiz.objects.filter(module__course__owner=self.request.user).select_related(
            'module__course'
        )


class QuizCreateView(InstructorMixin, CreateView):
    form_class = QuizForm
    template_name = 'quizzes/quiz_form.html'

    def get_module(self):
        return get_object_or_404(
            Module, pk=self.kwargs['module_id'], course__owner=self.request.user
        )

    def get_context_data(self, **kwargs):
        return super().get_context_data(module=self.get_module(), **kwargs)

    def form_valid(self, form):
        form.instance.module = self.get_module()
        quiz = form.save()
        return redirect('quizzes:question_create', quiz.pk)


class QuizUpdateView(QuizMixin, UpdateView):
    form_class = QuizForm
    template_name = 'quizzes/quiz_form.html'

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            module=self.object.module,
            questions=self.object.questions.prefetch_related('choices'),
            **kwargs,
        )

    def form_valid(self, form):
        form.save()
        messages.success(self.request, _('Quiz saved.'))
        return redirect('quizzes:edit', self.object.pk)


class QuizDeleteView(QuizMixin, DeleteView):
    http_method_names = ['post']

    def form_valid(self, form):
        module_id = self.object.module_id
        self.object.delete()
        messages.success(self.request, _('Quiz deleted.'))
        return redirect('module_content_list', module_id)


class QuestionEditView(InstructorMixin, TemplateResponseMixin, View):
    """Create a question with its answers, or edit one."""

    template_name = 'quizzes/question_form.html'

    def load(self):
        owner = self.request.user
        if 'quiz_id' in self.kwargs:
            self.quiz = get_object_or_404(
                Quiz, pk=self.kwargs['quiz_id'], module__course__owner=owner
            )
            return Question(quiz=self.quiz)
        question = get_object_or_404(
            Question.objects.select_related('quiz'),
            pk=self.kwargs['pk'],
            quiz__module__course__owner=owner,
        )
        self.quiz = question.quiz
        return question

    def show(self, form, formset):
        return self.render_to_response({'quiz': self.quiz, 'form': form, 'formset': formset})

    def get(self, request, *args, **kwargs):
        question = self.load()
        return self.show(QuestionForm(instance=question), ChoiceFormSet(instance=question))

    def post(self, request, *args, **kwargs):
        question = self.load()
        form = QuestionForm(request.POST, instance=question)
        formset = ChoiceFormSet(request.POST, instance=question)
        if not (form.is_valid() and formset.is_valid()):
            return self.show(form, formset)
        with transaction.atomic():
            form.save()
            formset.save()
        messages.success(request, _('Question saved.'))
        if 'another' in request.POST:
            return redirect('quizzes:question_create', self.quiz.pk)
        return redirect('quizzes:edit', self.quiz.pk)


class QuestionDeleteView(InstructorMixin, View):
    def post(self, request, *args, **kwargs):
        question = get_object_or_404(
            Question, pk=kwargs['pk'], quiz__module__course__owner=request.user
        )
        question.delete()
        messages.success(request, _('Question deleted.'))
        return redirect('quizzes:edit', question.quiz_id)


class ResultListView(QuizMixin, TemplateView):
    template_name = 'quizzes/results.html'

    def get_context_data(self, **kwargs):
        quiz = get_object_or_404(self.get_queryset(), pk=self.kwargs['pk'])
        rows = (
            quiz.attempts.order_by()
            .values('user', 'user__username', 'user__first_name', 'user__last_name')
            .annotate(attempts=Count('pk'), best=Max('score'), last=Max('submitted_on'))
            .order_by('-last')
        )
        passed = set(quiz.attempts.filter(passed=True).values_list('user', flat=True))
        results = [
            {
                **row,
                'name': f'{row["user__first_name"]} {row["user__last_name"]}'.strip()
                or row['user__username'],
                'passed': row['user'] in passed,
            }
            for row in rows
        ]
        return super().get_context_data(
            quiz=quiz, module=quiz.module, results=results, passed=len(passed), **kwargs
        )


class ResetAttemptsView(QuizMixin, View):
    """Let a student who ran out of attempts start again."""

    def post(self, request, *args, **kwargs):
        quiz = get_object_or_404(self.get_queryset(), pk=kwargs['pk'])
        quiz.attempts.filter(user=kwargs['user_id']).delete()
        messages.success(request, _('The student can start this quiz again.'))
        return redirect('quizzes:results', quiz.pk)
