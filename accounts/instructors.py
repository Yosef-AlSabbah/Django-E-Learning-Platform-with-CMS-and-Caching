"""Who may teach: members of the "Instructors" group."""

from django.apps import apps as installed_apps
from django.contrib.auth.management import create_permissions

GROUP = 'Instructors'


def create_instructor_group(using, **kwargs):
    """Runs after every migration. An existing group is left as the site set it up."""
    from django.contrib.auth.models import Group, Permission

    group, created = Group.objects.using(using).get_or_create(name=GROUP)
    if not created:
        return
    create_permissions(installed_apps.get_app_config('courses'), verbosity=0, using=using)
    group.permissions.set(
        Permission.objects.using(using).filter(
            content_type__app_label='courses', content_type__model='course'
        )
    )


def make_instructor(user):
    from django.contrib.auth.models import Group

    user.groups.add(Group.objects.get_or_create(name=GROUP)[0])
