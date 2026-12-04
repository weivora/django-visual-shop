from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "栖物集 · 商城管理"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("shop.urls")),
]
