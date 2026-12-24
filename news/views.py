"""Web views for the news application."""

from django.contrib import messages
from django.contrib.auth import (
    authenticate,
    login,
    logout,
)
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)
from django.views.decorators.http import require_POST

from .forms import (
    ArticleForm,
    LoginForm,
    NewsletterForm,
    PublisherAssignForm,
    PublisherForm,
    RegisterForm,
    SubscribeForm,
)
from .models import Article, Newsletter, Publisher


def _can_edit_article(user, article):
    """Return True if user may edit/delete an article."""
    if user.is_superuser or user.is_editor:
        return True
    if user.is_journalist and article.author_id == user.id:
        return True
    return False


def _can_edit_newsletter(user, newsletter):
    """Return True if user may edit/delete a newsletter."""
    if user.is_superuser or user.is_editor:
        return True
    if user.is_journalist and newsletter.author_id == user.id:
        return True
    return False


def home(request: HttpRequest) -> HttpResponse:
    """Role-aware dashboard with approved articles and newsletters."""
    approved_articles = Article.objects.filter(approved=True).select_related(
        "author", "publisher"
    )
    newsletters = Newsletter.objects.select_related("author").all()

    pending_articles = Article.objects.none()
    my_articles = Article.objects.none()
    my_newsletters = Newsletter.objects.none()

    if request.user.is_authenticated:
        if request.user.is_superuser:
            pending_articles = Article.objects.filter(approved=False).select_related(
                "author", "publisher"
            )
        elif request.user.is_editor:
            pending_articles = Article.objects.filter(
                Q(approved=False)
                & (
                    Q(publisher__in=request.user.editor_publishers.all())
                    | Q(publisher__isnull=True)
                )
            ).select_related("author", "publisher")
        if request.user.is_journalist:
            my_articles = Article.objects.filter(author=request.user).select_related(
                "author", "publisher"
            )
            my_newsletters = Newsletter.objects.filter(
                author=request.user
            ).select_related("author")

    return render(
        request,
        "news/home.html",
        {
            "approved_articles": approved_articles,
            "pending_articles": pending_articles,
            "my_articles": my_articles,
            "my_newsletters": my_newsletters,
            "newsletters": newsletters,
        },
    )


def article_detail(request: HttpRequest, pk: int) -> HttpResponse:
    """Display a single article if approved or user has access."""
    article = get_object_or_404(
        Article.objects.select_related("author", "publisher"),
        pk=pk,
    )
    if not article.approved:
        can_view = False
        if request.user.is_authenticated:
            if request.user.is_editor or request.user.is_superuser:
                can_view = True
            elif request.user.is_journalist and article.author_id == request.user.id:
                can_view = True
        if not can_view:
            raise Http404("Article not found.")
    return render(
        request,
        "news/article_detail.html",
        {
            "article": article,
            "can_edit": request.user.is_authenticated
            and _can_edit_article(request.user, article),
        },
    )


def register_view(request: HttpRequest) -> HttpResponse:
    """Register a new Reader, Editor, or Journalist."""
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(
                request,
                user,
                backend="django.contrib.auth.backends.ModelBackend",
            )
            messages.success(request, "Registered successfully.")
            return redirect("news:home")
    else:
        form = RegisterForm()
    return render(request, "news/register.html", {"form": form})


def login_view(request: HttpRequest) -> HttpResponse:
    """Log in an existing user."""
    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = authenticate(
                request,
                username=form.cleaned_data["username"],
                password=form.cleaned_data["password"],
            )
            if user is not None:
                login(request, user)
                return redirect("news:home")
    else:
        form = LoginForm()
    return render(request, "news/login.html", {"form": form})


@require_POST
def logout_view(request: HttpRequest) -> HttpResponse:
    """POST-only logout."""
    logout(request)
    return redirect("news:login")


@login_required
def create_article(request: HttpRequest) -> HttpResponse:
    """Journalists create articles via the web UI."""
    if not request.user.is_journalist:
        return redirect("news:home")
    if request.method == "POST":
        form = ArticleForm(request.POST, user=request.user)
        form.instance.author = request.user
        if form.is_valid():
            article = form.save(commit=False)
            article.author = request.user
            article.save()
            messages.success(request, "Article created.")
            return redirect("news:home")
    else:
        form = ArticleForm(user=request.user)
    return render(
        request,
        "news/article_form.html",
        {"form": form, "is_edit": False},
    )


