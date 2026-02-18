from django.contrib import admin
from django.urls import include, path

from config.views import demo_view

urlpatterns = [
    path("admin/", admin.site.urls),
    path("demo/", demo_view, name="demo"),
    path("", include("claim_analyzer.urls")),
]
