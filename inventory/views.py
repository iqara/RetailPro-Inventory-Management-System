import json
from datetime import date, datetime, timedelta
from decimal import Decimal
from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required  # noqa: F401
from django.contrib.auth.views import LoginView, LogoutView
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Sum
from django.db.models.functions import TruncDate
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST  # noqa: F401
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .decorators import role_required
from .forms import (
    BusinessSettingsForm,
    CategoryForm,
    CustomerForm,
    ProductForm,
    StockReceiveForm,
    StockTransferForm,
    SupplierForm,
    WarehouseForm,
    WarehouseStockForm,
)
from .models import (
    BusinessSettings,
    Category,
    Customer,
    Product,
    Sale,
    SaleItem,
    StockMovement,
    Supplier,
    Warehouse,
    WarehouseStock,
)


@role_required("Administrator", "Manager", "Cashier")
def home(request):

    products = Product.objects.all().order_by("-id")[:10]

    total_products = Product.objects.count()

    total_stock = Product.objects.aggregate(total=Sum("quantity"))["total"] or 0

    low_stock = Product.objects.filter(quantity__lte=5).count()

    # Check whether the user can view financial information
    can_view_financials = (
        request.user.is_superuser
        or request.user.groups.filter(name__in=["Administrator", "Manager"]).exists()
    )

    context = {
        "products": products,
        "total_products": total_products,
        "total_stock": total_stock,
        "low_stock": low_stock,
        "can_view_financials": can_view_financials,
    }

    # Calculate inventory value only for authorized users
    if can_view_financials:
        stock_value_expression = ExpressionWrapper(
            F("quantity") * F("price"),
            output_field=DecimalField(max_digits=20, decimal_places=2),
        )

        inventory_value = (
            Product.objects.aggregate(total=Sum(stock_value_expression))["total"] or 0
        )

        context["inventory_value"] = inventory_value

    return render(request, "inventory/home.html", context)


from django.db.models import Q


# VIEW ALL PRODUCTS AND SEARCH
@role_required("Administrator", "Manager", "Cashier")
def product_list(request):

    query = request.GET.get("search", "").strip()

    products = Product.objects.all().order_by("-id")

    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(category__icontains=query)
        )

    context = {
        "products": products,
        "query": query,
    }

    return render(request, "inventory/product_list.html", context)


# ADD NEW PRODUCT
@role_required("Administrator", "Manager")
def add_product(request):

    if request.method == "POST":
        form = ProductForm(request.POST)

        if form.is_valid():
            form.save()

            return redirect("product_list")

    else:
        form = ProductForm()

    return render(
        request,
        "inventory/product_form.html",
        {"form": form, "title": "Add New Product"},
    )


# EDIT PRODUCT
@role_required("Administrator", "Manager")
def edit_product(request, product_id):

    product = get_object_or_404(Product, id=product_id)

    if request.method == "POST":
        form = ProductForm(request.POST, instance=product)

        if form.is_valid():
            form.save()

            return redirect("product_list")

    else:
        form = ProductForm(instance=product)

    return render(
        request, "inventory/product_form.html", {"form": form, "title": "Edit Product"}
    )


# DELETE PRODUCT
@role_required("Administrator")
def delete_product(request, product_id):

    product = get_object_or_404(Product, id=product_id)

    if request.method == "POST":
        product.delete()

        return redirect("product_list")

    return render(request, "inventory/product_delete.html", {"product": product})


@role_required("Administrator", "Manager", "Cashier")
def category_list(request):

    query = request.GET.get("search", "").strip()

    categories = Category.objects.all().order_by("name")

    if query:
        categories = categories.filter(
            Q(category_ref__name__icontains=query) | Q(description__icontains=query)
        )

    return render(
        request,
        "inventory/category_list.html",
        {
            "categories": categories,
            "query": query,
        },
    )


@role_required("Administrator", "Manager")
def add_category(request):

    if request.method == "POST":
        form = CategoryForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("category_list")

    else:
        form = CategoryForm()

    return render(
        request,
        "inventory/category_form.html",
        {"form": form, "title": "Add New Category"},
    )


@role_required("Administrator", "Manager")
def edit_category(request, category_id):

    category = get_object_or_404(Category, id=category_id)

    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category)

        if form.is_valid():
            form.save()
            return redirect("category_list")

    else:
        form = CategoryForm(instance=category)

    return render(
        request,
        "inventory/category_form.html",
        {"form": form, "title": "Edit Category"},
    )


@role_required("Administrator")
def delete_category(request, category_id):

    category = get_object_or_404(Category, id=category_id)

    if request.method == "POST":
        category.delete()
        return redirect("category_list")

    return render(request, "inventory/category_delete.html", {"category": category})


@role_required("Administrator", "Manager", "Cashier")
def pos(request):
    products = (
        Product.objects.filter(quantity__gt=0)
        .select_related("category_ref")
        .order_by("name")
    )

    return render(request, "inventory/pos.html", {"products": products})


