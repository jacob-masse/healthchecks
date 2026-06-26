from __future__ import annotations

from django.test.utils import override_settings

from hc.api.models import Channel
from hc.test import BaseTestCase


class AddFlowtriqTestCase(BaseTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.url = f"/projects/{self.project.code}/add_flowtriq/"

    def test_instructions_work(self) -> None:
        self.client.login(username="alice@example.org", password="password")
        r = self.client.get(self.url)
        self.assertContains(r, "Flowtriq")

    def test_it_works(self) -> None:
        form = {"url": "https://flowtriq.com/api/webhooks/test", "api_key": "sk-123"}

        self.client.login(username="alice@example.org", password="password")
        r = self.client.post(self.url, form)
        self.assertRedirects(r, self.channels_url)

        c = Channel.objects.get()
        self.assertEqual(c.kind, "flowtriq")
        self.assertEqual(c.flowtriq.url, "https://flowtriq.com/api/webhooks/test")
        self.assertEqual(c.flowtriq.api_key, "sk-123")
        self.assertEqual(c.project, self.project)

    def test_it_works_without_api_key(self) -> None:
        form = {"url": "https://flowtriq.com/api/webhooks/test"}

        self.client.login(username="alice@example.org", password="password")
        r = self.client.post(self.url, form)
        self.assertRedirects(r, self.channels_url)

        c = Channel.objects.get()
        self.assertEqual(c.kind, "flowtriq")
        self.assertEqual(c.flowtriq.url, "https://flowtriq.com/api/webhooks/test")
        self.assertEqual(c.flowtriq.api_key, "")

    def test_it_rejects_bad_url(self) -> None:
        form = {"url": "not an URL"}

        self.client.login(username="alice@example.org", password="password")
        r = self.client.post(self.url, form)
        self.assertContains(r, "Enter a valid URL")

    def test_it_requires_rw_access(self) -> None:
        self.bobs_membership.role = "r"
        self.bobs_membership.save()

        self.client.login(username="bob@example.org", password="password")
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 403)

    @override_settings(FLOWTRIQ_ENABLED=False)
    def test_it_requires_flowtriq_enabled(self) -> None:
        self.client.login(username="alice@example.org", password="password")
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 404)
