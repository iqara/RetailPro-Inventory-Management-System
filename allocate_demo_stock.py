from django.db import transaction
from django.db.models import Sum, F

from inventory.models import Product, Warehouse, WarehouseStock


warehouse_distribution = [
    ("Main Warehouse", 45),
    ("Branch Warehouse", 25),
    ("Quantum Warehouse", 15),
    ("United Warehouses Ltd", 15),
]

allocated_units = 0
allocated_products = 0
skipped_products = []


with transaction.atomic():
    warehouses = [
        (Warehouse.objects.get(name=name), percentage)
        for name, percentage in warehouse_distribution
    ]

    for product in Product.objects.select_for_update().all():
        existing_stock = (
            WarehouseStock.objects.filter(product=product).aggregate(
                total=Sum("quantity")
            )["total"]
            or 0
        )

        if existing_stock > product.quantity:
            skipped_products.append(product.name)
            continue

        available = product.quantity - existing_stock

        if available <= 0:
            continue

        allocations = [
            available * percentage // 100 for warehouse, percentage in warehouses
        ]

        # Assign rounding remainder to Main Warehouse.
        allocations[0] += available - sum(allocations)

        for (warehouse, percentage), quantity in zip(warehouses, allocations):
            if quantity <= 0:
                continue

            stock, created = WarehouseStock.objects.get_or_create(
                warehouse=warehouse,
                product=product,
                defaults={"quantity": 0},
            )

            WarehouseStock.objects.filter(pk=stock.pk).update(
                quantity=F("quantity") + quantity
            )

            allocated_units += quantity

        allocated_products += 1


print("\nWAREHOUSE ALLOCATION COMPLETED")
print("-" * 45)

print(f"Products allocated: {allocated_products}")
print(f"Total units allocated: {allocated_units}")

print("\nWAREHOUSE SUMMARY")
print("-" * 45)

for warehouse, percentage in warehouses:
    total = (
        WarehouseStock.objects.filter(warehouse=warehouse).aggregate(
            total=Sum("quantity")
        )["total"]
        or 0
    )

    product_count = WarehouseStock.objects.filter(
        warehouse=warehouse,
        quantity__gt=0,
    ).count()

    print(f"{warehouse.name}: {total} units across {product_count} products")


print("\nSTOCK RECONCILIATION")
print("-" * 45)

mismatches = 0

for product in Product.objects.all():
    warehouse_total = (
        WarehouseStock.objects.filter(product=product).aggregate(total=Sum("quantity"))[
            "total"
        ]
        or 0
    )

    if warehouse_total != product.quantity:
        mismatches += 1

        print(
            f"Mismatch: {product.name} | "
            f"Product: {product.quantity} | "
            f"Warehouses: {warehouse_total}"
        )

if mismatches == 0:
    print("All product and warehouse quantities match.")
else:
    print(f"Products requiring reconciliation: {mismatches}")

if skipped_products:
    print("\nSkipped products requiring manual review:")

    for name in skipped_products:
        print(f"- {name}")
