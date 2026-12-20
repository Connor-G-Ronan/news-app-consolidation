"""Custom DRF permission classes for the news application."""

from rest_framework.permissions import BasePermission


class IsJournalist(BasePermission):
    """Allow only users with the Journalist role/group."""

    def has_permission(self, request, view):
        """Return True if the user is a journalist."""
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_journalist
        )


class IsEditor(BasePermission):
    """Allow only users with the Editor role/group."""

    def has_permission(self, request, view):
        """Return True if the user is an editor."""
        return bool(
            request.user and request.user.is_authenticated and request.user.is_editor
        )


class IsReader(BasePermission):
    """Allow only users with the Reader role/group."""

    def has_permission(self, request, view):
        """Return True if the user is a reader."""
        return bool(
            request.user and request.user.is_authenticated and request.user.is_reader
        )


class IsJournalistOrEditor(BasePermission):
    """Allow only journalists or editors."""

    def has_permission(self, request, view):
        """Return True if user is journalist or editor."""
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_journalist or request.user.is_editor)
        )


class IsOwnerOrEditor(BasePermission):
    """Allow journalists who own the object or authorised editors."""

    def has_object_permission(self, request, view, obj):
        """Check ownership or editor-publisher relationship."""
        user = request.user
        if user.is_superuser:
            return True
        if user.is_editor:
            if obj.publisher:
                return obj.publisher in user.editor_publishers.all()
            return True
        if user.is_journalist:
            return obj.author_id == user.id
        return False


class IsNewsletterOwnerOrEditor(BasePermission):
    """Allow journalist owner or any editor."""

    def has_object_permission(self, request, view, obj):
        """Check ownership or editor role."""
        user = request.user
        if user.is_superuser:
            return True
        if user.is_editor:
            return True
        if user.is_journalist:
            return obj.author_id == user.id
        return False