def deduct_warehouse_stock(product, quantity):
    """
    Automatically deduct sold products from warehouse stock.

    Main Warehouse is used first.
    Other warehouses are used if more stock is needed.
    """

    warehouse_stocks = list(
        WarehouseStock.objects.select_for_update()
        .filter(product=product, quantity__gt=0)
        .select_related("warehouse")
        .order_by("warehouse__name", "id")
    )

    total_warehouse_stock = sum(stock.quantity for stock in warehouse_stocks)

    if total_warehouse_stock > product.quantity:
        raise ValueError(
            f"Stock reconciliation required for {product.name}. "
            "Warehouse stock exceeds product stock."
        )

    if quantity > total_warehouse_stock:
        raise ValueError(
            f"Not enough warehouse stock for {product.name}. "
            f"Available in warehouses: {total_warehouse_stock}"
        )

    # Main Warehouse first, then other warehouses
    warehouse_stocks.sort(
        key=lambda stock: (
            stock.warehouse.name.strip().lower() != "main warehouse",
            stock.warehouse.name.lower(),
            stock.id,
        )
    )

    remaining = quantity

    for stock in warehouse_stocks:
        if remaining == 0:
            break

        deduction = min(stock.quantity, remaining)

        updated = WarehouseStock.objects.filter(
            pk=stock.pk, quantity__gte=deduction
        ).update(quantity=F("quantity") - deduction)

        if updated != 1:
            raise ValueError(f"Unable to update warehouse stock for {product.name}.")

        remaining -= deduction

    if remaining > 0:
        raise ValueError(f"Insufficient warehouse stock for {product.name}.")


@role_required("Administrator", "Manager", "Cashier")
def process_sale(request):
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"success": False, "message": "Invalid checkout data."}, status=400
        )

    if not isinstance(data, dict):
        return JsonResponse(
            {"success": False, "message": "Invalid checkout data."}, status=400
        )

    items = data.get("items", [])
    payment_method = data.get("payment_method", "CASH")

    valid_methods = ["CASH", "MPESA", "CARD"]

    if payment_method not in valid_methods:
        return JsonResponse(
            {"success": False, "message": "Invalid payment method."}, status=400
        )

    if not isinstance(items, list) or not items:
        return JsonResponse(
            {"success": False, "message": "Your cart is empty."}, status=400
        )

    quantities = {}

    for item in items:
        if not isinstance(item, dict):
            return JsonResponse(
                {"success": False, "message": "Invalid cart item."}, status=400
            )

        product_id = item.get("id")
        quantity = item.get("quantity")

        if (
            type(product_id) is not int
            or product_id <= 0
            or type(quantity) is not int
            or quantity <= 0
        ):
            return JsonResponse(
                {"success": False, "message": "Invalid product or quantity."},
                status=400,
            )

        quantities[product_id] = quantities.get(product_id, 0) + quantity

    try:
        with transaction.atomic():
            products = {
                product.id: product
                for product in Product.objects.select_for_update()
                .filter(id__in=quantities.keys())
                .order_by("id")
            }

            if len(products) != len(quantities):
                raise ValueError("A product no longer exists.")

            total = Decimal("0.00")
            sale_lines = []

            # Validate all products before deducting stock.
            for product_id, quantity in quantities.items():
                product = products[product_id]

                if product.quantity < quantity:
                    raise ValueError(f"Not enough stock for {product.name}.")

                subtotal = product.price * quantity

                total += subtotal

                sale_lines.append((product, quantity, subtotal))

            # Deduct warehouse allocations and product totals.
            for product, quantity, subtotal in sale_lines:
                deduct_warehouse_stock(product, quantity)

                updated = Product.objects.filter(
                    id=product.id, quantity__gte=quantity
                ).update(quantity=F("quantity") - quantity)

                if updated != 1:
                    raise ValueError(
                        f"Insufficient stock for {product.name}. Please retry."
                    )

            # Create the sale.
            sale = Sale.objects.create(
                total_amount=total,
                payment_method=payment_method,
                processed_by=request.user,
            )

            # Create receipt items.
            for product, quantity, subtotal in sale_lines:
                SaleItem.objects.create(
                    sale=sale,
                    product=product,
                    quantity=quantity,
                    unit_price=product.price,
                    subtotal=subtotal,
                )

    except ValueError as error:
        return JsonResponse({"success": False, "message": str(error)}, status=409)

    except Exception:  # noqa: BLE001
        return JsonResponse(
            {
                "success": False,
                "message": ("Checkout could not be completed. Please try again."),
            },
            status=500,
        )

    return JsonResponse(
        {
            "success": True,
            "message": "Sale completed successfully!",
            "sale_id": sale.id,
            "total": str(sale.total_amount),
            "receipt_url": f"/pos/receipt/{sale.id}/",
        }
    )


