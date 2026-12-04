from django.urls import path

from . import views

app_name = "shop"
urlpatterns = [
    path("", views.catalog, name="catalog"),
    path("products/<slug:slug>/", views.product_detail, name="product"),
    path("cart/", views.cart_detail, name="cart"),
    path("cart/<int:product_id>/", views.change_cart, name="change_cart"),
    path("checkout/", views.checkout, name="checkout"),
    path("orders/", views.order_list, name="orders"),
    path("orders/<uuid:number>/", views.order_detail, name="order"),
    path("insights/", views.dashboard, name="dashboard"),
    path("insights/data/", views.dashboard_data, name="dashboard_data"),
]
