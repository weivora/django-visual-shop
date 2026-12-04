from datetime import timedelta
from decimal import Decimal
from random import Random
from uuid import NAMESPACE_URL, uuid5

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from shop.models import Category, Order, OrderItem, Product


class Command(BaseCommand):
    help = "添加虚构商品和近 30 天的演示订单。重复执行不会覆盖已存在的记录。"

    @transaction.atomic
    def handle(self, *args, **options):
        products = []
        for slug, name, category_slug, category_name, price, stock, description in [
            ("lamp", "柔光桌灯", "lighting", "桌面照明", "169.00", 24, "柔和的光线适合阅读与书写，简洁的灯身容易融入居家桌面。"),
            ("mug", "白釉陶瓷杯", "homeware", "家居器物", "59.00", 48, "圆润厚实的陶瓷杯，适合忙碌时的一杯咖啡或茶。"),
            ("notebook", "日光笔记本", "stationery", "纸品文具", "39.00", 60, "轻巧好携带的笔记本，用来记清单、做计划或收集灵感。"),
            ("plant", "桌面多肉盆栽", "homeware", "家居器物", "49.00", 33, "让工作桌多一点绿意，适合放在通风且有散射光的位置。"),
        ]:
            category, _ = Category.objects.get_or_create(slug=category_slug, defaults={"name": category_name})
            product, _ = Product.objects.get_or_create(slug=slug, defaults={
                "name": name, "category": category, "price": Decimal(price), "stock": stock,
                "description": description, "image": f"{slug}.jpg",
            })
            products.append(product)

        rng = Random(17)
        now = timezone.now()
        created_orders = 0
        for index in range(62):
            selected = rng.sample(products, rng.randint(1, 3))
            lines = [(product, rng.randint(1, 3)) for product in selected]
            days_ago = rng.randrange(30)
            order, created = Order.objects.get_or_create(
                number=uuid5(NAMESPACE_URL, f"qiwujishop:demo-order:{index}"),
                defaults={
                    "customer_name": "演示用户", "address": "演示地址",
                    "status": Order.Status.COMPLETED,
                    "total": sum(product.price * quantity for product, quantity in lines),
                },
            )
            if created:
                Order.objects.filter(pk=order.pk).update(created_at=now - timedelta(days=days_ago))
                OrderItem.objects.bulk_create([
                    OrderItem(
                        order=order, product=product, product_name=product.name,
                        category_name=product.category.name, unit_price=product.price, quantity=quantity,
                    )
                    for product, quantity in lines
                ])
                created_orders += 1
        self.stdout.write(self.style.SUCCESS(f"演示数据已就绪，本次新增 {created_orders} 笔订单。"))
