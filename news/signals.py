"""Signals for article approval notifications and internal API logging."""

import logging

import requests
from django.conf import settings
from django.core.mail import send_mail
from django.db.models.signals import post_save
from django.dispatch import receiver
from rest_framework.authtoken.models import Token

from .models import ApprovedArticleLog, Article, CustomUser

logger = logging.getLogger(__name__)


def _subscriber_emails(article):
    """Collect unique subscriber emails for article's author/publisher."""
    emails = set()

    if article.publisher:
        for subscriber in article.publisher.subscribers.all():
            if subscriber.email:
                emails.add(subscriber.email)

    if article.author:
        for subscriber in article.author.journalist_subscribers.all():
            if subscriber.email:
                emails.add(subscriber.email)

    return list(emails)


def _service_token(article):
    """Get or create a DRF token for internal API authentication."""
    user = article.author
    if not user and article.publisher:
        user = article.publisher.editors.first()
    if not user:
        user = CustomUser.objects.filter(is_superuser=True).first()
    if not user:
        return None
    token, _ = Token.objects.get_or_create(user=user)
    return token.key


def _send_subscriber_email(article, emails):
    """Email approved article content to subscribers."""
    if not emails:
        return
    try:
        send_mail(
            f"Approved Article: {article.title}",
            article.content,
            settings.DEFAULT_FROM_EMAIL,
            emails,
            fail_silently=True,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Email notification failed: %s", exc)


def _post_to_internal_api(article):
    """POST approved article to /api/approved/ with token auth."""
    token_key = _service_token(article)
    payload = {
        "id": article.pk,
        "title": article.title,
        "content": article.content,
        "author": (article.author.username if article.author else ""),
        "publisher": (article.publisher.name if article.publisher else ""),
    }
    headers = {"Content-Type": "application/json"}
    if token_key:
        headers["Authorization"] = f"Token {token_key}"

    url = f"{settings.INTERNAL_API_BASE_URL}/api/approved/"
    try:
        response = requests.post(
            url,
            json=payload,
            headers=headers,
            timeout=2,
        )
        if response.status_code in (200, 201):
            ApprovedArticleLog.objects.get_or_create(
                article=article,
                defaults={
                    "title": article.title,
                    "author_username": payload["author"],
                    "publisher_name": payload["publisher"],
                },
            )
        else:
            logger.warning(
                "Internal API returned status %s",
                response.status_code,
            )
    except requests.RequestException as exc:
        logger.warning("Internal API request failed: %s", exc)


@receiver(post_save, sender=Article)
def notify_on_approval(sender, instance, created, update_fields, **kwargs):
    """Send email and POST to /api/approved/ when approved."""
    if not instance.approved or instance.notified:
        return
    if update_fields and set(update_fields) == {"notified"}:
        return

    emails = _subscriber_emails(instance)
    _send_subscriber_email(instance, emails)
    _post_to_internal_api(instance)

    Article.objects.filter(pk=instance.pk).update(notified=True)
