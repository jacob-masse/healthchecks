from __future__ import annotations

from django.urls import path

from hc.integrations.flowtriq import views

urlpatterns = [
    path("projects/<uuid:code>/add_flowtriq/", views.add, name="hc-add-flowtriq"),
]
