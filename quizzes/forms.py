from django import forms
from django.forms.models import BaseInlineFormSet, inlineformset_factory
from django.utils.translation import gettext_lazy as _

from .models import Choice, Question, Quiz


class QuizForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = ['title', 'introduction', 'pass_mark', 'max_attempts']
        widgets = {'introduction': forms.Textarea(attrs={'rows': 3})}


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['text', 'explanation']
        widgets = {
            'text': forms.Textarea(attrs={'rows': 3}),
            'explanation': forms.Textarea(attrs={'rows': 3}),
        }


class BaseChoiceFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        kept = [
            form.cleaned_data
            for form in self.forms
            if form.cleaned_data.get('text') and not form.cleaned_data.get('DELETE')
        ]
        if len(kept) < 2:
            raise forms.ValidationError(_('Give at least two answers to choose from.'))
        if not any(data.get('is_correct') for data in kept):
            raise forms.ValidationError(_('Mark at least one answer as right.'))


ChoiceFormSet = inlineformset_factory(
    Question,
    Choice,
    formset=BaseChoiceFormSet,
    fields=['text', 'is_correct'],
    extra=4,
    max_num=8,
    validate_max=True,
    can_delete=True,
    can_delete_extra=False,
)


class TakeQuizForm(forms.Form):
    """One field per question: a single choice, or several when several are right."""

    def __init__(self, quiz, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.questions = list(quiz.questions.prefetch_related('choices'))
        for question in self.questions:
            options = [(str(choice.pk), choice.text) for choice in question.choices.all()]
            single = len(question.right_choices) == 1
            self.fields[f'question_{question.pk}'] = (
                forms.ChoiceField if single else forms.MultipleChoiceField
            )(
                label=question.text,
                choices=options,
                widget=forms.RadioSelect if single else forms.CheckboxSelectMultiple,
                help_text='' if single else _('Choose every right answer.'),
                error_messages={'required': _('Answer this question.')},
            )

    def chosen(self, question):
        value = self.cleaned_data[f'question_{question.pk}']
        return {int(pk) for pk in ([value] if isinstance(value, str) else value)}
