from __future__ import annotations

import json

from django import forms

from hc.front.forms import LaxURLField


class FlowtriqForm(forms.Form):
    error_css_class = "has-error"
    url = LaxURLField(max_length=1000, assume_scheme="https")
    api_key = forms.CharField(max_length=100, required=False)

    def get_value(self) -> str:
        return json.dumps(
            {
                "url": self.cleaned_data["url"],
                "api_key": self.cleaned_data["api_key"],
            },
            sort_keys=True,
        )
