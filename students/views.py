from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.generic import CreateView, DetailView, FormView, ListView

from courses.models import Course

from .forms import CourseEnrollForm


class StudentRegistrationView(CreateView):
    template_name = 'students/student/registration.html'
    form_class = UserCreationForm
    success_url = reverse_lazy('student_course_list')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.success_url)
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
        return redirect(reverse('student_course_detail', args=[course.pk]))

    def form_invalid(self, form):
        return redirect('course_list')


class StudentCourseListView(LoginRequiredMixin, ListView):
    model = Course
    template_name = 'students/course/list.html'

    def get_queryset(self):
        return self.request.user.courses_joined.all()


@method_decorator(never_cache, name='dispatch')
class StudentCourseDetailView(LoginRequiredMixin, DetailView):
    model = Course
    template_name = 'students/course/detail.html'

    def get_object(self, queryset=None):
        course = super().get_object(queryset)
        if not course.can_access(self.request.user):
            raise Http404
        return course

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        modules = self.object.modules.all()
        if 'module_id' in self.kwargs:
            context['module'] = get_object_or_404(modules, pk=self.kwargs['module_id'])
        else:
            context['module'] = modules.first()
        return context
