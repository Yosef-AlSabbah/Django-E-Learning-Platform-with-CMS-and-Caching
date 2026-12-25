import json

from django.apps import apps
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db import transaction
from django.db.models import Count
from django.forms import modelform_factory
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import DetailView
from django.views.generic.base import TemplateResponseMixin, View
from django.views.generic.edit import CreateView, DeleteView, UpdateView
from django.views.generic.list import ListView

from students.forms import CourseEnrollForm

from .caching import cached_catalogue
from .forms import ModuleFormSet
from .models import Content, Course, Module, Subject

ITEM_MODELS = ('text', 'video', 'image', 'file')


def get_item_model(model_name):
    if model_name not in ITEM_MODELS:
        raise Http404
    return apps.get_model('courses', model_name)


class InstructorMixin(LoginRequiredMixin, PermissionRequiredMixin):
    """Send visitors to sign in; refuse users without the course permission."""

    permission_required = 'courses.change_course'


class OwnerMixin:
    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(owner=self.request.user)


class OwnerEditMixin:
    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class OwnerCourseMixin(InstructorMixin, OwnerMixin):
    template_name = 'courses/manage/course/form.html'
    model = Course
    fields = ['subject', 'title', 'slug', 'overview']
    success_url = reverse_lazy('manage_course_list')


class ManageCourseListView(OwnerCourseMixin, ListView):
    permission_required = 'courses.view_course'
    template_name = 'courses/manage/course/list.html'


class CourseCreateView(OwnerCourseMixin, OwnerEditMixin, CreateView):
    permission_required = 'courses.add_course'


class CourseUpdateView(OwnerCourseMixin, OwnerEditMixin, UpdateView):
    permission_required = 'courses.change_course'


class CourseDeleteView(OwnerCourseMixin, DeleteView):
    permission_required = 'courses.delete_course'
    template_name = 'courses/manage/course/delete.html'
    fields = None


class CourseModuleUpdateView(InstructorMixin, TemplateResponseMixin, View):
    template_name = 'courses/manage/module/formset.html'

    def get_course(self):
        return get_object_or_404(Course, pk=self.kwargs['pk'], owner=self.request.user)

    def get(self, request, *args, **kwargs):
        course = self.get_course()
        return self.render_to_response(
            {
                'formset': ModuleFormSet(instance=course),
                'course': course,
            }
        )

    def post(self, request, *args, **kwargs):
        course = self.get_course()
        formset = ModuleFormSet(instance=course, data=request.POST)
        if formset.is_valid():
            formset.save()
            return redirect('manage_course_list')
        return self.render_to_response({'formset': formset, 'course': course})


class ContentCreateUpdateView(InstructorMixin, TemplateResponseMixin, View):
    """Create an item inside a module, or edit one that is already there."""

    template_name = 'courses/manage/content/form.html'

    def load(self):
        self.module = get_object_or_404(
            Module,
            pk=self.kwargs['module_id'],
            course__owner=self.request.user,
        )
        self.model = get_item_model(self.kwargs['model_name'])
        self.obj = None
        if 'id' in self.kwargs:
            content = get_object_or_404(
                self.module.contents,
                content_type__app_label='courses',
                content_type__model=self.kwargs['model_name'],
                object_id=self.kwargs['id'],
            )
            self.obj = get_object_or_404(self.model, pk=content.object_id)

    def get_form(self, *args):
        form_class = modelform_factory(self.model, exclude=['owner', 'created', 'updated'])
        return form_class(*args, instance=self.obj)

    def render_form(self, form):
        return self.render_to_response(
            {
                'form': form,
                'object': self.obj,
                'module': self.module,
            }
        )

    def get(self, request, *args, **kwargs):
        self.load()
        return self.render_form(self.get_form())

    def post(self, request, *args, **kwargs):
        self.load()
        old_file = getattr(self.obj, 'file', None)
        old_name = old_file.name if old_file else None
        form = self.get_form(request.POST, request.FILES)
        if not form.is_valid():
            return self.render_form(form)
        with transaction.atomic():
            item = form.save(commit=False)
            if self.obj is None:
                item.owner = request.user
            item.save()
            if self.obj is None:
                Content.objects.create(module=self.module, item=item)
        if old_name and item.file.name != old_name:
            item.file.storage.delete(old_name)
        return redirect('module_content_list', self.module.id)


