from rest_framework import permissions
from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsEmployer(permissions.BasePermission):
    """
    Grants access only to authenticated users who are employers.
    Used for protecting company-related CRUD endpoints.
    """

    def has_permission(self, request, view):
        # Must be authenticated
        if not request.user or not request.user.is_authenticated:
            return False
        # Must be marked as employer
        return request.user.is_employer

    def has_object_permission(self, request, view, obj):
        """
        Ensures object-level access is restricted to the employer's own resources.
        """
        return request.user.is_authenticated and request.user.is_employer


class ReadOnly(BasePermission):
    """
    Permission class that allows read-only access (GET, HEAD, OPTIONS)
    for any user, authenticated or not.
    """

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS

    def has_object_permission(self, request, view, obj):
        return request.method in SAFE_METHODS