@role_required("Administrator", "Manager", "Cashier")
def sale_receipt(request, sale_id):
    sale = get_object_or_404(
        Sale.objects.prefetch_related("items__product"), id=sale_id
    )

    can_view_all_receipts = (
        request.user.is_superuser
        or request.user.groups.filter(name__in=["Administrator", "Manager"]).exists()
    )

    if not can_view_all_receipts:  # noqa: SIM102
        if sale.processed_by_id != request.user.id:
            raise PermissionDenied("You do not have permission to access this receipt.")

    return render(request, "inventory/receipt.html", {"sale": sale})


@role_required("Administrator", "Manager")
def sales_list(request):

    # Retrieve all completed sales
    sales = Sale.objects.all().order_by("-date")

    # Search by receipt number
    search_query = request.GET.get("search", "").strip()

    if search_query:
        if search_query.isdigit():
            sales = sales.filter(id=int(search_query))
        else:
            sales = sales.none()

    # Filter by payment method
    payment_filter = request.GET.get("payment", "")

    if payment_filter in ["CASH", "MPESA", "CARD"]:
        sales = sales.filter(payment_method=payment_filter)

    # Filter by date
    date_filter = request.GET.get("date", "")

    if date_filter:
        try:
            selected_date = datetime.strptime(date_filter, "%Y-%m-%d").date()

            sales = sales.filter(date__date=selected_date)

        except ValueError:
            pass

    # Statistics across all recorded sales
    all_sales = Sale.objects.all()

    total_revenue = all_sales.aggregate(total=Sum("total_amount"))["total"] or 0

    total_transactions = all_sales.count()

    today = timezone.localdate()

    todays_revenue = (
        all_sales.filter(date__date=today).aggregate(total=Sum("total_amount"))["total"]
        or 0
    )

    context = {
        "sales": sales,
        "total_revenue": total_revenue,
        "total_transactions": total_transactions,
        "todays_revenue": todays_revenue,
        "search_query": search_query,
        "payment_filter": payment_filter,
        "date_filter": date_filter,
    }

    return render(request, "inventory/sales.html", context)


# ==========================================
# SUPPLIERS MANAGEMENT
# ==========================================


@role_required("Administrator", "Manager")
def supplier_list(request):

    search_query = request.GET.get("search", "").strip()

    suppliers = Supplier.objects.all()

    if search_query:
        suppliers = suppliers.filter(
            Q(name__icontains=search_query)
            | Q(contact_person__icontains=search_query)
            | Q(phone__icontains=search_query)
        )

    context = {
        "suppliers": suppliers,
        "search_query": search_query,
        "total_suppliers": Supplier.objects.count(),
    }

    return render(request, "inventory/supplier_list.html", context)


@role_required("Administrator", "Manager")
def supplier_create(request):

    if request.method == "POST":
        form = SupplierForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("supplier_list")

    else:
        form = SupplierForm()

    return render(
        request,
        "inventory/supplier_form.html",
        {"form": form, "title": "Add New Supplier"},
    )


@role_required("Administrator", "Manager")
def supplier_update(request, pk):

    supplier = get_object_or_404(Supplier, pk=pk)

    if request.method == "POST":
        form = SupplierForm(request.POST, instance=supplier)

        if form.is_valid():
            form.save()
            return redirect("supplier_list")

    else:
        form = SupplierForm(instance=supplier)

    return render(
        request,
        "inventory/supplier_form.html",
        {"form": form, "title": "Edit Supplier"},
    )


@role_required("Administrator")
def supplier_delete(request, pk):

    supplier = get_object_or_404(Supplier, pk=pk)

    if request.method == "POST":
        supplier.delete()
        return redirect("supplier_list")

    return render(request, "inventory/supplier_delete.html", {"supplier": supplier})


# ==========================================
# CUSTOMERS MANAGEMENT
# ==========================================


@role_required("Administrator", "Manager", "Cashier")
def customer_list(request):

    search_query = request.GET.get("search", "").strip()

    customers = Customer.objects.all()

    if search_query:
        customers = customers.filter(
            Q(name__icontains=search_query)
            | Q(phone__icontains=search_query)
            | Q(email__icontains=search_query)
        )

    context = {
        "customers": customers,
        "search_query": search_query,
        "total_customers": Customer.objects.count(),
    }

    return render(request, "inventory/customer_list.html", context)


@role_required("Administrator", "Manager", "Cashier")
def customer_create(request):

    if request.method == "POST":
        form = CustomerForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("customer_list")

    else:
        form = CustomerForm()

    return render(
        request,
        "inventory/customer_form.html",
        {"form": form, "title": "Add New Customer"},
    )


@role_required("Administrator", "Manager")
def customer_update(request, pk):

    customer = get_object_or_404(Customer, pk=pk)

    if request.method == "POST":
        form = CustomerForm(request.POST, instance=customer)

        if form.is_valid():
            form.save()
            return redirect("customer_list")

    else:
        form = CustomerForm(instance=customer)

    return render(
        request,
        "inventory/customer_form.html",
        {"form": form, "title": "Edit Customer"},
    )


@role_required("Administrator")
def customer_delete(request, pk):

    customer = get_object_or_404(Customer, pk=pk)

    if request.method == "POST":
        customer.delete()
        return redirect("customer_list")

    return render(request, "inventory/customer_delete.html", {"customer": customer})


# ==========================================
# WAREHOUSE MANAGEMENT
# ==========================================


@role_required("Administrator", "Manager")
def warehouse_list(request):

    search_query = request.GET.get("search", "").strip()

    warehouses = Warehouse.objects.all()

    if search_query:
        warehouses = warehouses.filter(
            Q(name__icontains=search_query)
            | Q(location__icontains=search_query)
            | Q(manager__icontains=search_query)
        )

    context = {
        "warehouses": warehouses,
        "search_query": search_query,
        "total_warehouses": Warehouse.objects.count(),
    }

    return render(request, "inventory/warehouse_list.html", context)


@role_required("Administrator", "Manager")
def warehouse_create(request):

    if request.method == "POST":
        form = WarehouseForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("warehouse_list")

    else:
        form = WarehouseForm()

    return render(
        request,
        "inventory/warehouse_form.html",
        {"form": form, "title": "Add New Warehouse"},
    )


@role_required("Administrator", "Manager")
def warehouse_update(request, pk):

    warehouse = get_object_or_404(Warehouse, pk=pk)

    if request.method == "POST":
        form = WarehouseForm(request.POST, instance=warehouse)

        if form.is_valid():
            form.save()
            return redirect("warehouse_list")

    else:
        form = WarehouseForm(instance=warehouse)

    return render(
        request,
        "inventory/warehouse_form.html",
        {"form": form, "title": "Edit Warehouse"},
    )


@role_required("Administrator")
def warehouse_delete(request, pk):

    warehouse = get_object_or_404(Warehouse, pk=pk)

    if request.method == "POST":
        warehouse.delete()

        return redirect("warehouse_list")

    return render(request, "inventory/warehouse_delete.html", {"warehouse": warehouse})


@role_required("Administrator", "Manager")
def warehouse_stock_list(request):
    stocks = WarehouseStock.objects.select_related("warehouse", "product").all()

    return render(request, "inventory/warehouse_stock_list.html", {"stocks": stocks})


@role_required("Administrator", "Manager")
def warehouse_stock_allocate(request):
    if request.method == "POST":
        form = WarehouseStockForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                warehouse = form.cleaned_data["warehouse"]

                product = Product.objects.select_for_update().get(
                    pk=form.cleaned_data["product"].pk
                )

                quantity = form.cleaned_data["quantity"]

                existing = (
                    WarehouseStock.objects.filter(product=product).aggregate(
                        total=Sum("quantity")
                    )["total"]
                    or 0
                )

                if existing + quantity > product.quantity:
                    form.add_error(
                        "quantity",
                        "Allocation exceeds the product's available unallocated stock.",
                    )

                elif WarehouseStock.objects.filter(
                    warehouse=warehouse, product=product
                ).exists():
                    form.add_error(
                        "warehouse",
                        "This product already has a stock record "
                        "in the selected warehouse.",
                    )

                else:
                    WarehouseStock.objects.create(
                        warehouse=warehouse, product=product, quantity=quantity
                    )

                    messages.success(request, "Warehouse stock allocated successfully.")

                    return redirect("warehouse_stock_list")
    else:
        form = WarehouseStockForm()

    return render(request, "inventory/warehouse_stock_form.html", {"form": form})


@role_required("Administrator", "Manager")
def stock_receive(request):

    if request.method == "POST":
        form = StockReceiveForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                product = Product.objects.select_for_update().get(
                    pk=form.cleaned_data["product"].pk
                )

                warehouse = form.cleaned_data["warehouse"]
                quantity = form.cleaned_data["quantity"]
                notes = form.cleaned_data["notes"]

                stock, created = WarehouseStock.objects.get_or_create(  # noqa: RUF059
                    warehouse=warehouse, product=product, defaults={"quantity": 0}
                )

                WarehouseStock.objects.filter(pk=stock.pk).update(
                    quantity=F("quantity") + quantity
                )

                Product.objects.filter(pk=product.pk).update(
                    quantity=F("quantity") + quantity
                )

                StockMovement.objects.create(
                    movement_type="RECEIVE",
                    product=product,
                    to_warehouse=warehouse,
                    quantity=quantity,
                    notes=notes,
                )

            messages.success(request, "Stock received successfully.")

            return redirect("warehouse_stock_list")

    else:
        form = StockReceiveForm()

    return render(
        request,
        "inventory/stock_movement_form.html",
        {"form": form, "title": "Receive Stock"},
    )


