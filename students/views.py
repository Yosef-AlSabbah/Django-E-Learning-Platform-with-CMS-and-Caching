from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.generic import CreateView, DetailView, FormView, ListView, View

from accounts.forms import RegistrationForm
from courses.models import Content, Course, Module

from .forms import CourseEnrollForm
from .models import Bookmark, Certificate, Completion
from .progress import Progress, award_certificate, progress_by_course, progress_by_module


class StudentRegistrationView(CreateView):
    template_name = 'students/student/registration.html'
    form_class = RegistrationForm

    def get_success_url(self):
        # Only follow links that stay on this site.
        target = self.request.POST.get('next') or self.request.GET.get('next', '')
        if url_has_allowed_host_and_scheme(
            target, allowed_hosts={self.request.get_host()}, require_https=self.request.is_secure()
        ):
            return target
        return reverse('student_course_list')

    def get_context_data(self, **kwargs):
        target = self.request.POST.get('next') or self.request.GET.get('next', '')
        return super().get_context_data(next=target, **kwargs)

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.get_success_url())
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        return response


class StudentEnrollCourseView(LoginRequiredMixin, FormView):
    form_class = CourseEnrollForm

    def get(self, request, *args, **kwargs):
        # Reached after signing in from an enrol button: there is no form here.
        return redirect('course_list')

    def form_valid(self, form):
        course = form.cleaned_data['course']
        course.students.add(self.request.user)
        messages.success(self.request, _('You are enrolled. Enjoy the course!'))
        return redirect(reverse('student_course_detail', args=[course.pk]))

    def form_invalid(self, form):
        return redirect('course_list')


class StudentLeaveCourseView(LoginRequiredMixin, View):
    """End an enrolment. Progress is kept in case the student comes back."""

    def post(self, request, *args, **kwargs):
        course = get_object_or_404(Course, pk=kwargs['pk'], students=request.user)
        course.students.remove(request.user)
        messages.success(
            request, _('You left the course. Your progress is kept if you enrol again.')
        )
        return redirect('student_course_list')


class StudentCourseListView(LoginRequiredMixin, ListView):
    model = Course
    template_name = 'students/course/list.html'

    def get_queryset(self):
        return self.request.user.courses_joined.select_related('subject', 'owner')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        courses = list(self.object_list)
        progress = progress_by_course(user, courses)
        places = {
            course: (updated, title)
            for course, updated, title in user.bookmarks.values_list(
                'course', 'updated', 'module__title'
            )
        }
        certificates = {c.course_id: c for c in user.certificates.all()}
        for course in courses:
            course.progress = progress[course.pk]
            course.certificate = certificates.pop(course.pk, None)
            course.opened, course.place = places.get(course.pk, (None, ''))
        # The course opened last comes first.
        courses.sort(
            key=lambda course: course.opened.timestamp() if course.opened else 0, reverse=True
        )
        context['current'] = [c for c in courses if not c.progress.finished]
        context['finished'] = [c for c in courses if c.progress.finished]
        context['other_certificates'] = certificates.values()
        return context


