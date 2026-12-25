from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.generic import CreateView, DetailView, FormView, ListView

from courses.models import Course

from .forms import CourseEnrollForm


class StudentRegistrationView(CreateView):
    template_name = 'students/student/registration.html'
    form_class = UserCreationForm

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


class StudentCourseListView(LoginRequiredMixin, ListView):
    model = Course
    template_name = 'students/course/list.html'

    def get_queryset(self):
        return self.request.user.courses_joined.select_related('subject', 'owner')


@method_decorator(never_cache, name='dispatch')
class StudentCourseDetailView(LoginRequiredMixin, DetailView):
    model = Course
    context_object_name = 'course'
    template_name = 'students/course/detail.html'

    def get_object(self, queryset=None):
        course = super().get_object(queryset)
        if not course.can_access(self.request.user):
            raise Http404
        return course

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        modules = list(self.object.modules.all())
        if 'module_id' in self.kwargs:
            index = next(
                (i for i, module in enumerate(modules) if module.pk == self.kwargs['module_id']),
                None,
            )
            if index is None:
                raise Http404
        else:
            index = 0
        context['modules'] = modules
        if modules:
            context['module'] = modules[index]
            context['contents'] = modules[index].contents.prefetch_related('item')
            context['previous_module'] = modules[index - 1] if index else None
            context['next_module'] = modules[index + 1] if index + 1 < len(modules) else None
        return context