@role_required("Administrator", "Manager")
def stock_transfer(request):

    if request.method == "POST":
        form = StockTransferForm(request.POST)

        if form.is_valid():
            product = form.cleaned_data["product"]
            source = form.cleaned_data["from_warehouse"]
            destination = form.cleaned_data["to_warehouse"]
            quantity = form.cleaned_data["quantity"]
            notes = form.cleaned_data["notes"]

            with transaction.atomic():
                product = Product.objects.select_for_update().get(pk=product.pk)

                source_stock = WarehouseStock.objects.filter(
                    warehouse=source, product=product
                ).first()

                if source_stock is None or source_stock.quantity < quantity:
                    form.add_error(
                        "quantity", "Not enough stock in the source warehouse."
                    )

                else:
                    WarehouseStock.objects.filter(pk=source_stock.pk).update(
                        quantity=F("quantity") - quantity
                    )

                    destination_stock, created = WarehouseStock.objects.get_or_create(  # noqa: RUF059
                        warehouse=destination, product=product, defaults={"quantity": 0}
                    )

                    WarehouseStock.objects.filter(pk=destination_stock.pk).update(
                        quantity=F("quantity") + quantity
                    )

                    StockMovement.objects.create(
                        movement_type="TRANSFER",
                        product=product,
                        from_warehouse=source,
                        to_warehouse=destination,
                        quantity=quantity,
                        notes=notes,
                    )

                    messages.success(request, "Stock transferred successfully.")

                    return redirect("warehouse_stock_list")

    else:
        form = StockTransferForm()

    return render(
        request,
        "inventory/stock_movement_form.html",
        {"form": form, "title": "Transfer Stock"},
    )


# ==========================================
# WAREHOUSE INVENTORY DASHBOARD
# ==========================================


@role_required("Administrator", "Manager")
def warehouse_dashboard(request):

    # REPORTING PERIOD FILTER
    selected_period = request.GET.get("period", "all")

    valid_periods = {"all", "today", "7days", "month", "year"}

    if selected_period not in valid_periods:
        selected_period = "all"

    today = timezone.localdate()

    # Start with all sales
    filtered_sales = Sale.objects.all()

    if selected_period == "today":
        filtered_sales = filtered_sales.filter(date__date=today)

    elif selected_period == "7days":
        start_date = today - timedelta(days=6)

        filtered_sales = filtered_sales.filter(
            date__date__gte=start_date, date__date__lte=today
        )

    elif selected_period == "month":
        filtered_sales = filtered_sales.filter(
            date__year=today.year, date__month=today.month
        )

    elif selected_period == "year":
        filtered_sales = filtered_sales.filter(date__year=today.year)

    search_query = request.GET.get("search", "").strip()

    # Total registered warehouses
    total_warehouses = Warehouse.objects.count()

    # Total registered products
    total_products = Product.objects.count()

    # Actual product stock total
    total_stock_units = Product.objects.aggregate(total=Sum("quantity"))["total"] or 0

    # Total allocated warehouse stock
    allocated_stock_units = (
        WarehouseStock.objects.aggregate(total=Sum("quantity"))["total"] or 0
    )

    # Products with fewer than 10 units
    low_stock_products = Product.objects.filter(quantity__lt=10).order_by(
        "quantity", "name"
    )

    low_stock_count = low_stock_products.count()

    # Recent receiving and transfers
    recent_movements = StockMovement.objects.select_related(
        "product", "from_warehouse", "to_warehouse"
    ).order_by("-date", "-id")[:10]

    # Warehouse inventory records
    warehouse_stocks = WarehouseStock.objects.select_related(
        "warehouse", "product"
    ).order_by("warehouse__name", "product__name")

    if search_query:
        warehouse_stocks = warehouse_stocks.filter(
            Q(product__name__icontains=search_query)
            | Q(warehouse__name__icontains=search_query)
        )

    # Detect products whose allocated stock
    # exceeds their current total stock.
    stock_discrepancies = (
        Product.objects.annotate(allocated_total=Sum("warehouse_stocks__quantity"))
        .filter(allocated_total__gt=F("quantity"))
        .count()
    )

    context = {
        "total_warehouses": total_warehouses,
        "total_products": total_products,
        "total_stock_units": total_stock_units,
        "allocated_stock_units": allocated_stock_units,
        "low_stock_products": low_stock_products,
        "low_stock_count": low_stock_count,
        "recent_movements": recent_movements,
        "warehouse_stocks": warehouse_stocks,
        "search_query": search_query,
        "stock_discrepancies": stock_discrepancies,
    }

    return render(request, "inventory/warehouse_dashboard.html", context)


