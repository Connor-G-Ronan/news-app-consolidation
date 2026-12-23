"""Web forms for the news application."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .models import (
    Article,
    CustomUser,
    Newsletter,
    Publisher,
    ROLE_EDITOR,
    ROLE_JOURNALIST,
    ROLE_READER,
)


class RegisterForm(forms.Form):
    """Registration form for Reader, Editor, or Journalist."""

    username = forms.CharField(max_length=150)
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)
    role = forms.ChoiceField(
        choices=[
            (ROLE_READER, "Reader"),
            (ROLE_EDITOR, "Editor"),
            (ROLE_JOURNALIST, "Journalist"),
        ]
    )

    def clean_username(self):
        """Ensure username is unique."""
        username = self.cleaned_data["username"]
        if CustomUser.objects.filter(username=username).exists():
            raise ValidationError("Username already exists.")
        return username

    def clean_email(self):
        """Ensure email is unique."""
        email = self.cleaned_data["email"].strip().lower()
        if CustomUser.objects.filter(email__iexact=email).exists():
            raise ValidationError("A user with this email address already exists.")
        return email

    def clean_password(self):
        """Run Django password validators."""
        password = self.cleaned_data["password"]
        validate_password(password)
        return password

    def save(self):
        """Create user with hashed password and role group."""
        return CustomUser.objects.create_user(
            username=self.cleaned_data["username"],
            email=self.cleaned_data["email"],
            password=self.cleaned_data["password"],
            role=self.cleaned_data["role"],
        )


class LoginForm(AuthenticationForm):
    """Login form."""


class ArticleForm(forms.ModelForm):
    """Form to create or edit an article."""

    class Meta:
        """Metadata for ArticleForm."""

        model = Article
        fields = ["title", "content", "publisher"]

    def __init__(self, *args, user=None, **kwargs):
        """Restrict publisher choices to journalist publishers."""
        super().__init__(*args, **kwargs)
        if user is not None and user.is_authenticated and user.is_journalist:
            self.fields["publisher"].queryset = user.journalist_publishers.all()
        self.fields["publisher"].required = False


class NewsletterForm(forms.ModelForm):
    """Form to create or edit a newsletter."""

    class Meta:
        """Metadata for NewsletterForm."""

        model = Newsletter
        fields = ["title", "description", "articles"]

    def __init__(self, *args, **kwargs):
        """Restrict articles to approved ones only."""
        super().__init__(*args, **kwargs)
        self.fields["articles"].queryset = Article.objects.filter(approved=True)


class SubscribeForm(forms.Form):
    """Reader subscriptions to publishers and journalists."""

    publishers = forms.ModelMultipleChoiceField(
        queryset=Publisher.objects.all(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )
    journalists = forms.ModelMultipleChoiceField(
        queryset=CustomUser.objects.filter(role=ROLE_JOURNALIST),
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )
