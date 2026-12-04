import uuid
from datetime import timedelta

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum
from django.db.models.functions import TruncDate
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST, require_safe

from .cart import MAX_QUANTITY, cart_rows
from .forms import CheckoutForm
from .models import CartSubmission, Category, Order, OrderItem, Product

SORTS = {"default": "id", "price-low": "price", "price-high": "-price"}


@require_safe
def catalog(request):
    query = request.GET.get("q", "").strip()[:100]
    category = request.GET.get("category", "")[:50]
    sort = request.GET.get("sort", "default")
    products = Product.objects.filter(active=True).select_related("category")
    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if category:
        products = products.filter(category__slug=category)
    page = Paginator(products.order_by(SORTS.get(sort, "id"), "id"), 8).get_page(request.GET.get("page"))
    return render(request, "shop/catalog.html", {
        "page": page, "categories": Category.objects.all(), "q": query,
        "category": category, "sort": sort,
    })


@require_safe
def product_detail(request, slug):
    product = get_object_or_404(Product.objects.select_related("category"), slug=slug, active=True)
    return render(request, "shop/product.html", {"product": product})


@require_safe
def cart_detail(request):
    cart = request.session.get("cart", {})
    rows, total = cart_rows(cart)
    unavailable = [key for key in cart if key not in {str(row["product"].pk) for row in rows}]
    return render(request, "shop/cart.html", {
        "rows": rows, "total": total, "unavailable": unavailable,
        "form": CheckoutForm(initial={"token": uuid.uuid4()}),
    })


@require_POST
def change_cart(request, product_id):
    cart = request.session.get("cart", {}).copy()
    key = str(product_id)
    action = request.POST.get("action")
    if action == "remove":
        cart.pop(key, None)
    elif action in {"add", "update"}:
        product = get_object_or_404(Product, pk=product_id, active=True)
        try:
            quantity = int(request.POST.get("quantity", "1"))
        except ValueError:
            quantity = 0
        if action == "add" and quantity > 0:
            quantity += cart.get(key, 0)
        if not 1 <= quantity <= min(product.stock, MAX_QUANTITY):
            messages.error(request, "数量无效或库存不足，请调整数量后重试。")
            return redirect("shop:cart")
        cart[key] = quantity
        messages.success(request, "已更新购物车。")
    else:
        return redirect("shop:cart")
    request.session["cart"] = cart
    return redirect("shop:cart")


class CartChanged(Exception):
    pass


@require_POST
def checkout(request):
    form = CheckoutForm(request.POST)
    cart = request.session.get("cart", {})
    if not form.is_valid() or not cart:
        messages.error(request, "请检查购物车及收件信息后重试。")
        return redirect("shop:cart")

    try:
        with transaction.atomic():
            _, new_submission = CartSubmission.objects.get_or_create(token=form.cleaned_data["token"])
            if not new_submission:
                messages.info(request, "这次结算已提交，请在我的订单中查看。")
                return redirect("shop:orders")

            rows, total = cart_rows(cart)
            if len(rows) != len(cart):
                raise CartChanged("购物车中有商品已下架，请移除后重新结算。")

            order = Order.objects.create(
                customer_name=form.cleaned_data["customer_name"],
                address=form.cleaned_data["address"],
                total=total,
            )
            items = []
            for row in rows:
                product = row["product"]
                quantity = row["quantity"]
                updated = Product.objects.filter(
                    pk=product.pk, active=True, stock__gte=quantity,
                ).update(stock=F("stock") - quantity)
                if not updated:
                    raise CartChanged(f"「{product.name}」库存不足，请调整数量后重试。")
                items.append(OrderItem(
                    order=order, product=product, quantity=quantity,
                    product_name=product.name, unit_price=product.price,
                    category_name=product.category.name,
                ))
            OrderItem.objects.bulk_create(items)
    except CartChanged as error:
        messages.error(request, str(error))
        return redirect("shop:cart")

    request.session["cart"] = {}
    request.session["orders"] = [str(order.number), *request.session.get("orders", [])]
    messages.success(request, "模拟订单已提交。")
    return redirect("shop:order", number=order.number)


@require_safe
def order_list(request):
    orders = Order.objects.filter(number__in=request.session.get("orders", []))
    page = Paginator(orders, 10).get_page(request.GET.get("page"))
    return render(request, "shop/orders.html", {"page": page})


@require_safe
def order_detail(request, number):
    if str(number) not in request.session.get("orders", []):
        raise Http404
    order = get_object_or_404(Order.objects.prefetch_related("items"), number=number)
    return render(request, "shop/order.html", {"order": order})


@require_safe
def dashboard(request):
    return render(request, "shop/dashboard.html")


@require_GET
def dashboard_data(request):
    days = 30 if request.GET.get("days") == "30" else 7
    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    orders = Order.objects.filter(created_at__date__range=(start, today))
    items = OrderItem.objects.filter(order__in=orders)
    summary = orders.aggregate(orders=Count("id"), revenue=Sum("total", default=0))
    units = items.aggregate(units=Sum("quantity", default=0))["units"]
    totals = {
        row["date"]: row["revenue"]
        for row in orders.order_by().annotate(date=TruncDate("created_at"))
        .values("date").annotate(revenue=Sum("total"))
    }
    trend = [
        {"label": date.strftime("%m-%d"), "value": f"{totals.get(date, 0):.2f}"}
        for date in (start + timedelta(days=offset) for offset in range(days))
    ]
    line_revenue = ExpressionWrapper(
        F("unit_price") * F("quantity"),
        output_field=DecimalField(max_digits=12, decimal_places=2),
    )
    categories = list(
        items.values("category_name").annotate(value=Sum(line_revenue)).order_by("-value", "category_name")
    )
    top_products = list(
        items.values("product_name").annotate(value=Sum("quantity")).order_by("-value", "product_name")[:5]
    )
    return JsonResponse({
        "summary": {"orders": summary["orders"], "revenue": f'{summary["revenue"]:.2f}', "units": units},
        "trend": trend, "categories": categories, "top_products": top_products,
    })
