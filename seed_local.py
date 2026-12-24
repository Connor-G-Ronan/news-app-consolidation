"""Create local demo users, a publisher, and a pending article.

Run from the project root with:

    python seed_local.py
"""

import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "news_project.settings")
django.setup()

from news.models import (  # noqa: E402
    Article,
    CustomUser,
    Publisher,
    ROLE_EDITOR,
    ROLE_JOURNALIST,
    ROLE_READER,
)


def main():
    """Create demo data for local testing."""
    pub, _ = Publisher.objects.get_or_create(
        name="Cape Town Times",
        defaults={"description": "Local news outlet"},
    )

    editor, _ = CustomUser.objects.get_or_create(
        username="editor1",
        defaults={"email": "editor1@example.com", "role": ROLE_EDITOR},
    )
    editor.set_password("StrongPass123!")
    editor.save()
    pub.editors.add(editor)

    journo, _ = CustomUser.objects.get_or_create(
        username="journo1",
        defaults={"email": "journo1@example.com", "role": ROLE_JOURNALIST},
    )
    journo.set_password("StrongPass123!")
    journo.save()
    pub.journalists.add(journo)

    reader, _ = CustomUser.objects.get_or_create(
        username="reader1",
        defaults={"email": "reader1@example.com", "role": ROLE_READER},
    )
    reader.set_password("StrongPass123!")
    reader.save()
    reader.subscribed_publishers.add(pub)

    admin, _ = CustomUser.objects.get_or_create(
        username="admin",
        defaults={
            "email": "admin@example.com",
            "role": ROLE_EDITOR,
            "is_staff": True,
            "is_superuser": True,
        },
    )
    admin.set_password("StrongPass123!")
    admin.save()

    Article.objects.get_or_create(
        title="Pending Test Story",
        defaults={
            "content": "This article is awaiting editor approval.",
            "author": journo,
            "publisher": pub,
            "approved": False,
        },
    )

    print("Seed complete: reader1/journo1/editor1/admin = StrongPass123!")


if __name__ == "__main__":
    main()
