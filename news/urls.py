"""URL routes for web views and API endpoints."""

from django.urls import path

from . import api_views, views

app_name = "news"

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path(
        "articles/<int:pk>/",
        views.article_detail,
        name="article_detail",
    ),
    path(
        "articles/create/",
        views.create_article,
        name="create_article",
    ),
    path(
        "articles/<int:pk>/edit/",
        views.edit_article,
        name="edit_article",
    ),
    path(
        "articles/<int:pk>/delete/",
        views.delete_article,
        name="delete_article",
    ),
    path(
        "articles/<int:pk>/approve/",
        views.approve_article,
        name="approve_article",
    ),
    path(
        "newsletters/create/",
        views.create_newsletter,
        name="create_newsletter",
    ),
    path(
        "newsletters/<int:pk>/",
        views.newsletter_detail,
        name="newsletter_detail",
    ),
    path(
        "newsletters/<int:pk>/edit/",
        views.edit_newsletter,
        name="edit_newsletter",
    ),
    path(
        "newsletters/<int:pk>/delete/",
        views.delete_newsletter,
        name="delete_newsletter",
    ),
    path("subscribe/", views.subscribe_view, name="subscribe"),
    path("publishers/", views.publisher_list, name="publisher_list"),
    path(
        "publishers/create/",
        views.publisher_create,
        name="publisher_create",
    ),
    path(
        "publishers/<int:pk>/manage/",
        views.publisher_manage,
        name="publisher_manage",
    ),
    path(
        "api/register/",
        api_views.RegisterAPIView.as_view(),
        name="api_register",
    ),
    path(
        "api/login/",
        api_views.LoginAPIView.as_view(),
        name="api_login",
    ),
    path(
        "api/logout/",
        api_views.LogoutAPIView.as_view(),
        name="api_logout",
    ),
    path(
        "api/articles/",
        api_views.ArticleListCreateView.as_view(),
        name="api_articles",
    ),
    path(
        "api/articles/subscribed/",
        api_views.SubscribedArticleListView.as_view(),
        name="api_subscribed",
    ),
    path(
        "api/articles/<int:pk>/",
        api_views.ArticleDetailView.as_view(),
        name="api_article_detail",
    ),
    path(
        "api/articles/<int:pk>/approve/",
        api_views.ApproveArticleView.as_view(),
        name="api_approve",
    ),
    path(
        "api/approved/",
        api_views.ApprovedLogAPIView.as_view(),
        name="api_approved",
    ),
    path(
        "api/newsletters/",
        api_views.NewsletterListCreateView.as_view(),
        name="api_newsletters",
    ),
    path(
        "api/newsletters/<int:pk>/",
        api_views.NewsletterDetailView.as_view(),
        name="api_newsletter_detail",
    ),
    path(
        "api/publishers/",
        api_views.PublisherListView.as_view(),
        name="api_publishers",
    ),
    path(
        "api/users/",
        api_views.UserListView.as_view(),
        name="api_users",
    ),
]