@role_required("Administrator", "Manager")
def reports_dashboard(request):

    # REPORTING PERIOD FILTER
    selected_period = request.GET.get("period", "all")

    valid_periods = {"all", "today", "7days", "month", "year", "custom"}

    if selected_period not in valid_periods:
        selected_period = "all"

    today = timezone.localdate()

    # CUSTOM DATE RANGE INPUTS

    start_date = request.GET.get("start_date", "")
    end_date = request.GET.get("end_date", "")
    date_error = ""

    filtered_sales = Sale.objects.all()

    if selected_period == "today":
        filtered_sales = filtered_sales.filter(date__date=today)

    elif selected_period == "7days":
        start_date = today - timedelta(days=6)

        filtered_sales = filtered_sales.filter(
            date__date__gte=start_date, date__date__lte=today
        )

    elif selected_period == "month":
        filtered_sales = filtered_sales.filter(
            date__year=today.year, date__month=today.month
        )

    elif selected_period == "year":
        filtered_sales = filtered_sales.filter(date__year=today.year)

    elif selected_period == "custom":
        try:
            if not start_date or not end_date:
                raise ValueError("Both dates are required.")

            start = date.fromisoformat(start_date)
            end = date.fromisoformat(end_date)

            if start > end:
                raise ValueError("Start date cannot be after end date.")

            filtered_sales = filtered_sales.filter(date__date__range=(start, end))

        except ValueError as error:
            date_error = str(error)
            filtered_sales = filtered_sales.none()

    # =====================================
    # BUSINESS OVERVIEW
    # =====================================

    total_revenue = filtered_sales.aggregate(total=Sum("total_amount"))["total"] or 0
    total_sales = filtered_sales.count()

    products_sold = (
        SaleItem.objects.filter(sale__in=filtered_sales).aggregate(
            total=Sum("quantity")
        )["total"]
        or 0
    )

    stock_value = ExpressionWrapper(
        F("quantity") * F("price"),
        output_field=DecimalField(max_digits=20, decimal_places=2),
    )

    inventory_value = Product.objects.aggregate(total=Sum(stock_value))["total"] or 0

    # =====================================
    # DAILY SALES
    # =====================================

    today = timezone.localdate()

    daily_revenue = (
        Sale.objects.filter(date__date=today).aggregate(total=Sum("total_amount"))[
            "total"
        ]
        or 0
    )

    daily_sales = Sale.objects.filter(date__date=today).count()

    # =====================================
    # MONTHLY SALES
    # =====================================

    monthly_revenue = (
        Sale.objects.filter(date__year=today.year, date__month=today.month).aggregate(
            total=Sum("total_amount")
        )["total"]
        or 0
    )

    monthly_sales = Sale.objects.filter(
        date__year=today.year, date__month=today.month
    ).count()

    # =====================================
    # BEST-SELLING PRODUCTS
    # =====================================

    best_selling_products = list(
        SaleItem.objects.values("product__name")
        .annotate(total_quantity=Sum("quantity"), total_revenue=Sum("subtotal"))
        .order_by("-total_quantity")[:5]
    )

    # Daily revenue for the sales chart
    sales_chart_data = (
        filtered_sales.annotate(sale_day=TruncDate("date"))
        .values("sale_day")
        .annotate(revenue=Sum("total_amount"))
        .order_by("sale_day")
    )

    sales_chart_labels = [
        item["sale_day"].strftime("%d %b %Y") for item in sales_chart_data
    ]

    sales_chart_values = [float(item["revenue"]) for item in sales_chart_data]

    # PAYMENT METHOD ANALYTICS
    payment_summary = (
        filtered_sales.values("payment_method")
        .annotate(total_sales=Count("id"), total_revenue=Sum("total_amount"))
        .order_by("payment_method")
    )

    payment_labels = []
    payment_values = []

    for payment in payment_summary:
        payment_labels.append(payment["payment_method"])
        payment_values.append(payment["total_sales"])

        # INVENTORY ANALYTICS

    # Products with zero stock
    out_of_stock = Product.objects.filter(quantity__lte=0).count()

    # Products with low stock (1 to 10)
    low_stock = Product.objects.filter(quantity__gt=0, quantity__lte=10).count()

    # Products with sufficient stock
    in_stock = Product.objects.filter(quantity__gt=10).count()

    # Total registered products
    total_products = Product.objects.count()

    # STOCK BY CATEGORY ANALYTICS

    category_stock = (
        Product.objects.values("category_ref__name")
        .annotate(total_quantity=Sum("quantity"))
        .order_by("category_ref__name")
    )

    category_labels = [item["category_ref__name"] for item in category_stock]

    category_values = [item["total_quantity"] for item in category_stock]

    # WAREHOUSE STOCK DISTRIBUTION

    warehouse_stock_data = (
        WarehouseStock.objects.values("warehouse__name")
        .annotate(total_quantity=Sum("quantity"))
        .order_by("warehouse__name")
    )

    warehouse_labels = [item["warehouse__name"] for item in warehouse_stock_data]

    warehouse_values = [item["total_quantity"] for item in warehouse_stock_data]

    # =====================================
    # SEND DATA TO REPORTS PAGE
    # =====================================
    context = {
        "total_revenue": total_revenue,
        "total_sales": total_sales,
        "products_sold": products_sold,
        "inventory_value": inventory_value,
        "daily_revenue": daily_revenue,
        "daily_sales": daily_sales,
        "monthly_revenue": monthly_revenue,
        "monthly_sales": monthly_sales,
        "best_selling_products": best_selling_products,
        "sales_chart_labels": sales_chart_labels,
        "sales_chart_values": sales_chart_values,
        "payment_labels": payment_labels,
        "payment_values": payment_values,
        "out_of_stock": out_of_stock,
        "low_stock": low_stock,
        "in_stock": in_stock,
        "total_products": total_products,
        "category_labels": category_labels,
        "category_values": category_values,
        "warehouse_labels": warehouse_labels,
        "warehouse_values": warehouse_values,
        "selected_period": selected_period,
        "start_date": start_date,
        "end_date": end_date,
        "date_error": date_error,
    }

    return render(request, "inventory/reports.html", context)


