from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Avg
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.utils.translation import gettext as _
from django.views.generic import DeleteView, TemplateView, UpdateView
from django.views.generic.base import View

from courses.models import Course
from courses.views import InstructorMixin
from students.progress import progress_by_student

from .forms import AnnouncementForm, ReviewForm
from .models import Announcement, Review


class ReviewView(LoginRequiredMixin, TemplateView):
    """Write, change or delete your own review of a course you joined."""

    template_name = 'community/review.html'

    def load(self):
        course = get_object_or_404(Course, pk=self.kwargs['pk'], students=self.request.user)
        if course.owner_id == self.request.user.pk:
            raise Http404
        return course, Review.objects.filter(course=course, user=self.request.user).first()

    def get(self, request, *args, **kwargs):
        course, review = self.load()
        return self.render_to_response(
            {'course': course, 'review': review, 'form': ReviewForm(instance=review)}
        )

    def post(self, request, *args, **kwargs):
        course, review = self.load()
        if 'delete' in request.POST:
            if review:
                review.delete()
            messages.success(request, _('Your review is deleted.'))
            return redirect(course)
        form = ReviewForm(request.POST, instance=review)
        if not form.is_valid():
            return self.render_to_response({'course': course, 'review': review, 'form': form})
        # A second click must change the review, not fail on the constraint.
        Review.objects.update_or_create(
            course=course, user=request.user, defaults=form.cleaned_data
        )
        messages.success(request, _('Thank you for your review.'))
        return redirect(course)


class AnnouncementListView(LoginRequiredMixin, TemplateView):
    """News of one course. The instructor also writes it here."""

    template_name = 'community/announcements.html'

    def teaches(self, course):
        user = self.request.user
        return course.owner_id == user.pk and user.has_perm(InstructorMixin.permission_required)

    def show(self, form=None):
        course = get_object_or_404(Course, pk=self.kwargs['pk'])
        if not course.can_access(self.request.user):
            raise Http404
        teaches = self.teaches(course)
        page = Paginator(course.announcements.all(), 20).get_page(self.request.GET.get('page'))
        return self.render_to_response(
            {
                'course': course,
                'page_obj': page,
                'teaches': teaches,
                'form': form or AnnouncementForm() if teaches else None,
            }
        )

    def get(self, request, *args, **kwargs):
        return self.show()

    def post(self, request, *args, **kwargs):
        course = get_object_or_404(Course, pk=kwargs['pk'], owner=request.user)
        if not self.teaches(course):
            raise PermissionDenied
        form = AnnouncementForm(request.POST)
        if not form.is_valid():
            return self.show(form)
        form.instance.course = course
        form.save()
        messages.success(request, _('Announcement posted.'))
        return redirect('community:announcements', course.pk)


class OwnAnnouncementMixin(InstructorMixin):
    def get_queryset(self):
        return Announcement.objects.filter(course__owner=self.request.user).select_related('course')


class AnnouncementUpdateView(OwnAnnouncementMixin, UpdateView):
    form_class = AnnouncementForm
    template_name = 'community/announcement_form.html'


class AnnouncementDeleteView(OwnAnnouncementMixin, DeleteView):
    http_method_names = ['post']

    def form_valid(self, form):
        course_id = self.object.course_id
        self.object.delete()
        messages.success(self.request, _('Announcement deleted.'))
        return redirect('community:announcements', course_id)


class RosterView(InstructorMixin, TemplateView):
    """How a course is doing: its students, their progress and its rating."""

    template_name = 'community/roster.html'

    def get_context_data(self, **kwargs):
        course = get_object_or_404(Course, pk=self.kwargs['pk'], owner=self.request.user)
        students = list(course.students.order_by('first_name', 'last_name', 'username'))
        progress = progress_by_student(course)
        opened = dict(course.bookmarks.values_list('user', 'updated'))
        certified = set(course.certificates.values_list('user', flat=True))
        for student in students:
            student.progress = progress[student.pk]
            student.last_opened = opened.get(student.pk)
            student.is_certified = student.pk in certified
        total = len(students)
        return super().get_context_data(
            course=course,
            total=total,
            average=sum(s.progress.percent for s in students) // total if total else 0,
            certificates=len(certified),
            rating=course.reviews.aggregate(value=Avg('rating'))['value'],
            page_obj=Paginator(students, 50).get_page(self.request.GET.get('page')),
            **kwargs,
        )


class RemoveStudentView(InstructorMixin, View):
    def post(self, request, *args, **kwargs):
        course = get_object_or_404(Course, pk=kwargs['pk'], owner=request.user)
        student = get_object_or_404(course.students, pk=kwargs['user_id'])
        course.students.remove(student)
        messages.success(
            request,
            _('%(name)s is no longer in the course.')
            % {'name': student.get_full_name() or student.get_username()},
        )
        return redirect('community:roster', course.pk)
