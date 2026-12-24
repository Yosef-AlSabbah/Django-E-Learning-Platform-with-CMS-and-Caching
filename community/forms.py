from django import forms
from django.utils.translation import gettext_lazy as _

from .models import Announcement, Review


class ReviewForm(forms.ModelForm):
    rating = forms.TypedChoiceField(
        label=_('Rating'),
        coerce=int,
        choices=[(number, str(number)) for number in range(1, 6)],
        widget=forms.RadioSelect,
    )

    class Meta:
        model = Review
        fields = ['rating', 'text']
        widgets = {'text': forms.Textarea(attrs={'rows': 4})}


class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ['title', 'body']
        widgets = {'body': forms.Textarea(attrs={'rows': 6})}
