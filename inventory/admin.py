from django.contrib import admin

from .models import Category, Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category_ref", "quantity", "price", "date_added")

    list_filter = ("category_ref",)

    search_fields = ("name", "category_ref__name")

    list_per_page = 20


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "description")

    search_fields = ("name", "description")