@method_decorator(never_cache, name='dispatch')
class StudentCourseDetailView(LoginRequiredMixin, DetailView):
    model = Course
    context_object_name = 'course'
    template_name = 'students/course/detail.html'

    def get_object(self, queryset=None):
        course = super().get_object(queryset)
        user = self.request.user
        self.enrolled = course.students.filter(pk=user.pk).exists()
        if not (self.enrolled or course.can_moderate(user)):
            raise Http404
        return course

    def get_module(self, modules, enrolled):
        """The module in the address, else the one opened last, else the first."""
        if 'module_id' in self.kwargs:
            wanted = self.kwargs['module_id']
        elif enrolled:
            wanted = (
                self.request.user.bookmarks.filter(course=self.object)
                .values_list('module', flat=True)
                .first()
            )
        else:
            wanted = None
        for index, module in enumerate(modules):
            if module.pk == wanted:
                return index
        if 'module_id' in self.kwargs:
            raise Http404
        return 0

    def keep_place(self, module):
        place = {'user': self.request.user, 'course': self.object}
        # Nearly always one query. update_or_create would take four.
        if not Bookmark.objects.filter(**place).update(module=module, updated=timezone.now()):
            Bookmark.objects.update_or_create(**place, defaults={'module': module})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        enrolled = self.enrolled
        modules = list(self.object.modules.all())
        context.update(modules=modules, enrolled=enrolled)
        if not modules:
            if 'module_id' in self.kwargs:
                raise Http404
            return context

        index = self.get_module(modules, enrolled)
        module = modules[index]
        contents = list(module.contents.prefetch_related('item'))
        context.update(
            module=module,
            contents=contents,
            quizzes=list(module.quizzes.ready()),
            previous_module=modules[index - 1] if index else None,
            next_module=modules[index + 1] if index + 1 < len(modules) else None,
        )
        if enrolled:
            self.keep_place(module)
            progress = progress_by_module(user, self.object)
            for item in modules:
                item.is_finished = item.pk in progress and progress[item.pk].finished
            done = set(
                user.completions.filter(content__in=contents).values_list('content', flat=True)
            )
            for content in contents:
                content.is_done = content.pk in done
            passed = (
                set(user.quiz_attempts.filter(passed=True).values_list('quiz', flat=True))
                if context['quizzes']
                else set()
            )
            for quiz in context['quizzes']:
                quiz.is_passed = quiz.pk in passed
            context['progress'] = Progress(
                sum(item.done for item in progress.values()),
                sum(item.total for item in progress.values()),
            )
            context['certificate'] = user.certificates.filter(course=self.object).first()
        return context


class ProgressMixin(LoginRequiredMixin):
    def celebrate(self, course):
        """Award the certificate, and redirect to it the first time."""
        certificate = award_certificate(self.request.user, course)
        if certificate is None:
            return None
        messages.success(self.request, _('You finished the course. Congratulations!'))
        return redirect(certificate)


class LessonCompletionView(ProgressMixin, View):
    """Mark one lesson as done, or as not done."""

    def post(self, request, *args, **kwargs):
        content = get_object_or_404(
            Content.objects.select_related('module__course'),
            pk=kwargs['pk'],
            module__course__students=request.user,
        )
        course = content.module.course
        if request.POST.get('done') == '1':
            Completion.objects.get_or_create(user=request.user, content=content)
            response = self.celebrate(course)
            if response:
                return response
        else:
            Completion.objects.filter(user=request.user, content=content).delete()
        url = reverse('student_course_detail_module', args=[course.pk, content.module_id])
        return redirect(f'{url}#lesson-{content.pk}')


class ModuleCompletionView(ProgressMixin, View):
    """Mark every lesson of a module as done and open the next module."""

    def post(self, request, *args, **kwargs):
        module = get_object_or_404(
            Module.objects.select_related('course'),
            pk=kwargs['module_id'],
            course=kwargs['pk'],
            course__students=request.user,
        )
        Completion.objects.bulk_create(
            [Completion(user=request.user, content=content) for content in module.contents.all()],
            ignore_conflicts=True,
        )
        response = self.celebrate(module.course)
        if response:
            return response
        # A quiz is part of the module, so it comes before the next one.
        quiz = module.quizzes.ready().exclude(
            attempts__in=request.user.quiz_attempts.filter(passed=True)
        )
        if quiz:
            return redirect(quiz.first())
        modules = list(module.course.modules.values_list('pk', flat=True))
        following = modules[modules.index(module.pk) + 1 :]
        return redirect(
            'student_course_detail_module',
            module.course_id,
            following[0] if following else module.pk,
        )


class CertificateView(DetailView):
    """Public, so that an employer or school can check a certificate by its link."""

    model = Certificate
    slug_field = 'code'
    slug_url_kwarg = 'code'
    template_name = 'students/certificate.html'
