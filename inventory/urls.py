from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("products/", views.product_list, name="product_list"),
    path("products/add/", views.add_product, name="add_product"),
    path("products/edit/<int:product_id>/", views.edit_product, name="edit_product"),
    path(
        "products/delete/<int:product_id>/", views.delete_product, name="delete_product"
    ),
    path("categories/", views.category_list, name="category_list"),
    path("categories/add/", views.add_category, name="add_category"),
    path(
        "categories/edit/<int:category_id>/", views.edit_category, name="edit_category"
    ),
    path(
        "categories/delete/<int:category_id>/",
        views.delete_category,
        name="delete_category",
    ),
    path("pos/", views.pos, name="pos"),
    path("pos/checkout/", views.process_sale, name="process_sale"),
    path("pos/receipt/<int:sale_id>/", views.sale_receipt, name="sale_receipt"),
    path("sales/", views.sales_list, name="sales_list"),
    # Suppliers Management
    path("suppliers/", views.supplier_list, name="supplier_list"),
    path("suppliers/add/", views.supplier_create, name="supplier_create"),
    path("suppliers/<int:pk>/edit/", views.supplier_update, name="supplier_update"),
    path("suppliers/<int:pk>/delete/", views.supplier_delete, name="supplier_delete"),
    # Customers Management
    path("customers/", views.customer_list, name="customer_list"),
    path("customers/add/", views.customer_create, name="customer_create"),
    path("customers/<int:pk>/edit/", views.customer_update, name="customer_update"),
    path("customers/<int:pk>/delete/", views.customer_delete, name="customer_delete"),
    # Warehouse Management
    path("warehouses/", views.warehouse_list, name="warehouse_list"),
    path("warehouses/add/", views.warehouse_create, name="warehouse_create"),
    path("warehouses/<int:pk>/edit/", views.warehouse_update, name="warehouse_update"),
    path(
        "warehouses/<int:pk>/delete/", views.warehouse_delete, name="warehouse_delete"
    ),
    path("warehouses/stock/", views.warehouse_stock_list, name="warehouse_stock_list"),
    path(
        "warehouses/stock/allocate/",
        views.warehouse_stock_allocate,
        name="warehouse_stock_allocate",
    ),
    path("warehouses/stock/receive/", views.stock_receive, name="stock_receive"),
    path("warehouses/stock/transfer/", views.stock_transfer, name="stock_transfer"),
    # Warehouse Inventory Dashboard
    path(
        "warehouses/dashboard/", views.warehouse_dashboard, name="warehouse_dashboard"
    ),
    path("reports/", views.reports_dashboard, name="reports"),
    path("reports/export/excel/", views.export_sales_excel, name="export_sales_excel"),
    path("reports/export/pdf/", views.export_sales_pdf, name="export_sales_pdf"),
    # Authentication
    path("login/", views.RetailProLoginView.as_view(), name="login"),
    path("logout/", views.RetailProLogoutView.as_view(), name="logout"),
    path("settings/", views.business_settings, name="business_settings"),
    path(
        "settings/change-password/",
        auth_views.PasswordChangeView.as_view(
            template_name="inventory/change_password.html",
            success_url="/settings/password-changed/",
        ),
        name="change_password",
    ),
    path(
        "settings/password-changed/",
        auth_views.PasswordChangeDoneView.as_view(
            template_name="inventory/password_changed.html"
        ),
        name="password_changed",
    ),
]
