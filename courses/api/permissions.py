from rest_framework.permissions import BasePermission


class IsEnrolled(BasePermission):
    """
    Custom permission to check if the user is enrolled in the course (or runs it).
    """

    def has_object_permission(self, request, view, obj):
        return obj.can_access(request.user)
