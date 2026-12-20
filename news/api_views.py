"""RESTful API views for the news application."""

from django.contrib.auth import authenticate
from django.db.models import Q
from rest_framework import generics, status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    Article,
    CustomUser,
    Newsletter,
    Publisher,
)
from .permissions import (
    IsEditor,
    IsJournalist,
    IsJournalistOrEditor,
    IsNewsletterOwnerOrEditor,
    IsOwnerOrEditor,
)
from .serializers import (
    ArticleSerializer,
    NewsletterSerializer,
    PublisherSerializer,
    RegisterSerializer,
    UserSerializer,
)


class RegisterAPIView(generics.CreateAPIView):
    """Register a new Reader or Journalist."""

    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class LoginAPIView(APIView):
    """Authenticate credentials and return a DRF token."""

    permission_classes = [AllowAny]

    def post(self, request):
        """Validate username/password and return token."""
        username = request.data.get("username")
        password = request.data.get("password")
        user = authenticate(request, username=username, password=password)
        if not user:
            return Response(
                {"detail": "Invalid credentials."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        token, _ = Token.objects.get_or_create(user=user)
        return Response({"token": token.key, "role": user.role})


class LogoutAPIView(APIView):
    """POST-only logout that deletes the user's token."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Delete token for authenticated user."""
        Token.objects.filter(user=request.user).delete()
        return Response({"detail": "Logged out."})


class ArticleListCreateView(generics.ListCreateAPIView):
    """List articles and allow journalists to create articles."""

    serializer_class = ArticleSerializer

    def get_queryset(self):
        """Filter queryset by role and approval status."""
        user = self.request.user
        qs = Article.objects.select_related("author", "publisher").prefetch_related(
            "newsletters"
        )
        if not user.is_authenticated:
            return Article.objects.none()
        if user.is_editor:
            return qs.filter(
                Q(approved=True)
                | Q(publisher__in=user.editor_publishers.all())
                | Q(author=user)
                | Q(publisher__isnull=True, approved=False)
            ).distinct()
        if user.is_journalist:
            return qs.filter(Q(approved=True) | Q(author=user)).distinct()
        return qs.filter(approved=True)

    def get_permissions(self):
        """Only journalists can POST."""
        if self.request.method == "POST":
            return [IsJournalist()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        """Set logged-in journalist as article author."""
        serializer.save(author=self.request.user)


class SubscribedArticleListView(generics.ListAPIView):
    """Return approved articles from reader subscriptions."""

    serializer_class = ArticleSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filter approved articles by subscribed publisher/journalist."""
        user = self.request.user
        publisher_ids = user.subscribed_publishers.values_list("id", flat=True)
        journalist_ids = user.subscribed_journalists.values_list("id", flat=True)
        return (
            Article.objects.filter(approved=True)
            .filter(Q(publisher_id__in=publisher_ids) | Q(author_id__in=journalist_ids))
            .distinct()
        )


class ArticleDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a single article."""

    serializer_class = ArticleSerializer

    def get_queryset(self):
        """Block unauthorized access to unapproved articles."""
        user = self.request.user
        qs = Article.objects.select_related("author", "publisher").prefetch_related(
            "newsletters"
        )
        if not user.is_authenticated:
            return Article.objects.none()
        if user.is_editor:
            return qs.filter(
                Q(approved=True)
                | Q(publisher__in=user.editor_publishers.all())
                | Q(author=user)
                | Q(publisher__isnull=True, approved=False)
            ).distinct()
        if user.is_journalist:
            return qs.filter(Q(approved=True) | Q(author=user)).distinct()
        return qs.filter(approved=True)

    def get_permissions(self):
        """Readers can GET; owners/editors can mutate."""
        if self.request.method in ("PUT", "PATCH", "DELETE"):
            return [IsAuthenticated(), IsOwnerOrEditor()]
        return [IsAuthenticated()]

    def update(self, request, *args, **kwargs):
        """Ensure journalist owns the article before update."""
        instance = self.get_object()
        if request.user.is_journalist and (instance.author_id != request.user.id):
            return Response(
                {"detail": "You can only edit your own articles."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().update(request, *args, **kwargs)


class ApproveArticleView(APIView):
    """POST-only approval endpoint for editors."""

    permission_classes = [IsAuthenticated, IsEditor]

    def post(self, request, pk):
        """Approve article respecting editor publisher restrictions."""
        article = Article.objects.filter(pk=pk).first()
        if not article:
            return Response(
                {"detail": "Article not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if article.author_id == request.user.id:
            return Response(
                {"detail": "You cannot approve your own article."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if article.publisher:
            is_their_editor = request.user.editor_publishers.filter(
                pk=article.publisher.pk
            ).exists()
            if not is_their_editor and not request.user.is_superuser:
                return Response(
                    {"detail": "Not your publisher."},
                    status=status.HTTP_403_FORBIDDEN,
                )
        article.approved = True
        article.save()
        return Response({"detail": "Article approved."})


class ApprovedLogAPIView(APIView):
    """Internal /api/approved/ endpoint for logging approved articles."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Validate and log approved article payload."""
        title = request.data.get("title")
        if not title:
            return Response(
                {"detail": "title required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {"detail": "Approved article logged.", "title": title},
            status=status.HTTP_201_CREATED,
        )


class NewsletterListCreateView(generics.ListCreateAPIView):
    """List or create newsletters (write restricted)."""

    serializer_class = NewsletterSerializer

    def get_permissions(self):
        """Readers view-only; journalists/editors can create."""
        if self.request.method == "POST":
            return [
                IsAuthenticated(),
                IsJournalistOrEditor(),
            ]
        return [IsAuthenticated()]

    def get_queryset(self):
        """Return all newsletters."""
        return Newsletter.objects.prefetch_related("articles")

    def perform_create(self, serializer):
        """Set logged-in user as newsletter author."""
        serializer.save(author=self.request.user)


class NewsletterDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a newsletter."""

    queryset = Newsletter.objects.prefetch_related("articles")
    serializer_class = NewsletterSerializer

    def get_permissions(self):
        """Only owner journalist or editor can modify."""
        if self.request.method in ("PUT", "PATCH", "DELETE"):
            return [
                IsAuthenticated(),
                IsNewsletterOwnerOrEditor(),
            ]
        return [IsAuthenticated()]


class PublisherListView(generics.ListAPIView):
    """List publishers."""

    queryset = Publisher.objects.all()
    serializer_class = PublisherSerializer
    permission_classes = [IsAuthenticated]


class UserListView(generics.ListAPIView):
    """List users."""

    queryset = CustomUser.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
