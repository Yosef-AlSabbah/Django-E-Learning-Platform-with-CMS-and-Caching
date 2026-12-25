from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from courses.fields import OrderField


class QuizQuerySet(models.QuerySet):
    def ready(self):
        """Quizzes that have questions. Students never see the others."""
        return self.filter(models.Exists(Question.objects.filter(quiz=models.OuterRef('pk'))))


class Quiz(models.Model):
    module = models.ForeignKey('courses.Module', related_name='quizzes', on_delete=models.CASCADE)
    title = models.CharField(_('Title'), max_length=200)
    introduction = models.TextField(_('Introduction'), blank=True)
    pass_mark = models.PositiveSmallIntegerField(
        _('Pass mark (%)'),
        default=70,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
    )
    max_attempts = models.PositiveSmallIntegerField(
        _('Number of attempts'),
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text=_('Leave empty to let students try as often as they like.'),
    )

    objects = QuizQuerySet.as_manager()

    class Meta:
        ordering = ['pk']
        verbose_name_plural = 'quizzes'

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('quizzes:take', args=[self.pk])

    def attempts_left(self, user):
        """None means there is no limit."""
        if self.max_attempts is None:
            return None
        return max(self.max_attempts - self.attempts.filter(user=user).count(), 0)


class Question(models.Model):
    quiz = models.ForeignKey(Quiz, related_name='questions', on_delete=models.CASCADE)
    text = models.TextField(_('Question'))
    explanation = models.TextField(
        _('Explanation'), blank=True, help_text=_('Shown together with the right answer.')
    )
    order = OrderField(blank=True, for_fields=['quiz'])

    class Meta:
        ordering = ['order', 'pk']

    def __str__(self):
        return self.text[:80]

    @property
    def right_choices(self):
        return {choice.pk for choice in self.choices.all() if choice.is_correct}


class Choice(models.Model):
    question = models.ForeignKey(Question, related_name='choices', on_delete=models.CASCADE)
    text = models.CharField(_('Answer'), max_length=300)
    is_correct = models.BooleanField(_('This answer is right'), default=False)

    class Meta:
        ordering = ['pk']

    def __str__(self):
        return self.text


class Attempt(models.Model):
    quiz = models.ForeignKey(Quiz, related_name='attempts', on_delete=models.CASCADE)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name='quiz_attempts', on_delete=models.CASCADE
    )
    score = models.PositiveSmallIntegerField()
    total = models.PositiveSmallIntegerField()
    passed = models.BooleanField()
    submitted_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-submitted_on', '-pk']
        indexes = [models.Index(fields=['quiz', 'user'])]

    def __str__(self):
        return f'{self.user}: {self.score}/{self.total}'

    def get_absolute_url(self):
        return reverse('quizzes:result', args=[self.pk])

    @property
    def percent(self):
        return self.score * 100 // self.total if self.total else 0


class Answer(models.Model):
    attempt = models.ForeignKey(Attempt, related_name='answers', on_delete=models.CASCADE)
    question = models.ForeignKey(Question, related_name='answers', on_delete=models.CASCADE)
    choices = models.ManyToManyField(Choice, related_name='answers')
    is_correct = models.BooleanField()

    class Meta:
        ordering = ['question__order', 'question']

    def __str__(self):
        return f'{self.attempt}, {self.question}'