class ContentDeleteView(InstructorMixin, View):
    def post(self, request, *args, **kwargs):
        content = get_object_or_404(Content, pk=kwargs['id'], module__course__owner=request.user)
        module_id = content.module_id
        content.delete()
        return redirect('module_content_list', module_id)


class ModuleContentListView(InstructorMixin, TemplateResponseMixin, View):
    template_name = 'courses/manage/content/content_list.html'

    def get(self, request, *args, **kwargs):
        module = get_object_or_404(Module, pk=kwargs['module_id'], course__owner=request.user)
        return self.render_to_response({'module': module})


class OrderView(InstructorMixin, View):
    """Save a new order sent as JSON: ``{"<id>": <position>, ...}``."""

    raise_exception = True

    def get_queryset(self):
        raise NotImplementedError

    def post(self, request, *args, **kwargs):
        try:
            positions = {int(pk): order for pk, order in json.loads(request.body).items()}
        except (ValueError, AttributeError):
            return JsonResponse({'saved': 'NO'}, status=400)
        if not positions or not all(
            type(order) is int and 0 <= order < 2**31 for order in positions.values()
        ):
            return JsonResponse({'saved': 'NO'}, status=400)

        with transaction.atomic():
            objects = list(self.get_queryset().filter(pk__in=positions))
            if len(objects) != len(positions):
                return JsonResponse({'saved': 'NO'}, status=404)
            for obj in objects:
                obj.order = positions[obj.pk]
                obj.save(update_fields=['order'])
        return JsonResponse({'saved': 'OK'})


class ModuleOrderView(OrderView):
    def get_queryset(self):
        return Module.objects.filter(course__owner=self.request.user)


class ContentOrderView(OrderView):
    def get_queryset(self):
        return Content.objects.filter(module__course__owner=self.request.user)


class ItemFileView(LoginRequiredMixin, View):
    """Serve an uploaded file to people who may open a course that uses it."""

    def get(self, request, *args, **kwargs):
        if kwargs['model_name'] not in ('image', 'file'):
            raise Http404
        item = get_object_or_404(get_item_model(kwargs['model_name']), pk=kwargs['id'])
        courses = Course.objects.filter(
            modules__contents__content_type__app_label='courses',
            modules__contents__content_type__model=kwargs['model_name'],
            modules__contents__object_id=item.pk,
        ).distinct()
        if item.owner_id != request.user.pk and not any(
            course.can_access(request.user) for course in courses
        ):
            raise Http404
        try:
            upload = item.file.open('rb')
        except FileNotFoundError:
            raise Http404 from None
        response = FileResponse(upload, as_attachment=kwargs['model_name'] == 'file')
        response['X-Content-Type-Options'] = 'nosniff'
        response['Cache-Control'] = 'private, max-age=300'
        return response


class CourseListView(TemplateResponseMixin, View):
    model = Course
    template_name = 'courses/course/list.html'

    def get(self, request, *args, **kwargs):
        subjects = cached_catalogue(
            'subjects',
            lambda: list(Subject.objects.annotate(total_courses=Count('courses'))),
        )
        slug = kwargs.get('subject') or request.GET.get('subject')
        subject = get_object_or_404(Subject, slug=slug) if slug else None

        def build():
            courses = Course.objects.select_related('subject', 'owner').annotate(
                total_modules=Count('modules')
            )
            return list(courses.filter(subject=subject) if subject else courses)

        return self.render_to_response(
            {
                'subjects': subjects,
                'subject': subject,
                'courses': cached_catalogue(f'courses:{subject.pk if subject else "all"}', build),
            }
        )


class CourseDetailView(DetailView):
    template_name = 'courses/course/detail.html'
    context_object_name = 'course'
    queryset = Course.objects.select_related('subject', 'owner')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['enroll_form'] = CourseEnrollForm(initial={'course': self.object})
        context['can_access'] = self.object.can_access(self.request.user)
        return context
