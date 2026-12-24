from datetime import timedelta

from django import template
from django.db.models import Avg, Count
from django.utils import timezone

from community.models import Announcement

register = template.Library()


@register.inclusion_tag('community/stars.html')
def stars(rating, total=None):
    """A rating such as 4.5, for eyes and for screen readers."""
    return {'rating': rating, 'total': total}


@register.inclusion_tag('community/reviews.html', takes_context=True)
def course_reviews(context, course):
    user = context['user']
    reviews = course.reviews.select_related('user')
    mine = reviews.filter(user=user).first() if user.is_authenticated else None
    summary = course.reviews.aggregate(rating=Avg('rating'), total=Count('pk'))
    return {
        'course': course,
        'reviews': reviews.exclude(text='')[:20],
        'mine': mine,
        'can_review': context.get('enrolled') and course.owner_id != user.pk,
        **summary,
    }


@register.inclusion_tag('community/news.html', takes_context=True)
def recent_news(context):
    """What instructors of the user's courses announced in the last month."""
    return {
        'news': Announcement.objects.filter(
            course__students=context['user'], created__gte=timezone.now() - timedelta(days=30)
        ).select_related('course')[:3]
    }