@login_required
def edit_article(request: HttpRequest, pk: int) -> HttpResponse:
    """Edit an article (owner journalist or any editor)."""
    article = get_object_or_404(Article, pk=pk)
    if not _can_edit_article(request.user, article):
        messages.error(request, "You cannot edit this article.")
        return redirect("news:home")
    if request.method == "POST":
        form = ArticleForm(request.POST, instance=article, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Article updated.")
            return redirect("news:article_detail", pk=article.pk)
    else:
        form = ArticleForm(instance=article, user=request.user)
    return render(
        request,
        "news/article_form.html",
        {"form": form, "is_edit": True, "article": article},
    )


@login_required
@require_POST
def delete_article(request: HttpRequest, pk: int) -> HttpResponse:
    """Delete an article (owner journalist or any editor)."""
    article = get_object_or_404(Article, pk=pk)
    if not _can_edit_article(request.user, article):
        messages.error(request, "You cannot delete this article.")
        return redirect("news:home")
    article.delete()
    messages.success(request, "Article deleted.")
    return redirect("news:home")


@login_required
@require_POST
def approve_article(request: HttpRequest, pk: int) -> HttpResponse:
    """POST-only approval by editors."""
    if not (request.user.is_editor or request.user.is_superuser):
        return redirect("news:home")
    article = get_object_or_404(Article, pk=pk)
    if article.author_id == request.user.id:
        messages.error(request, "You cannot approve your own article.")
        return redirect("news:home")
    if article.publisher:
        is_their_editor = request.user.editor_publishers.filter(
            pk=article.publisher.pk
        ).exists()
        if not is_their_editor and not request.user.is_superuser:
            messages.error(request, "Not your publisher.")
            return redirect("news:home")
    article.approved = True
    article.save()
    messages.success(request, "Article approved.")
    return redirect("news:home")


@login_required
def create_newsletter(request: HttpRequest) -> HttpResponse:
    """Journalists/Editors create newsletters via the web UI."""
    if not (
        request.user.is_journalist
        or request.user.is_editor
        or request.user.is_superuser
    ):
        return redirect("news:home")
    if request.method == "POST":
        form = NewsletterForm(request.POST)
        if form.is_valid():
            newsletter = form.save(commit=False)
            newsletter.author = request.user
            newsletter.save()
            form.save_m2m()
            messages.success(request, "Newsletter created.")
            return redirect("news:home")
    else:
        form = NewsletterForm()
    return render(
        request,
        "news/newsletter_form.html",
        {"form": form, "is_edit": False},
    )


@login_required
def newsletter_detail(request: HttpRequest, pk: int) -> HttpResponse:
    """Show a newsletter."""
    newsletter = get_object_or_404(
        Newsletter.objects.select_related("author").prefetch_related("articles"),
        pk=pk,
    )
    return render(
        request,
        "news/newsletter_detail.html",
        {
            "newsletter": newsletter,
            "can_edit": request.user.is_authenticated
            and _can_edit_newsletter(request.user, newsletter),
        },
    )


@login_required
def edit_newsletter(request: HttpRequest, pk: int) -> HttpResponse:
    """Edit a newsletter (owner journalist or any editor)."""
    newsletter = get_object_or_404(Newsletter, pk=pk)
    if not _can_edit_newsletter(request.user, newsletter):
        messages.error(request, "You cannot edit this newsletter.")
        return redirect("news:home")
    if request.method == "POST":
        form = NewsletterForm(request.POST, instance=newsletter)
        if form.is_valid():
            form.save()
            messages.success(request, "Newsletter updated.")
            return redirect("news:newsletter_detail", pk=newsletter.pk)
    else:
        form = NewsletterForm(instance=newsletter)
    return render(
        request,
        "news/newsletter_form.html",
        {
            "form": form,
            "is_edit": True,
            "newsletter": newsletter,
        },
    )


@login_required
@require_POST
def delete_newsletter(request: HttpRequest, pk: int) -> HttpResponse:
    """Delete a newsletter (owner journalist or any editor)."""
    newsletter = get_object_or_404(Newsletter, pk=pk)
    if not _can_edit_newsletter(request.user, newsletter):
        messages.error(request, "You cannot delete this newsletter.")
        return redirect("news:home")
    newsletter.delete()
    messages.success(request, "Newsletter deleted.")
    return redirect("news:home")


@login_required
def subscribe_view(request: HttpRequest) -> HttpResponse:
    """Readers subscribe to publishers/journalists."""
    if not request.user.is_reader:
        messages.error(request, "Only readers can manage subscriptions.")
        return redirect("news:home")
    if request.method == "POST":
        form = SubscribeForm(request.POST)
        if form.is_valid():
            request.user.subscribed_publishers.set(form.cleaned_data["publishers"])
            request.user.subscribed_journalists.set(form.cleaned_data["journalists"])
            messages.success(request, "Subscriptions updated.")
            return redirect("news:home")
    else:
        form = SubscribeForm(
            initial={
                "publishers": request.user.subscribed_publishers.all(),
                "journalists": request.user.subscribed_journalists.all(),
            }
        )
    return render(request, "news/subscribe.html", {"form": form})


@login_required
def publisher_list(request: HttpRequest) -> HttpResponse:
    """List publishers (editors only)."""
    if not (request.user.is_editor or request.user.is_superuser):
        messages.error(request, "Only editors can manage publishers.")
        return redirect("news:home")
    publishers = Publisher.objects.all()
    return render(
        request,
        "news/publisher_list.html",
        {"publishers": publishers},
    )


@login_required
def publisher_create(request: HttpRequest) -> HttpResponse:
    """Create a publisher (editors only)."""
    if not (request.user.is_editor or request.user.is_superuser):
        messages.error(request, "Only editors can create publishers.")
        return redirect("news:home")
    if request.method == "POST":
        form = PublisherForm(request.POST)
        if form.is_valid():
            publisher = form.save()
            messages.success(request, "Publisher created.")
            return redirect("news:publisher_manage", pk=publisher.pk)
    else:
        form = PublisherForm()
    return render(
        request,
        "news/publisher_form.html",
        {"form": form},
    )


@login_required
def publisher_manage(request: HttpRequest, pk: int) -> HttpResponse:
    """Assign editors and journalists to a publisher (editors only)."""
    if not (request.user.is_editor or request.user.is_superuser):
        messages.error(request, "Only editors can manage publishers.")
        return redirect("news:home")
    publisher = get_object_or_404(Publisher, pk=pk)
    if request.method == "POST":
        form = PublisherAssignForm(request.POST)
        if form.is_valid():
            publisher.editors.set(form.cleaned_data["editors"])
            publisher.journalists.set(form.cleaned_data["journalists"])
            messages.success(request, "Publisher assignments updated.")
            return redirect("news:publisher_list")
    else:
        form = PublisherAssignForm(
            initial={
                "editors": publisher.editors.all(),
                "journalists": publisher.journalists.all(),
            }
        )
    return render(
        request,
        "news/publisher_manage.html",
        {"publisher": publisher, "form": form},
    )
