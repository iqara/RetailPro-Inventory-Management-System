import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from inventory.models import Product, Sale, SaleItem
from inventory.views import deduct_warehouse_stock

random.seed(42)

User = get_user_model()

staff = list(
    User.objects.filter(is_active=True)
    .filter(
        Q(is_superuser=True)
        | Q(
            groups__name__in=[
                "Administrator",
                "Manager",
                "Cashier",
            ]
        )
    )
    .distinct()
)

if not staff:
    raise ValueError("No authorized staff accounts found.")


# Prevent accidental duplicate demo sales.
if Sale.objects.filter(processed_by__username="retailpro_demo").exists():
    raise ValueError("Demo sales have already been generated.")


created_sales = 0
total_revenue = Decimal("0.00")
total_units_sold = 0

now = timezone.now()


with transaction.atomic():
    # Disabled account identifies generated demonstration sales.
    demo_user, created = User.objects.get_or_create(
        username="retailpro_demo",
        defaults={"is_active": False},
    )

    if not created:
        raise ValueError("Demo account already exists.")

    demo_user.set_unusable_password()
    demo_user.save(update_fields=["password"])

    for index in range(60):
        available_products = list(
            Product.objects.select_for_update().filter(quantity__gte=10)
        )

        if not available_products:
            break

        number_of_items = min(
            random.randint(1, 4),
            len(available_products),
        )

        selected_products = random.sample(
            available_products,
            number_of_items,
        )

        payment_method = random.choices(
            ["CASH", "MPESA", "CARD"],
            weights=[30, 55, 15],
            k=1,
        )[0]

        sale = Sale.objects.create(
            total_amount=Decimal("0.00"),
            payment_method=payment_method,
            processed_by=demo_user,
        )

        total = Decimal("0.00")

        for product in selected_products:
            quantity = random.randint(
                1,
                min(3, product.quantity - 5),
            )

            subtotal = product.price * quantity

            # Use existing warehouse deduction logic.
            deduct_warehouse_stock(product, quantity)

            updated = Product.objects.filter(
                pk=product.pk,
                quantity__gte=quantity,
            ).update(quantity=F("quantity") - quantity)

            if updated != 1:
                raise ValueError(f"Unable to deduct stock for {product.name}")

            SaleItem.objects.create(
                sale=sale,
                product=product,
                quantity=quantity,
                unit_price=product.price,
                subtotal=subtotal,
            )

            total += subtotal
            total_units_sold += quantity

        # Spread transactions across the past 30 days.
        sale_date = now - timedelta(
            days=random.randint(0, 29),
            minutes=random.randint(0, 720),
        )

        Sale.objects.filter(pk=sale.pk).update(
            total_amount=total,
            date=sale_date,
        )

        total_revenue += total
        created_sales += 1


print("\nDEMO SALES GENERATED SUCCESSFULLY")
print("-" * 45)

print(f"New sales: {created_sales}")
print(f"Products sold: {total_units_sold}")
print(f"Demo revenue: KSh {total_revenue:,.2f}")
print(f"Total system sales: {Sale.objects.count()}")
