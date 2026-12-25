import json

from django.apps import apps
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, F, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils.cache import get_conditional_response
from django.utils.http import http_date
from django.utils.translation import gettext as _
from django.views.generic import DetailView, TemplateView
from django.views.generic.base import TemplateResponseMixin, View
from django.views.generic.edit import CreateView, DeleteView, UpdateView
from django.views.generic.list import ListView

from community.models import Review
from students.forms import CourseEnrollForm

from .caching import cached_catalogue
from .forms import CourseForm, ModuleFormSet, item_form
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
    form_class = CourseForm
    success_url = reverse_lazy('manage_course_list')


class ManageCourseListView(OwnerCourseMixin, ListView):
    permission_required = 'courses.view_course'
    template_name = 'courses/manage/course/list.html'

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .select_related('subject')
            .prefetch_related('modules')
            .annotate(total_students=Count('students'))
        )


class CourseCreateView(OwnerCourseMixin, OwnerEditMixin, CreateView):
    permission_required = 'courses.add_course'

    def get_success_url(self):
        return reverse('course_module_update', args=[self.object.pk])


class CourseUpdateView(OwnerCourseMixin, OwnerEditMixin, UpdateView):
    permission_required = 'courses.change_course'

    def form_valid(self, form):
        messages.success(self.request, _('Course details saved.'))
        return super().form_valid(form)


class CourseDeleteView(OwnerMixin, InstructorMixin, DeleteView):
    model = Course
    permission_required = 'courses.delete_course'
    template_name = 'courses/manage/course/delete.html'
    success_url = reverse_lazy('manage_course_list')

    def form_valid(self, form):
        messages.success(self.request, _('Course deleted.'))
        return super().form_valid(form)


class CoursePublishView(InstructorMixin, View):
    """Show a course in the catalogue, or take it out again."""

    def post(self, request, *args, **kwargs):
        course = get_object_or_404(Course, pk=kwargs['pk'], owner=request.user)
        publish = request.POST.get('publish') == '1'
        if publish and not Content.objects.filter(module__course=course).exists():
            messages.error(request, _('Add at least one lesson before you publish.'))
        else:
            course.status = Course.Status.PUBLISHED if publish else Course.Status.DRAFT
            course.save(update_fields=['status'])
            if publish:
                messages.success(request, _('Published. Students can find the course now.'))
            else:
                messages.success(
                    request, _('Back to draft. Only students who already joined can open it.')
                )
        module = course.modules.first()
        if module:
            return redirect('module_content_list', module.pk)
        return redirect('manage_course_list')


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
            messages.success(request, _('Modules saved.'))
            module = course.modules.first()
            if module:
                return redirect('module_content_list', module.pk)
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
        return item_form(self.model)(*args, instance=self.obj)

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
        messages.success(request, _('Lesson saved.'))
        return redirect('module_content_list', self.module.id)


class ContentDeleteView(InstructorMixin, View):
    def post(self, request, *args, **kwargs):
        content = get_object_or_404(Content, pk=kwargs['id'], module__course__owner=request.user)
        module_id = content.module_id
        content.delete()
        messages.success(request, _('Lesson deleted.'))
        return redirect('module_content_list', module_id)


class ModuleContentListView(InstructorMixin, TemplateResponseMixin, View):
    template_name = 'courses/manage/content/content_list.html'

    def get(self, request, *args, **kwargs):
        module = get_object_or_404(
            Module.objects.select_related('course'),
            pk=kwargs['module_id'],
            course__owner=request.user,
        )
        return self.render_to_response(
            {
                'module': module,
                'course': module.course,
                'modules': module.course.modules.all(),
                'contents': module.contents.prefetch_related('item'),
                'quizzes': module.quizzes.annotate(total_questions=Count('questions')),
            }
        )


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


def serve_upload(request, item):
    try:
        modified = item.file.storage.get_modified_time(item.file.name)
        upload = item.file.open('rb')
    except FileNotFoundError:
        raise Http404 from None
    response = FileResponse(upload, as_attachment=item._meta.model_name == 'file')
    response['X-Content-Type-Options'] = 'nosniff'
    response['Cache-Control'] = 'private, max-age=300'
    response['Last-Modified'] = http_date(modified.timestamp())
    # After five minutes the browser asks again, and only downloads what changed.
    return get_conditional_response(
        request, last_modified=int(modified.timestamp()), response=response
    )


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
        return serve_upload(request, item)


