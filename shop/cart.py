from decimal import Decimal

from .models import Product

MAX_QUANTITY = 99


def cart_context(request):
    return {"cart_count": sum(request.session.get("cart", {}).values())}


def cart_rows(cart):
    products = Product.objects.filter(active=True).select_related("category").in_bulk(cart.keys())
    rows = [
        {"product": products[int(key)], "quantity": quantity, "subtotal": products[int(key)].price * quantity}
        for key, quantity in cart.items()
        if int(key) in products
    ]
    return rows, sum((row["subtotal"] for row in rows), Decimal("0.00"))
