from __future__ import annotations

import json
from datetime import timedelta as td
from unittest.mock import Mock, patch

from django.test.utils import override_settings
from django.utils.timezone import now

from hc.api.models import Channel, Check, Flip, Notification, Ping
from hc.test import BaseTestCase


class NotifyFlowtriqTestCase(BaseTestCase):
    def setUp(self) -> None:
        super().setUp()

        self.check = Check(project=self.project)
        self.check.name = "Foo"
        self.check.tags = "infra servers"
        # Transport classes should use flip.new_status,
        # so the status "paused" should not appear anywhere
        self.check.status = "paused"
        self.check.last_ping = now()
        self.check.save()

        self.ping = Ping(owner=self.check)
        self.ping.created = now() - td(minutes=10)
        self.ping.n = 112233
        self.ping.save()

        self.channel = Channel(project=self.project)
        self.channel.kind = "flowtriq"
        self.channel.value = json.dumps(
            {"url": "https://flowtriq.com/api/webhooks/test", "api_key": "sk-123"}
        )
        self.channel.save()
        self.channel.checks.add(self.check)

        self.flip = Flip(owner=self.check)
        self.flip.created = now()
        self.flip.old_status = "new"
        self.flip.new_status = "down"
        self.flip.reason = "timeout"

    @patch("hc.api.transports.curl.request", autospec=True)
    def test_it_works(self, mock_post: Mock) -> None:
        mock_post.return_value.status_code = 200

        self.channel.notify(self.flip)
        assert Notification.objects.count() == 1

        args, kwargs = mock_post.call_args
        payload = kwargs["json"]
        headers = kwargs["headers"]

        self.assertEqual(payload["source"], "healthchecks")
        self.assertEqual(payload["status"], "down")
        self.assertEqual(payload["tags"], ["infra", "servers"])
        self.assertIn("Foo is DOWN", payload["message"])
        self.assertEqual(headers["X-API-Key"], "sk-123")
        self.assertEqual(headers["Content-Type"], "application/json")

    @patch("hc.api.transports.curl.request", autospec=True)
    def test_it_works_without_api_key(self, mock_post: Mock) -> None:
        mock_post.return_value.status_code = 200

        self.channel.value = json.dumps(
            {"url": "https://flowtriq.com/api/webhooks/test", "api_key": ""}
        )
        self.channel.save()

        self.channel.notify(self.flip)

        args, kwargs = mock_post.call_args
        headers = kwargs["headers"]
        self.assertNotIn("X-API-Key", headers)

    @override_settings(FLOWTRIQ_ENABLED=False)
    def test_it_requires_flowtriq_enabled(self) -> None:
        self.channel.notify(self.flip)
        n = Notification.objects.get()
        self.assertEqual(n.error, "Flowtriq notifications are not enabled.")

    @patch("hc.api.transports.curl.request", autospec=True)
    def test_it_does_not_escape(self, mock_post: Mock) -> None:
        self.check.name = "Foo & Bar"
        self.check.save()
        self.flip.new_status = "up"
        self.flip.reason = ""

        mock_post.return_value.status_code = 200

        self.channel.notify(self.flip)

        payload = mock_post.call_args.kwargs["json"]
        self.assertEqual(payload["name"], "Foo & Bar")
        self.assertIn("Foo & Bar is UP", payload["message"])
