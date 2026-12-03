from django.conf import settings
from django.db import models


class Supplier(models.Model):
    name = models.CharField(max_length=150)
    contact_person = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    date_added = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["name"]  # noqa: RUF012


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=100)

    category_ref = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="products"
    )

    quantity = models.IntegerField(default=0)

    price = models.DecimalField(max_digits=10, decimal_places=2)

    date_added = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Sale(models.Model):
    PAYMENT_METHODS = [  # noqa: RUF012
        ("CASH", "Cash"),
        ("MPESA", "M-Pesa"),
        ("CARD", "Card"),
    ]

    date = models.DateTimeField(auto_now_add=True)

    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    payment_method = models.CharField(
        max_length=10, choices=PAYMENT_METHODS, default="CASH"
    )

    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="processed_sales",
    )

    def __str__(self):
        return f"Sale #{self.id}"


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="items")

    product = models.ForeignKey(Product, on_delete=models.PROTECT)

    quantity = models.PositiveIntegerField()

    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    subtotal = models.DecimalField(max_digits=12, decimal_places=2)

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"


class Customer(models.Model):
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    date_added = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["name"]  # noqa: RUF012


# ==========================================
# WAREHOUSE MANAGEMENT
# ==========================================


class Warehouse(models.Model):
    name = models.CharField(max_length=150, unique=True)

    location = models.CharField(max_length=200)

    manager = models.CharField(max_length=100, blank=True)

    phone = models.CharField(max_length=20, blank=True)

    description = models.TextField(blank=True)

    date_added = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["name"]  # noqa: RUF012


# ==========================================
# WAREHOUSE STOCK MANAGEMENT
# ==========================================


class WarehouseStock(models.Model):
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name="stocks"
    )

    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="warehouse_stocks"
    )

    quantity = models.PositiveIntegerField(default=0)

    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("warehouse", "product")
        ordering = ["warehouse__name", "product__name"]  # noqa: RUF012

    def __str__(self):
        return f"{self.product.name} - {self.warehouse.name}"


class StockMovement(models.Model):
    MOVEMENT_TYPES = [  # noqa: RUF012
        ("RECEIVE", "Stock Received"),
        ("TRANSFER", "Stock Transfer"),
    ]

    movement_type = models.CharField(max_length=20, choices=MOVEMENT_TYPES)

    product = models.ForeignKey(Product, on_delete=models.PROTECT)

    from_warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="outgoing_movements",
        null=True,
        blank=True,
    )

    to_warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name="incoming_movements"
    )

    quantity = models.PositiveIntegerField()

    date = models.DateTimeField(auto_now_add=True)

    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date"]  # noqa: RUF012

    def __str__(self):
        return f"{self.movement_type} - {self.product.name}"


class BusinessSettings(models.Model):
    business_name = models.CharField(max_length=150, default="RetailPro")

    email = models.EmailField(blank=True)

    phone = models.CharField(max_length=30, blank=True)

    address = models.TextField(blank=True)

    def __str__(self):
        return self.business_name
