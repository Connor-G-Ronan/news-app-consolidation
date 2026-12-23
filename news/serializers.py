"""DRF serializers for the news application."""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import (
    Article,
    CustomUser,
    Newsletter,
    Publisher,
    ROLE_EDITOR,
    ROLE_JOURNALIST,
    ROLE_READER,
)


class PublisherSerializer(serializers.ModelSerializer):
    """Serializer for Publisher."""

    class Meta:
        """Metadata for PublisherSerializer."""

        model = Publisher
        fields = ["id", "name", "description"]


class UserSerializer(serializers.ModelSerializer):
    """Serializer for CustomUser."""

    class Meta:
        """Metadata for UserSerializer."""

        model = CustomUser
        fields = [
            "id",
            "username",
            "email",
            "role",
            "subscribed_publishers",
            "subscribed_journalists",
        ]
        read_only_fields = ["role"]


class RegisterSerializer(serializers.ModelSerializer):
    """Registration serializer for Reader, Editor, or Journalist."""

    password = serializers.CharField(write_only=True)

    class Meta:
        """Metadata for RegisterSerializer."""

        model = CustomUser
        fields = ["username", "email", "password", "role"]
        extra_kwargs = {"role": {"required": False}}

    def validate_role(self, value):
        """Allow Reader, Editor, or Journalist roles."""
        if value in (ROLE_READER, ROLE_EDITOR, ROLE_JOURNALIST, None, ""):
            return value or ROLE_READER
        raise serializers.ValidationError("Invalid role.")

    def validate_email(self, value):
        """Ensure email is unique case-insensitively."""
        email = value.strip().lower()
        if CustomUser.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                "A user with this email address already exists."
            )
        return email

    def validate_password(self, value):
        """Run Django password validators."""
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return value

    def create(self, validated_data):
        """Create user with hashed password and role group."""
        role = validated_data.pop("role", ROLE_READER) or ROLE_READER
        return CustomUser.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email", ""),
            password=validated_data["password"],
            role=role,
        )


class NewsletterSerializer(serializers.ModelSerializer):
    """Serializer for Newsletter including articles M2M."""

    class Meta:
        """Metadata for NewsletterSerializer."""

        model = Newsletter
        fields = [
            "id",
            "title",
            "description",
            "created_at",
            "author",
            "articles",
        ]
        read_only_fields = ["author", "created_at"]


class ArticleSerializer(serializers.ModelSerializer):
    """Serializer for Article with security validations."""

    class Meta:
        """Metadata for ArticleSerializer."""

        model = Article
        fields = [
            "id",
            "title",
            "content",
            "author",
            "publisher",
            "created_at",
            "approved",
        ]
        read_only_fields = ["approved", "author", "created_at"]

    def validate(self, attrs):
        """Validate publisher relationship and article association."""
        request = self.context.get("request")
        publisher = attrs.get(
            "publisher",
            getattr(self.instance, "publisher", None),
        )
        author = getattr(self.instance, "author", None)

        if request and request.user.is_journalist and not self.instance:
            author = request.user

        if not author and not publisher:
            raise serializers.ValidationError(
                "An article must have an author or a publisher."
            )

        if publisher and request and request.user.is_journalist:
            allowed = request.user.journalist_publishers.all()
            if not allowed.filter(pk=publisher.pk).exists():
                raise serializers.ValidationError(
                    {"publisher": "Invalid publisher relationship."}
                )

        return attrs