def published_courses():
    """Annotation: how many published courses a subject has."""
    return Count('courses', filter=Q(courses__status=Course.Status.PUBLISHED))


def per_course(model, value):
    """An aggregate over the rows of one course.

    A subquery, because joining modules, reviews and students in one query
    multiplies their rows.
    """
    rows = model.objects.filter(course=OuterRef('pk')).order_by().values('course')
    return Subquery(rows.annotate(result=value).values('result'))


def catalogue():
    return (
        Course.objects.published()
        .select_related('subject', 'owner')
        .annotate(
            total_modules=Coalesce(per_course(Module, Count('pk')), 0),
            rating=per_course(Review, Avg('rating')),
            total_reviews=Coalesce(per_course(Review, Count('pk')), 0),
        )
    )


def all_subjects():
    return cached_catalogue(
        'subjects', lambda: list(Subject.objects.annotate(total_courses=published_courses()))
    )


class HomeView(TemplateView):
    template_name = 'home.html'

    def get_context_data(self, **kwargs):
        courses = cached_catalogue('newest', lambda: list(catalogue()[:8]))
        return super().get_context_data(
            courses=courses,
            subjects=[subject for subject in all_subjects() if subject.total_courses],
            can_teach=settings.INSTRUCTOR_SELF_SIGNUP,
            **kwargs,
        )


class CourseListView(TemplateResponseMixin, View):
    """The catalogue: by subject, by search words, newest or most popular first."""

    template_name = 'courses/course/list.html'
    page_size = 12
    orders = {
        'newest': ('-created', '-pk'),
        # Enrolments do not refresh the cache, so this may lag a few minutes.
        'popular': ('-total_students', '-created', '-pk'),
        'rated': (F('rating').desc(nulls_last=True), '-total_reviews', '-pk'),
    }

    def get_courses(self, subject, words, order):
        courses = catalogue()
        if subject:
            courses = courses.filter(subject=subject)
        for word in words:
            courses = courses.filter(
                Q(title__icontains=word)
                | Q(overview__icontains=word)
                | Q(subject__title__icontains=word)
                | Q(owner__first_name__icontains=word)
                | Q(owner__last_name__icontains=word)
                | Q(pk__in=Module.objects.filter(title__icontains=word).values('course'))
            )
        if order == 'popular':
            courses = courses.annotate(
                total_students=Coalesce(per_course(Course.students.through, Count('pk')), 0)
            )
        return courses.order_by(*self.orders[order])

    def get(self, request, *args, **kwargs):
        subjects = all_subjects()
        slug = kwargs.get('subject') or request.GET.get('subject')
        subject = get_object_or_404(Subject, slug=slug) if slug else None
        query = request.GET.get('q', '').strip()[:100]
        order = request.GET.get('order')
        if order not in self.orders:
            order = 'newest'

        if query:
            courses = self.get_courses(subject, query.split()[:8], order)
        else:
            # Only fixed combinations are cached, never free text.
            courses = cached_catalogue(
                f'courses:{subject.pk if subject else "all"}:{order}',
                lambda: list(self.get_courses(subject, [], order)),
            )
        page = Paginator(courses, self.page_size).get_page(request.GET.get('page'))
        return self.render_to_response(
            {
                'subjects': subjects,
                'subject': subject,
                'courses': page.object_list,
                'page_obj': page,
                'query': query,
                'order': order,
            }
        )


class CourseDetailView(DetailView):
    template_name = 'courses/course/detail.html'
    context_object_name = 'course'

    def get_queryset(self):
        return Course.objects.visible_to(self.request.user).select_related('subject', 'owner')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['enroll_form'] = CourseEnrollForm(initial={'course': self.object})
        context['modules'] = self.object.modules.all()
        user = self.request.user
        context['can_access'] = self.object.can_access(user)
        context['enrolled'] = (
            user.is_authenticated and self.object.students.filter(pk=user.pk).exists()
        )
        return context
