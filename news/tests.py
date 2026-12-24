"""Automated unit tests for the News Application."""

from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from .models import (
    Article,
    CustomUser,
    Newsletter,
    Publisher,
    ROLE_EDITOR,
    ROLE_JOURNALIST,
    ROLE_READER,
)


class NewsAppAPITests(TestCase):
    """API tests covering roles, ownership, subscriptions, signals."""

    def setUp(self):
        """Create users, groups, publisher, and articles."""
        self.client = APIClient()

        self.publisher = Publisher.objects.create(
            name="Daily News", description="Main publication"
        )
        self.other_publisher = Publisher.objects.create(
            name="Other News", description="Other publication"
        )

        self.reader = CustomUser.objects.create_user(
            username="reader1",
            email="reader1@example.com",
            password="StrongPass123!",
            role=ROLE_READER,
        )
        self.journalist = CustomUser.objects.create_user(
            username="journalist1",
            email="journalist1@example.com",
            password="StrongPass123!",
            role=ROLE_JOURNALIST,
        )
        self.other_journalist = CustomUser.objects.create_user(
            username="journalist2",
            email="journalist2@example.com",
            password="StrongPass123!",
            role=ROLE_JOURNALIST,
        )
        self.editor = CustomUser.objects.create_user(
            username="editor1",
            email="editor1@example.com",
            password="StrongPass123!",
            role=ROLE_EDITOR,
        )
        self.other_editor = CustomUser.objects.create_user(
            username="editor2",
            email="editor2@example.com",
            password="StrongPass123!",
            role=ROLE_EDITOR,
        )

        self.publisher.editors.add(self.editor)
        self.publisher.journalists.add(self.journalist)

        self.approved_article = Article.objects.create(
            title="Approved Story",
            content="Approved content",
            author=self.journalist,
            publisher=self.publisher,
            approved=False,
        )
        Article.objects.filter(pk=self.approved_article.pk).update(
            approved=True, notified=True
        )
        self.approved_article.refresh_from_db()

        self.pending_article = Article.objects.create(
            title="Pending Story",
            content="Pending content",
            author=self.journalist,
            publisher=self.publisher,
            approved=False,
        )

    def _auth(self, user):
        """Force authenticate APIClient as given user."""
        self.client.force_authenticate(user=user)

    def test_registration_allows_editor_role(self):
        """Users can register as Editor."""
        resp = self.client.post(
            reverse("news:api_register"),
            {
                "username": "neweditor",
                "email": "neweditor@example.com",
                "password": "StrongPass123!",
                "role": ROLE_EDITOR,
            },
        )
        self.assertEqual(resp.status_code, 201)
        user = CustomUser.objects.get(username="neweditor")
        self.assertEqual(user.role, ROLE_EDITOR)
        self.assertTrue(user.groups.filter(name=ROLE_EDITOR).exists())

    def test_registration_assigns_role_group(self):
        """Registration creates user in the correct group."""
        resp = self.client.post(
            reverse("news:api_register"),
            {
                "username": "newreader",
                "email": "newreader@example.com",
                "password": "StrongPass123!",
                "role": ROLE_READER,
            },
        )
        self.assertEqual(resp.status_code, 201)
        user = CustomUser.objects.get(username="newreader")
        self.assertTrue(user.groups.filter(name=ROLE_READER).exists())

    def test_create_user_assigns_group(self):
        """Manager create_user assigns role group."""
        user = CustomUser.objects.create_user(
            username="extra_journo",
            email="extra@example.com",
            password="StrongPass123!",
            role=ROLE_JOURNALIST,
        )
        self.assertTrue(user.groups.filter(name=ROLE_JOURNALIST).exists())
        self.assertIn(
            ROLE_JOURNALIST,
            Group.objects.values_list("name", flat=True),
        )

    def test_login_returns_token(self):
        """API login returns token and role."""
        resp = self.client.post(
            reverse("news:api_login"),
            {"username": "reader1", "password": "StrongPass123!"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("token", resp.data)
        self.assertEqual(resp.data["role"], ROLE_READER)

    def test_unauthenticated_requests_rejected(self):
        """Anonymous API access returns 401."""
        resp = self.client.get(reverse("news:api_articles"))
        self.assertEqual(resp.status_code, 401)

    def test_reader_sees_only_approved_articles(self):
        """Readers only see approved articles in list endpoint."""
        self._auth(self.reader)
        resp = self.client.get(reverse("news:api_articles"))
        self.assertEqual(resp.status_code, 200)
        titles = [item["title"] for item in resp.data]
        self.assertIn("Approved Story", titles)
        self.assertNotIn("Pending Story", titles)

    def test_reader_blocked_from_unapproved_detail(self):
        """Readers cannot access unapproved article detail."""
        self._auth(self.reader)
        resp = self.client.get(
            reverse(
                "news:api_article_detail",
                args=[self.pending_article.pk],
            )
        )
        self.assertEqual(resp.status_code, 404)

    def test_reader_subscribed_endpoint(self):
        """Subscribed endpoint filters by subscriptions."""
        self.reader.subscribed_publishers.add(self.publisher)
        self._auth(self.reader)
        resp = self.client.get(reverse("news:api_subscribed"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]["title"], "Approved Story")

    def test_subscribed_endpoint_by_journalist(self):
        """Subscribed endpoint supports journalist subscriptions."""
        self.reader.subscribed_journalists.add(self.journalist)
        self._auth(self.reader)
        resp = self.client.get(reverse("news:api_subscribed"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data), 1)

    def test_journalist_can_create_article(self):
        """Journalists can POST articles; approved is read-only."""
        self._auth(self.journalist)
        resp = self.client.post(
            reverse("news:api_articles"),
            {
                "title": "New Article",
                "content": "Body text",
                "publisher": self.publisher.pk,
                "approved": True,
            },
        )
        self.assertEqual(resp.status_code, 201)
        self.assertFalse(resp.data["approved"])
        self.assertEqual(resp.data["author"], self.journalist.pk)

    def test_journalist_invalid_publisher_returns_400(self):
        """Unrelated publisher relationship returns 400."""
        self._auth(self.journalist)
        resp = self.client.post(
            reverse("news:api_articles"),
            {
                "title": "Bad Publisher",
                "content": "Body text",
                "publisher": self.other_publisher.pk,
            },
        )
        self.assertEqual(resp.status_code, 400)

    def test_journalist_cannot_edit_other_article(self):
        """Ownership check blocks editing another's article."""
        self._auth(self.other_journalist)
        resp = self.client.put(
            reverse(
                "news:api_article_detail",
                args=[self.approved_article.pk],
            ),
            {"title": "Hacked", "content": "Hacked"},
        )
        self.assertEqual(resp.status_code, 403)

    @patch("news.signals.requests.post")
    @patch("news.signals.send_mail")
    def test_editor_approves_article_and_signal_runs(self, mock_send_mail, mock_post):
        """Approval emails subscribers and posts to /api/approved/."""
        mock_post.return_value.status_code = 201
        self.reader.subscribed_publishers.add(self.publisher)

        self._auth(self.editor)
        resp = self.client.post(
            reverse(
                "news:api_approve",
                args=[self.pending_article.pk],
            )
        )
        self.assertEqual(resp.status_code, 200)

        self.pending_article.refresh_from_db()
        self.assertTrue(self.pending_article.approved)
        self.assertTrue(self.pending_article.notified)

        self.assertTrue(mock_send_mail.called)
        self.assertTrue(mock_post.called)

    def test_editor_restricted_to_own_publisher(self):
        """Editor with no publisher relationship cannot approve."""
        self._auth(self.other_editor)
        resp = self.client.post(
            reverse(
                "news:api_approve",
                args=[self.pending_article.pk],
            )
        )
        self.assertEqual(resp.status_code, 403)

    def test_editor_can_delete_article(self):
        """Editors can delete articles in their publisher."""
        self._auth(self.editor)
        resp = self.client.delete(
            reverse(
                "news:api_article_detail",
                args=[self.pending_article.pk],
            )
        )
        self.assertEqual(resp.status_code, 204)

    def test_approve_rejects_get(self):
        """Approval endpoint only accepts POST."""
        self._auth(self.editor)
        resp = self.client.get(
            reverse(
                "news:api_approve",
                args=[self.pending_article.pk],
            )
        )
        self.assertEqual(resp.status_code, 405)

    def test_logout_requires_post_and_deletes_token(self):
        """GET logout is 405; POST deletes token."""
        token = Token.objects.create(user=self.reader)

        self._auth(self.reader)
        get_resp = self.client.get(reverse("news:api_logout"))
        self.assertEqual(get_resp.status_code, 405)

        post_resp = self.client.post(reverse("news:api_logout"))
        self.assertEqual(post_resp.status_code, 200)
        self.assertFalse(Token.objects.filter(pk=token.pk).exists())

    def test_approved_log_api_validates_title(self):
        """Internal approved endpoint requires title."""
        self._auth(self.journalist)
        bad_resp = self.client.post(reverse("news:api_approved"), {})
        self.assertEqual(bad_resp.status_code, 400)

        good_resp = self.client.post(
            reverse("news:api_approved"),
            {"title": "Approved article"},
        )
        self.assertEqual(good_resp.status_code, 201)

    def test_journalist_creates_and_lists_newsletter(self):
        """Journalists can create newsletters with articles."""
        self._auth(self.journalist)
        resp = self.client.post(
            reverse("news:api_newsletters"),
            {
                "title": "Weekly Digest",
                "description": "Top stories",
                "articles": [self.approved_article.pk],
            },
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data["author"], self.journalist.pk)

        list_resp = self.client.get(reverse("news:api_newsletters"))
        self.assertEqual(list_resp.status_code, 200)

    def test_reader_cannot_create_newsletter(self):
        """Readers cannot create newsletters via API."""
        self._auth(self.reader)
        resp = self.client.post(
            reverse("news:api_newsletters"),
            {"title": "Bad", "description": "Nope"},
        )
        self.assertEqual(resp.status_code, 403)

    def test_editor_can_create_newsletter(self):
        """Editors can create newsletters via API."""
        self._auth(self.editor)
        resp = self.client.post(
            reverse("news:api_newsletters"),
            {"title": "Editor Digest", "description": "Top"},
        )
        self.assertEqual(resp.status_code, 201)

    def test_journalist_cannot_update_other_newsletter(self):
        """Journalists cannot modify other newsletters."""
        nl = Newsletter.objects.create(
            title="Other NL",
            author=self.other_journalist,
        )
        self._auth(self.journalist)
        resp = self.client.put(
            reverse(
                "news:api_newsletter_detail",
                args=[nl.pk],
            ),
            {"title": "Hacked", "description": "No"},
        )
        self.assertEqual(resp.status_code, 403)

    def test_editor_can_update_any_newsletter(self):
        """Editors can modify any newsletter."""
        nl = Newsletter.objects.create(
            title="Editable NL",
            author=self.journalist,
        )
        self._auth(self.editor)
        resp = self.client.put(
            reverse(
                "news:api_newsletter_detail",
                args=[nl.pk],
            ),
            {"title": "Updated", "description": "By editor"},
        )
        self.assertEqual(resp.status_code, 200)

    def test_reader_can_view_newsletter_detail(self):
        """Readers can view newsletters."""
        nl = Newsletter.objects.create(
            title="Viewable NL",
            author=self.journalist,
        )
        self._auth(self.reader)
        resp = self.client.get(
            reverse(
                "news:api_newsletter_detail",
                args=[nl.pk],
            )
        )
        self.assertEqual(resp.status_code, 200)

    def test_editor_queue_includes_independent_pending(self):
        """Editors see independent pending articles in API list."""
        Article.objects.create(
            title="Independent Pending",
            content="Body",
            author=self.journalist,
            publisher=None,
            approved=False,
        )
        self._auth(self.editor)
        resp = self.client.get(reverse("news:api_articles"))
        self.assertEqual(resp.status_code, 200)
        titles = [item["title"] for item in resp.data]
        self.assertIn("Independent Pending", titles)

    def test_group_permissions_attached_on_create_user(self):
        """Journalist group receives ROLE_PERMISSIONS."""
        group = Group.objects.get(name=ROLE_JOURNALIST)
        self.assertTrue(group.permissions.filter(codename="add_article").exists())

    def test_custom_user_save_attaches_permissions(self):
        """Saving user attaches missing role permissions."""
        user = CustomUser(
            username="saveeditor",
            email="saveeditor@example.com",
            role=ROLE_EDITOR,
        )
        user.set_password("StrongPass123!")
        user.save()
        group = Group.objects.get(name=ROLE_EDITOR)
        self.assertTrue(group.permissions.filter(codename="change_article").exists())


class NewsAppWebViewTests(TestCase):
    """Web interface access control and POST-only tests."""

    def setUp(self):
        """Create editor, journalist, reader, and publisher."""
        self.publisher = Publisher.objects.create(name="Web News")
        self.editor = CustomUser.objects.create_user(
            username="webeditor",
            email="webeditor@example.com",
            password="StrongPass123!",
            role=ROLE_EDITOR,
        )
        self.journalist = CustomUser.objects.create_user(
            username="webjourno",
            email="webjourno@example.com",
            password="StrongPass123!",
            role=ROLE_JOURNALIST,
        )
        self.other_journalist = CustomUser.objects.create_user(
            username="webjourno2",
            email="webjourno2@example.com",
            password="StrongPass123!",
            role=ROLE_JOURNALIST,
        )
        self.reader = CustomUser.objects.create_user(
            username="webreader",
            email="webreader@example.com",
            password="StrongPass123!",
            role=ROLE_READER,
        )
        self.publisher.editors.add(self.editor)
        self.publisher.journalists.add(self.journalist)
        self.article = Article.objects.create(
            title="Pending Web",
            content="Content",
            author=self.journalist,
            publisher=self.publisher,
            approved=False,
        )

    def test_web_approve_requires_post(self):
        """Web approval rejects GET."""
        self.client.force_login(self.editor)
        resp = self.client.get(reverse("news:approve_article", args=[self.article.pk]))
        self.assertEqual(resp.status_code, 405)

    def test_web_logout_requires_post(self):
        """Web logout rejects GET."""
        self.client.force_login(self.reader)
        resp = self.client.get(reverse("news:logout"))
        self.assertEqual(resp.status_code, 405)

    def test_web_editor_can_register(self):
        """Web registration allows Editor role and logs in."""
        resp = self.client.post(
            reverse("news:register"),
            {
                "username": "newwebeditor",
                "email": "newwebeditor@example.com",
                "password": "StrongPass123!",
                "confirm_password": "StrongPass123!",
                "role": ROLE_EDITOR,
            },
        )
        self.assertEqual(resp.status_code, 302)
        user = CustomUser.objects.get(username="newwebeditor")
        self.assertEqual(user.role, ROLE_EDITOR)
        self.assertTrue(user.groups.filter(name=ROLE_EDITOR).exists())
        # User should be logged in automatically
        self.assertTrue(resp.wsgi_request.user.is_authenticated)

    def test_web_registration_password_mismatch(self):
        """Registration rejects mismatched passwords."""
        resp = self.client.post(
            reverse("news:register"),
            {
                "username": "mismatch",
                "email": "mismatch@example.com",
                "password": "StrongPass123!",
                "confirm_password": "WrongPass123!",
                "role": ROLE_READER,
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(CustomUser.objects.filter(username="mismatch").exists())

    def test_web_create_article_requires_journalist(self):
        """Reader is redirected from create article page."""
        self.client.force_login(self.reader)
        resp = self.client.get(reverse("news:create_article"))
        self.assertEqual(resp.status_code, 302)

    def test_web_journalist_creates_independent_article(self):
        """Journalist can create an independent article in web UI."""
        self.client.force_login(self.journalist)
        resp = self.client.post(
            reverse("news:create_article"),
            {
                "title": "Independent Web",
                "content": "Body text",
                "publisher": "",
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(
            Article.objects.filter(
                title="Independent Web",
                author=self.journalist,
                publisher__isnull=True,
            ).exists()
        )

    @patch("news.signals.requests.post")
    @patch("news.signals.send_mail")
    def test_web_editor_can_approve_independent_article(
        self, mock_send_mail, mock_post
    ):
        """Editor can approve independent pending article via web."""
        mock_post.return_value.status_code = 201
        independent = Article.objects.create(
            title="Independent Pending Web",
            content="Body",
            author=self.journalist,
            publisher=None,
            approved=False,
        )
        self.client.force_login(self.editor)
        resp = self.client.post(reverse("news:approve_article", args=[independent.pk]))
        self.assertEqual(resp.status_code, 302)
        independent.refresh_from_db()
        self.assertTrue(independent.approved)

    def test_web_subscribe_restricted_to_reader(self):
        """Journalist is redirected from subscribe page."""
        self.client.force_login(self.journalist)
        resp = self.client.get(reverse("news:subscribe"))
        self.assertEqual(resp.status_code, 302)

    def test_web_journalist_can_edit_own_article(self):
        """Journalist can edit their own article."""
        self.client.force_login(self.journalist)
        resp = self.client.post(
            reverse("news:edit_article", args=[self.article.pk]),
            {
                "title": "Edited Title",
                "content": "Edited content",
                "publisher": self.publisher.pk,
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.article.refresh_from_db()
        self.assertEqual(self.article.title, "Edited Title")

    def test_web_journalist_cannot_edit_other_article(self):
        """Journalist cannot edit another journalist's article."""
        self.client.force_login(self.other_journalist)
        resp = self.client.post(
            reverse("news:edit_article", args=[self.article.pk]),
            {"title": "Hack", "content": "Hack", "publisher": ""},
        )
        self.assertEqual(resp.status_code, 302)
        self.article.refresh_from_db()
        self.assertEqual(self.article.title, "Pending Web")

    def test_web_journalist_can_delete_own_article(self):
        """Journalist can delete their own article."""
        self.client.force_login(self.journalist)
        resp = self.client.post(reverse("news:delete_article", args=[self.article.pk]))
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(Article.objects.filter(pk=self.article.pk).exists())

    def test_web_editor_can_edit_any_article(self):
        """Editor can edit any article."""
        self.client.force_login(self.editor)
        resp = self.client.post(
            reverse("news:edit_article", args=[self.article.pk]),
            {
                "title": "Editor Edited",
                "content": "Editor content",
                "publisher": self.publisher.pk,
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.article.refresh_from_db()
        self.assertEqual(self.article.title, "Editor Edited")

    def test_web_editor_can_delete_any_article(self):
        """Editor can delete any article."""
        self.client.force_login(self.editor)
        resp = self.client.post(reverse("news:delete_article", args=[self.article.pk]))
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(Article.objects.filter(pk=self.article.pk).exists())

    def test_web_journalist_can_edit_and_delete_own_newsletter(self):
        """Journalist can edit and delete their own newsletter."""
        nl = Newsletter.objects.create(
            title="My NL",
            description="Initial",
            author=self.journalist,
        )
        self.client.force_login(self.journalist)
        edit_resp = self.client.post(
            reverse("news:edit_newsletter", args=[nl.pk]),
            {"title": "Updated NL", "description": "Updated"},
        )
        self.assertEqual(edit_resp.status_code, 302)
        nl.refresh_from_db()
        self.assertEqual(nl.title, "Updated NL")

        del_resp = self.client.post(reverse("news:delete_newsletter", args=[nl.pk]))
        self.assertEqual(del_resp.status_code, 302)
        self.assertFalse(Newsletter.objects.filter(pk=nl.pk).exists())

    def test_web_journalist_cannot_edit_other_newsletter(self):
        """Journalist cannot edit another journalist's newsletter."""
        nl = Newsletter.objects.create(
            title="Someone Else NL",
            description="Original",
            author=self.other_journalist,
        )
        self.client.force_login(self.journalist)
        resp = self.client.post(
            reverse("news:edit_newsletter", args=[nl.pk]),
            {"title": "Hacked", "description": "No"},
        )
        self.assertEqual(resp.status_code, 302)
        nl.refresh_from_db()
        self.assertEqual(nl.title, "Someone Else NL")

    def test_web_dashboard_loads_for_all_roles(self):
        """Dashboard home page renders for Reader, Journalist, Editor."""
        for user in (self.reader, self.journalist, self.editor):
            self.client.force_login(user)
            resp = self.client.get(reverse("news:home"))
            self.assertEqual(resp.status_code, 200)

    def test_web_editor_can_create_publisher(self):
        """Editor can create a publisher via web UI."""
        self.client.force_login(self.editor)
        resp = self.client.post(
            reverse("news:publisher_create"),
            {"name": "New Publisher", "description": "Desc"},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(Publisher.objects.filter(name="New Publisher").exists())

    def test_web_editor_can_assign_publisher_employees(self):
        """Editor can assign editors and journalists to a publisher."""
        self.client.force_login(self.editor)
        resp = self.client.post(
            reverse("news:publisher_manage", args=[self.publisher.pk]),
            {
                "editors": [self.editor.pk],
                "journalists": [self.journalist.pk],
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.publisher.refresh_from_db()
        self.assertIn(self.editor, self.publisher.editors.all())
        self.assertIn(self.journalist, self.publisher.journalists.all())

    def test_web_reader_cannot_manage_publishers(self):
        """Reader is redirected from publisher management."""
        self.client.force_login(self.reader)
        resp = self.client.get(reverse("news:publisher_list"))
        self.assertEqual(resp.status_code, 302)


class ConfigurationTests(TestCase):
    """Static file configuration tests."""

    def test_static_root_and_whitenoise_configured(self):
        """STATIC_ROOT and WhiteNoise are configured."""
        self.assertTrue(settings.STATIC_ROOT)
        self.assertIn(
            "whitenoise.middleware.WhiteNoiseMiddleware",
            settings.MIDDLEWARE,
        )
        self.assertTrue(settings.WHITENOISE_USE_FINDERS)
