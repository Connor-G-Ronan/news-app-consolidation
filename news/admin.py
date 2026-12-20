"""Admin configuration for the news application."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import (
    ApprovedArticleLog,
    Article,
    CustomUser,
    Newsletter,
    Publisher,
)


@admin.register(CustomUser)
class CustomUserAdmin(BaseUserAdmin):
    """Admin configuration preserving Django password hashing."""

    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "News Role & Subscriptions",
            {
                "fields": (
                    "role",
                    "subscribed_publishers",
                    "subscribed_journalists",
                )
            },
        ),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        (
            "News Role",
            {"fields": ("role", "email")},
        ),
    )
    list_display = ("username", "email", "role", "is_staff")
    list_filter = ("role", "is_staff", "is_superuser")

    def save_model(self, request, obj, form, change):
        """Preserve password handling and assign role group."""
        super().save_model(request, obj, form, change)
        if obj.role:
            obj.groups.clear()
            obj.save()


@admin.register(Publisher)
class PublisherAdmin(admin.ModelAdmin):
    """Admin configuration for Publisher."""

    list_display = ("name",)
    search_fields = ("name",)
    filter_horizontal = ("editors", "journalists")


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    """Admin configuration for Article."""

    list_display = (
        "title",
        "author",
        "publisher",
        "approved",
        "created_at",
    )
    list_filter = ("approved", "publisher")
    search_fields = ("title", "content")


@admin.register(Newsletter)
class NewsletterAdmin(admin.ModelAdmin):
    """Admin configuration for Newsletter."""

    list_display = ("title", "author", "created_at")
    search_fields = ("title",)
    filter_horizontal = ("articles",)


@admin.register(ApprovedArticleLog)
class ApprovedArticleLogAdmin(admin.ModelAdmin):
    """Admin configuration for ApprovedArticleLog."""

    list_display = (
        "title",
        "author_username",
        "publisher_name",
        "logged_at",
    )
