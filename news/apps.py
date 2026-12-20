"""App configuration for the news application."""

from django.apps import AppConfig


class NewsConfig(AppConfig):
    """Configuration for the news app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "news"

    def ready(self):
        """Import signals when Django starts."""
        from . import signals  # noqa: F401
