import json

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

User = get_user_model()

ICONS = [
    "core/icons/icon-192.png",
    "core/icons/icon-512.png",
    "core/icons/icon-maskable-512.png",
    "core/icons/apple-touch-icon.png",
]


def make_user(n=1):
    return User.objects.create_user(
        username=f"farmer{n}",
        email=f"farmer{n}@example.com",
        password="testpass123",
        phone_number=f"555555010{n}",
    )


class ManifestTests(TestCase):
    def setUp(self):
        self.response = self.client.get(reverse("core:manifest"))

    def test_served_as_manifest(self):
        self.assertEqual(self.response.status_code, 200)
        self.assertTrue(
            self.response["Content-Type"].startswith("application/manifest+json")
        )

    def test_is_valid_json_with_required_fields(self):
        data = json.loads(self.response.content)
        self.assertEqual(data["name"], "Farmer Health")
        self.assertEqual(data["id"], "/")
        self.assertEqual(data["display"], "standalone")
        self.assertEqual(data["start_url"], reverse("progress:dashboard"))

    def test_icon_paths_are_real_static_urls(self):
        data = json.loads(self.response.content)
        sizes = {icon["sizes"] for icon in data["icons"]}
        self.assertEqual(sizes, {"192x192", "512x512"})
        for icon in data["icons"]:
            self.assertTrue(icon["src"].startswith("/static/"), icon["src"])


class ServiceWorkerTests(TestCase):
    def setUp(self):
        self.response = self.client.get(reverse("core:service_worker"))

    def test_served_from_site_root(self):
        self.assertEqual(reverse("core:service_worker"), "/sw.js")

    def test_served_as_javascript(self):
        self.assertEqual(self.response.status_code, 200)
        self.assertTrue(
            self.response["Content-Type"].startswith("application/javascript")
        )

    def test_never_cached_by_browser(self):
        self.assertIn("no-cache", self.response["Cache-Control"])

    def test_template_tags_rendered(self):
        body = self.response.content.decode()
        self.assertNotIn("{%", body)
        self.assertIn(reverse("core:offline"), body)
        self.assertIn("CACHE_VERSION", body)


class OfflinePageTests(TestCase):
    def test_renders(self):
        response = self.client.get(reverse("core:offline"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "offline")

    def test_contains_no_user_data_when_logged_in(self):
        user = make_user()
        self.client.force_login(user)
        response = self.client.get(reverse("core:offline"))
        self.assertNotContains(response, user.username)
        self.assertNotContains(response, user.email)

    def test_offline_page_has_crisis_line_and_retry(self):
        response = self.client.get("/offline/")
        self.assertContains(response, 'href="tel:988"')
        self.assertContains(response, "Try again")


class BaseTemplateTests(TestCase):
    def test_pages_link_manifest_and_register_worker(self):
        self.client.force_login(make_user())
        response = self.client.get(reverse("progress:dashboard"))
        self.assertContains(response, reverse("core:manifest"))
        self.assertContains(response, "sw-register.js")
        self.assertContains(response, "apple-touch-icon")


class IconFileTests(TestCase):
    def test_all_icons_exist(self):
        for path in ICONS:
            self.assertIsNotNone(finders.find(path), f"missing {path}")


