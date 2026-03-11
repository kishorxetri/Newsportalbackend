from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdminUser(BasePermission):
    """Allow access only to admin users."""

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.is_admin_user
        )


class IsJournalistOrReadOnly(BasePermission):
    """
    Allow write access to Journalists and Admins.
    Read-only access for everyone else.
    """

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return (
            request.user
            and request.user.is_authenticated
            and (request.user.is_journalist or request.user.is_admin_user)
        )


class IsOwnerOrReadOnly(BasePermission):
    """
    Object-level permission: only the owner (author) can edit/delete.
    Admins can also edit/delete.
    """

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        # 'author' for Article, 'user' for Comment
        owner = getattr(obj, 'author', None) or getattr(obj, 'user', None)
        return owner == request.user or request.user.is_admin_user
