from __future__ import annotations

from typing import cast

from django.conf import settings
from hc.api.models import Flip, Notification
from hc.api.transports import HttpTransport, TransportError
from hc.lib.typealias import JSONValue


class Flowtriq(HttpTransport):
    def notify(self, flip: Flip, notification: Notification) -> None:
        if not settings.FLOWTRIQ_ENABLED:
            raise TransportError("Flowtriq notifications are not enabled.")

        check = flip.owner
        url = self.channel.flowtriq.url
        api_key = self.channel.flowtriq.api_key

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["X-API-Key"] = api_key

        ctx = {
            "flip": flip,
            "check": check,
            "status": flip.new_status,
            "ping": self.last_ping(flip),
        }
        payload = {
            "source": "healthchecks",
            "name": check.name_then_code(),
            "status": flip.new_status,
            "tags": cast(JSONValue, check.tags_list()),
            "message": self.tmpl("flowtriq_message.html", **ctx),
        }

        self.post(url, json=payload, headers=headers)
