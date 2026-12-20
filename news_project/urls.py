"""Root URL configuration for the news_project Django project.

Routes ``/admin/`` to Django's built-in admin site and delegates all
remaining paths to the ``news`` application URLconf.
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("news.urls")),
]
