import uuid

from django.db import models


class Category(models.Model):
    name = models.CharField("分类名称", max_length=40)
    slug = models.SlugField(unique=True)

    class Meta:
        ordering = ("id",)
        verbose_name = "商品分类"
        verbose_name_plural = "商品分类"

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    name = models.CharField("商品名称", max_length=100)
    slug = models.SlugField(unique=True)
    description = models.TextField("商品描述")
    price = models.DecimalField("单价", max_digits=9, decimal_places=2)
    stock = models.PositiveIntegerField("库存", default=0)
    image = models.CharField("演示图片文件名", max_length=120, blank=True)
    active = models.BooleanField("上架", default=True)

    class Meta:
        ordering = ("id",)
        verbose_name = "商品"
        verbose_name_plural = "商品"
        constraints = [models.CheckConstraint(condition=models.Q(price__gt=0), name="product_price_positive")]

    def __str__(self):
        return self.name


class CartSubmission(models.Model):
    token = models.UUIDField(primary_key=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Order(models.Model):
    class Status(models.TextChoices):
        PLACED = "placed", "已下单"
        COMPLETED = "completed", "已完成"

    number = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    customer_name = models.CharField("收件人", max_length=50)
    address = models.CharField("配送地址", max_length=180)
    total = models.DecimalField("订单金额", max_digits=12, decimal_places=2)
    status = models.CharField("状态", max_length=16, choices=Status.choices, default=Status.PLACED)
    created_at = models.DateTimeField("下单时间", auto_now_add=True, db_index=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "订单"
        verbose_name_plural = "订单"

    def __str__(self):
        return str(self.number)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, null=True, blank=True)
    product_name = models.CharField("商品名称快照", max_length=100)
    category_name = models.CharField("分类名称快照", max_length=40)
    unit_price = models.DecimalField("下单单价", max_digits=9, decimal_places=2)
    quantity = models.PositiveIntegerField("数量")

    @property
    def subtotal(self):
        return self.unit_price * self.quantity
