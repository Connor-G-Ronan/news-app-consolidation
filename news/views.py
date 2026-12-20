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
    RegisterForm,
    SubscribeForm,
)
from .models import Article, Newsletter


def home(request: HttpRequest) -> HttpResponse:
    """Render home page with approved articles and newsletters."""
    approved_articles = Article.objects.filter(approved=True).select_related(
        "author", "publisher"
    )

    pending_articles = Article.objects.none()
    if request.user.is_authenticated and request.user.is_editor:
        pending_articles = Article.objects.filter(
            Q(approved=False)
            & (
                Q(publisher__in=request.user.editor_publishers.all())
                | Q(publisher__isnull=True)
            )
        ).select_related("author", "publisher")

    newsletters = Newsletter.objects.select_related("author").all()
    return render(
        request,
        "news/home.html",
        {
            "approved_articles": approved_articles,
            "pending_articles": pending_articles,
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
            if request.user.is_editor:
                can_view = True
            elif request.user.is_journalist and article.author_id == request.user.id:
                can_view = True
        if not can_view:
            raise Http404("Article not found.")
    return render(request, "news/article_detail.html", {"article": article})


def register_view(request: HttpRequest) -> HttpResponse:
    """Register a new Reader or Journalist."""
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Registered successfully. Please log in.")
            return redirect("news:login")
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
    return render(request, "news/article_form.html", {"form": form})


@login_required
def create_newsletter(request: HttpRequest) -> HttpResponse:
    """Journalists/Editors create newsletters via the web UI."""
    if not (request.user.is_journalist or request.user.is_editor):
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
    return render(request, "news/newsletter_form.html", {"form": form})


@login_required
@require_POST
def approve_article(request: HttpRequest, pk: int) -> HttpResponse:
    """POST-only approval by editors."""
    if not request.user.is_editor:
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
                "publishers": (request.user.subscribed_publishers.all()),
                "journalists": (request.user.subscribed_journalists.all()),
            }
        )
    return render(request, "news/subscribe.html", {"form": form})
