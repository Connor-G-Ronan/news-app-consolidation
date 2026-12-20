"""Database models for the news application."""

from django.contrib.auth.models import (
    AbstractUser,
    Group,
    Permission,
    UserManager as DjangoUserManager,
)
from django.core.exceptions import ValidationError
from django.db import models

ROLE_READER = "Reader"
ROLE_EDITOR = "Editor"
ROLE_JOURNALIST = "Journalist"

ROLE_CHOICES = [
    (ROLE_READER, "Reader"),
    (ROLE_EDITOR, "Editor"),
    (ROLE_JOURNALIST, "Journalist"),
]

ROLE_PERMISSIONS = {
    ROLE_READER: [
        "view_article",
        "view_newsletter",
    ],
    ROLE_EDITOR: [
        "view_article",
        "change_article",
        "delete_article",
        "view_newsletter",
        "change_newsletter",
        "delete_newsletter",
    ],
    ROLE_JOURNALIST: [
        "add_article",
        "view_article",
        "change_article",
        "delete_article",
        "add_newsletter",
        "view_newsletter",
        "change_newsletter",
        "delete_newsletter",
    ],
}


def _attach_role_permissions(group, role):
    """Attach ROLE_PERMISSIONS to the group if not attached."""
    for codename in ROLE_PERMISSIONS.get(role, []):
        perm = Permission.objects.filter(
            codename=codename,
            content_type__app_label="news",
        ).first()
        if perm and not group.permissions.filter(pk=perm.pk).exists():
            group.permissions.add(perm)


class Publisher(models.Model):
    """Model representing a news publisher."""

    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)
    editors = models.ManyToManyField(
        "news.CustomUser",
        related_name="editor_publishers",
        blank=True,
    )
    journalists = models.ManyToManyField(
        "news.CustomUser",
        related_name="journalist_publishers",
        blank=True,
    )

    class Meta:
        """Metadata for Publisher."""

        ordering = ["name"]

    def __str__(self) -> str:
        """Return publisher name."""
        return self.name


class CustomUserManager(DjangoUserManager):
    """Manager that automatically assigns role-based groups."""

    def _assign_group(self, user, role):
        """Create/get group, attach permissions, and add user."""
        if role not in dict(ROLE_CHOICES):
            role = ROLE_READER
        group, _ = Group.objects.get_or_create(name=role)
        _attach_role_permissions(group, role)
        user.groups.set([group])
        if role == ROLE_JOURNALIST:
            user.subscribed_publishers.clear()
            user.subscribed_journalists.clear()
        return user

    def create_user(self, username, email=None, password=None, **extra):
        """Create user, hash password, assign role group."""
        role = extra.pop("role", ROLE_READER)
        user = super().create_user(
            username=username,
            email=email,
            password=password,
            role=role,
            **extra,
        )
        return self._assign_group(user, role)

    def create_superuser(self, username, email=None, password=None, **extra):
        """Create superuser and assign Editor group."""
        extra.setdefault("role", ROLE_EDITOR)
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        user = super().create_superuser(
            username=username,
            email=email,
            password=password,
            **extra,
        )
        return self._assign_group(user, user.role)


class CustomUser(AbstractUser):
    """Custom user model with roles and subscription fields."""

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default=ROLE_READER,
    )
    subscribed_publishers = models.ManyToManyField(
        Publisher,
        related_name="subscribers",
        blank=True,
    )
    subscribed_journalists = models.ManyToManyField(
        "self",
        symmetrical=False,
        related_name="journalist_subscribers",
        blank=True,
    )

    objects = CustomUserManager()

    class Meta:
        """Metadata for CustomUser."""

        ordering = ["username"]

    def save(self, *args, **kwargs):
        """Ensure role group is assigned and permissions attached."""
        super().save(*args, **kwargs)
        if self.role in dict(ROLE_CHOICES):
            group, _ = Group.objects.get_or_create(name=self.role)
            _attach_role_permissions(group, self.role)
            if not self.groups.filter(pk=group.pk).exists():
                self.groups.add(group)
            if self.role == ROLE_JOURNALIST:
                self.subscribed_publishers.clear()
                self.subscribed_journalists.clear()

    def __str__(self) -> str:
        """Return username."""
        return self.username

    @property
    def is_reader(self) -> bool:
        """Return True if user has Reader role/group."""
        return self.role == ROLE_READER or self.groups.filter(name=ROLE_READER).exists()

    @property
    def is_editor(self) -> bool:
        """Return True if user has Editor role/group."""
        return self.role == ROLE_EDITOR or self.groups.filter(name=ROLE_EDITOR).exists()

    @property
    def is_journalist(self) -> bool:
        """Return True if user has Journalist role/group."""
        return (
            self.role == ROLE_JOURNALIST
            or self.groups.filter(name=ROLE_JOURNALIST).exists()
        )


class Article(models.Model):
    """Model representing a news article."""

    title = models.CharField(max_length=200)
    content = models.TextField()
    author = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="articles",
        null=True,
        blank=True,
    )
    publisher = models.ForeignKey(
        Publisher,
        on_delete=models.CASCADE,
        related_name="articles",
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    approved = models.BooleanField(default=False)
    notified = models.BooleanField(default=False)

    class Meta:
        """Metadata for Article."""

        ordering = ["-created_at"]

    def clean(self):
        """Ensure article has an author or a publisher."""
        if not self.author and not self.publisher:
            raise ValidationError("An article must have an author or publisher.")

    def __str__(self) -> str:
        """Return article title."""
        return self.title


class Newsletter(models.Model):
    """Model representing a curated newsletter."""

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    author = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="newsletters",
    )
    articles = models.ManyToManyField(
        Article,
        related_name="newsletters",
        blank=True,
    )

    class Meta:
        """Metadata for Newsletter."""

        ordering = ["-created_at"]

    def __str__(self) -> str:
        """Return newsletter title."""
        return self.title


class ApprovedArticleLog(models.Model):
    """Log of approved articles posted to internal API."""

    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name="approval_logs",
    )
    title = models.CharField(max_length=200)
    author_username = models.CharField(max_length=150, blank=True)
    publisher_name = models.CharField(max_length=150, blank=True)
    logged_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Metadata for ApprovedArticleLog."""

        ordering = ["-logged_at"]

    def __str__(self) -> str:
        """Return log summary."""
        return f"Log: {self.title}"