# ==========================================
# EXPORT SALES REPORT TO EXCEL
# ==========================================


@role_required("Administrator", "Manager")
def export_sales_excel(request):

    # GET SELECTED REPORTING PERIOD
    selected_period = request.GET.get("period", "all")

    valid_periods = {"all", "today", "7days", "month", "year", "custom"}

    if selected_period not in valid_periods:
        selected_period = "all"

    today = timezone.localdate()

    # Start with all sales
    sales = Sale.objects.all()

    if selected_period == "today":
        sales = sales.filter(date__date=today)

    elif selected_period == "7days":
        start = today - timedelta(days=6)

        sales = sales.filter(date__date__gte=start, date__date__lte=today)

    elif selected_period == "month":
        sales = sales.filter(date__year=today.year, date__month=today.month)

    elif selected_period == "year":
        sales = sales.filter(date__year=today.year)

    elif selected_period == "custom":
        start_date = request.GET.get("start_date", "")
        end_date = request.GET.get("end_date", "")

        try:
            if not start_date or not end_date:
                raise ValueError("Both dates are required.")

            start = date.fromisoformat(start_date)
            end = date.fromisoformat(end_date)

            if start > end:
                raise ValueError("Start date cannot be after end date.")

            sales = sales.filter(date__date__range=(start, end))

        except ValueError as error:
            return HttpResponse(f"Invalid date range: {error}", status=400)

    # Show newest sales first
    sales = sales.order_by("-date")

    # Create Excel workbook
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Sales Report"

    # Report title
    worksheet.merge_cells("A1:D1")
    worksheet["A1"] = "RETAILPRO - SALES REPORT"

    worksheet["A1"].font = Font(size=16, bold=True, color="FFFFFF")

    worksheet["A1"].fill = PatternFill(
        start_color="0F172A", end_color="0F172A", fill_type="solid"
    )

    worksheet["A1"].alignment = Alignment(horizontal="center")

    # Column headings
    headers = ["Sale ID", "Date", "Payment Method", "Total Amount"]

    for column, header in enumerate(headers, start=1):
        cell = worksheet.cell(row=3, column=column, value=header)

        cell.font = Font(bold=True, color="FFFFFF")

        cell.fill = PatternFill(
            start_color="2563EB", end_color="2563EB", fill_type="solid"
        )

    # Add sales records
    for row_number, sale in enumerate(sales, start=4):
        worksheet.cell(row=row_number, column=1, value=sale.id)

        worksheet.cell(
            row=row_number,
            column=2,
            value=timezone.localtime(sale.date).strftime("%Y-%m-%d %H:%M"),
        )

        worksheet.cell(row=row_number, column=3, value=sale.payment_method)

        worksheet.cell(row=row_number, column=4, value=float(sale.total_amount))

    # Set column widths
    worksheet.column_dimensions["A"].width = 15
    worksheet.column_dimensions["B"].width = 25
    worksheet.column_dimensions["C"].width = 22
    worksheet.column_dimensions["D"].width = 20

    # Create downloadable Excel response
    response = HttpResponse(
        content_type=(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    )

    response["Content-Disposition"] = (
        'attachment; filename="RetailPro_Sales_Report.xlsx"'
    )

    workbook.save(response)

    return response


# ==========================================
# RETAILPRO - PDF SALES REPORT
# ==========================================


@role_required("Administrator", "Manager")
def export_sales_pdf(request):

    selected_period = request.GET.get("period", "all")

    valid_periods = {"all", "today", "7days", "month", "year", "custom"}

    if selected_period not in valid_periods:
        selected_period = "all"

    today = timezone.localdate()
    sales = Sale.objects.all()

    # APPLY REPORTING PERIOD FILTERS

    if selected_period == "today":
        sales = sales.filter(date__date=today)

    elif selected_period == "7days":
        start = today - timedelta(days=6)
        sales = sales.filter(date__date__range=(start, today))

    elif selected_period == "month":
        sales = sales.filter(date__year=today.year, date__month=today.month)

    elif selected_period == "year":
        sales = sales.filter(date__year=today.year)

    elif selected_period == "custom":
        start_date = request.GET.get("start_date", "")
        end_date = request.GET.get("end_date", "")

        try:
            if not start_date or not end_date:
                raise ValueError("Both dates are required.")

            start = date.fromisoformat(start_date)
            end = date.fromisoformat(end_date)

            if start > end:
                raise ValueError("Start date cannot be after end date.")

            sales = sales.filter(date__date__range=(start, end))

        except ValueError as error:
            return HttpResponse(f"Invalid date range: {error}", status=400)

    sales = sales.order_by("-date")

    # CALCULATE SUMMARY

    total_sales = sales.count()

    total_revenue = sales.aggregate(total=Sum("total_amount"))["total"] or Decimal(
        "0.00"
    )

    # CREATE PDF

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=30,
        leftMargin=30,
        topMargin=35,
        bottomMargin=35,
    )

    elements = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "RetailProTitle",
        parent=styles["Title"],
        fontSize=20,
        textColor=colors.HexColor("#0F172A"),
        alignment=TA_CENTER,
        spaceAfter=15,
    )

    elements.append(Paragraph("RETAILPRO", title_style))

    elements.append(Paragraph("Professional Sales Report", styles["Heading2"]))

    # REPORTING PERIOD

    period_names = {
        "all": "All Time",
        "today": "Today",
        "7days": "Last 7 Days",
        "month": "This Month",
        "year": "This Year",
        "custom": "Custom Date Range",
    }

    period_label = period_names[selected_period]

    if selected_period == "custom":
        period_label += f" ({start_date} to {end_date})"

    elements.append(Paragraph(f"Reporting Period: {period_label}", styles["Normal"]))

    elements.append(Spacer(1, 20))

    # SUMMARY TABLE

    summary_data = [
        ["TOTAL SALES", "TOTAL REVENUE"],
        [str(total_sales), f"KES {total_revenue:,.2f}"],
    ]

    summary_table = Table(summary_data, colWidths=[200, 200])

    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#F1F5F9")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("PADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )

    elements.append(summary_table)
    elements.append(Spacer(1, 25))

    # SALES TRANSACTIONS

    table_data = [["Sale ID", "Date", "Payment Method", "Total Amount (KES)"]]

    for sale in sales:
        sale_date = timezone.localtime(sale.date).strftime("%Y-%m-%d %H:%M")

        table_data.append(
            [str(sale.id), sale_date, sale.payment_method, f"{sale.total_amount:,.2f}"]
        )

    if total_sales == 0:
        table_data.append(["-", "No sales found", "-", "0.00"])

    sales_table = Table(table_data, colWidths=[90, 180, 160, 160], repeatRows=1)

    sales_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563EB")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [colors.white, colors.HexColor("#F8FAFC")],
                ),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#E2E8F0")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("PADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )

    elements.append(sales_table)

    # PDF FOOTER

    def add_footer(canvas, doc):
        canvas.saveState()

        canvas.setFont("Helvetica", 9)

        canvas.drawString(
            30, 20, f"Generated: {timezone.localtime().strftime('%Y-%m-%d %H:%M')}"
        )

        canvas.drawRightString(landscape(A4)[0] - 30, 20, f"Page {doc.page}")

        canvas.restoreState()

    document.build(elements, onFirstPage=add_footer, onLaterPages=add_footer)

    pdf = buffer.getvalue()
    buffer.close()

    response = HttpResponse(pdf, content_type="application/pdf")

    response["Content-Disposition"] = (
        'attachment; filename="RetailPro_Sales_Report.pdf"'
    )

    return response


# ==========================================
# USER AUTHENTICATION
# ==========================================


class RetailProLoginView(LoginView):
    template_name = "inventory/login.html"
    redirect_authenticated_user = True


class RetailProLogoutView(LogoutView):
    next_page = "login"


@role_required("Administrator")
def business_settings(request):

    business, created = BusinessSettings.objects.get_or_create(pk=1)  # noqa: RUF059

    if request.method == "POST":
        form = BusinessSettingsForm(request.POST, instance=business)

        if form.is_valid():
            form.save()

            messages.success(request, "Business settings updated successfully.")

            return redirect("business_settings")

    else:
        form = BusinessSettingsForm(instance=business)

    return render(request, "inventory/settings.html", {"form": form})
