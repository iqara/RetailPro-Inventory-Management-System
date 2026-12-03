from decimal import Decimal

from django.db import transaction
from django.db.models import Sum  # noqa: F401

from inventory.models import (
    Category,
    Customer,
    Product,
    Supplier,
    Warehouse,
    WarehouseStock,  # noqa: F401
)

# ==========================================
# CATEGORIES
# ==========================================

categories = {
    "Electronics": "Electronic devices and accessories",
    "Computer Accessories": "Computer peripherals and accessories",
    "Beverages": "Drinks and refreshments",
    "Dairy Products": "Milk and dairy-based products",
    "Groceries": "Everyday food essentials",
    "Household & Cleaning": "Cleaning and household supplies",
    "Personal Care": "Hygiene and beauty products",
    "Stationery & Office Supplies": "School and office essentials",
    "Kitchen & Home Appliances": "Kitchen and household appliances",
    "Snacks & Confectionery": "Biscuits, chocolates and snacks",
}


# ==========================================
# PRODUCTS
# Name, Category, Quantity, Price
# ==========================================

products = [
    # Electronics
    ("Samsung Galaxy A16", "Electronics", 25, "18500"),
    ("HP EliteBook 840 G8", "Electronics", 15, "48000"),
    ("Dell Latitude 5420", "Electronics", 12, "45000"),
    ("Samsung 43-inch Smart TV", "Electronics", 8, "38500"),
    ("Lenovo ThinkPad T480", "Electronics", 4, "35000"),
    # Computer Accessories
    ("Logitech Wireless Mouse", "Computer Accessories", 80, "1500"),
    ("HP USB Keyboard", "Computer Accessories", 60, "1800"),
    ("SanDisk Flash Drive 64GB", "Computer Accessories", 100, "1200"),
    ("HDMI Cable 2m", "Computer Accessories", 45, "850"),
    ("TP-Link Wireless Router", "Computer Accessories", 20, "4500"),
    ("Laptop Cooling Pad", "Computer Accessories", 3, "2200"),
    # Beverages
    ("Fanta Orange 500ml", "Beverages", 150, "80"),
    ("Sprite 500ml", "Beverages", 120, "80"),
    ("Dasani Water 500ml", "Beverages", 200, "50"),
    ("Minute Maid Mango 1L", "Beverages", 85, "250"),
    ("Red Bull Energy Drink 250ml", "Beverages", 60, "250"),
    # Dairy Products
    ("Brookside Fresh Milk 500ml", "Dairy Products", 180, "65"),
    ("Tuzo Fresh Milk 500ml", "Dairy Products", 120, "60"),
    ("Delamere Strawberry Yoghurt 500ml", "Dairy Products", 65, "180"),
    ("Brookside Butter 250g", "Dairy Products", 4, "420"),
    ("Cheddar Cheese 200g", "Dairy Products", 0, "550"),
    # Groceries
    ("Pishori Rice 2kg", "Groceries", 150, "420"),
    ("EXE Wheat Flour 2kg", "Groceries", 180, "190"),
    ("Jogoo Maize Flour 2kg", "Groceries", 200, "160"),
    ("Kabras Sugar 2kg", "Groceries", 160, "340"),
    ("Elianto Cooking Oil 1L", "Groceries", 120, "320"),
    ("Kenylon Baked Beans 400g", "Groceries", 90, "180"),
    ("Ketepa Tea Leaves 250g", "Groceries", 100, "230"),
    ("Indomie Chicken Noodles", "Groceries", 250, "60"),
    # Household & Cleaning
    ("Omo Washing Powder 1kg", "Household & Cleaning", 90, "450"),
    ("Sunlight Dishwashing Liquid 750ml", "Household & Cleaning", 80, "280"),
    ("Harpic Toilet Cleaner 500ml", "Household & Cleaning", 65, "350"),
    ("Jik Bleach 750ml", "Household & Cleaning", 70, "240"),
    ("Velvex Tissue 10 Pack", "Household & Cleaning", 100, "450"),
    ("Ariel Washing Powder 1kg", "Household & Cleaning", 5, "480"),
    # Personal Care
    ("Nivea Body Lotion 400ml", "Personal Care", 60, "950"),
    ("Colgate Toothpaste 100ml", "Personal Care", 100, "180"),
    ("Dove Beauty Soap 100g", "Personal Care", 80, "220"),
    ("Garnier Micellar Water 400ml", "Personal Care", 0, "1200"),
    # Stationery
    ("A4 Printing Paper 500 Sheets", "Stationery & Office Supplies", 90, "750"),
    ("BIC Ballpoint Pens 10 Pack", "Stationery & Office Supplies", 120, "250"),
    ("A5 Notebook 200 Pages", "Stationery & Office Supplies", 80, "180"),
    ("Casio Scientific Calculator", "Stationery & Office Supplies", 3, "2200"),
    # Kitchen Appliances
    ("Ramtons Electric Kettle 1.7L", "Kitchen & Home Appliances", 25, "2500"),
    ("Philips Blender 1.5L", "Kitchen & Home Appliances", 18, "6500"),
    ("Ramtons Sandwich Maker", "Kitchen & Home Appliances", 12, "3800"),
    # Snacks
    ("Cadbury Dairy Milk Chocolate 80g", "Snacks & Confectionery", 100, "250"),
    ("Tropical Heat Potato Crisps 100g", "Snacks & Confectionery", 150, "120"),
    ("Digestive Biscuits 400g", "Snacks & Confectionery", 90, "280"),
]


# ==========================================
# SUPPLIERS
# ==========================================

suppliers = [
    ("Apex Digital Supplies", "Daniel Kamau", "Nairobi"),
    ("MetroTech Distributors", "Sarah Wanjiku", "Nairobi"),
    ("Coastal Electronics Supply", "Hassan Ali", "Mombasa"),
    ("Freshway Dairy Distributors", "Mary Njeri", "Kiambu"),
    ("Summit Beverage Supplies", "Peter Otieno", "Nairobi"),
    ("Greenfield Food Distributors", "Amina Hassan", "Garissa"),
    ("Prime Household Supplies", "Grace Mwangi", "Nakuru"),
    ("Urban Beauty Distributors", "Fatuma Ahmed", "Mombasa"),
    ("Nexus Office Supplies", "James Kariuki", "Nairobi"),
    ("Eastpoint Home Appliances", "David Kiptoo", "Eldoret"),
    ("Golden Harvest Wholesale", "Lucy Achieng", "Kisumu"),
]


# ==========================================
# CUSTOMERS
# ==========================================

customers = [
    ("Ahmed Mohamed", "Garissa"),
    ("Mary Wanjiku", "Nairobi"),
    ("Brian Otieno", "Kisumu"),
    ("Amina Yusuf", "Mombasa"),
    ("Kevin Mwangi", "Nakuru"),
    ("Fatuma Hassan", "Garissa"),
    ("Grace Njeri", "Kiambu"),
    ("Daniel Kiptoo", "Eldoret"),
    ("Hassan Abdullahi", "Nairobi"),
    ("Sarah Achieng", "Kisumu"),
    ("Peter Kamau", "Nairobi"),
    ("Zainab Ali", "Mombasa"),
    ("David Mutua", "Machakos"),
    ("Lucy Wambui", "Thika"),
    ("Abdi Ibrahim", "Garissa"),
    ("Faith Chebet", "Eldoret"),
    ("John Kariuki", "Nyeri"),
    ("Halima Mohamed", "Kilifi"),
    ("Esther Wanjala", "Bungoma"),
    ("Horizon Business Solutions", "Nairobi"),
    ("Summit Learning Centre", "Kiambu"),
    ("Urban Digital Studio", "Mombasa"),
    ("Greenfield Consultants", "Nairobi"),
]


# ==========================================
# SEED DATABASE
# ==========================================

with transaction.atomic():
    category_objects = {}
    created_products = 0
    created_suppliers = 0
    created_customers = 0

    # Create categories
    for name, description in categories.items():
        category, created = Category.objects.get_or_create(
            name=name,
            defaults={"description": description},
        )

        category_objects[name] = category

    # Create products
    for name, category, quantity, price in products:
        if Product.objects.filter(name__iexact=name).exists():
            continue

        Product.objects.create(
            name=name,
            category_ref=category_objects[category],
            quantity=quantity,
            price=Decimal(price),
        )

        created_products += 1

    # Create suppliers
    for index, (name, contact, location) in enumerate(suppliers, start=1):
        if Supplier.objects.filter(name__iexact=name).exists():
            continue

        Supplier.objects.create(
            name=name,
            contact_person=contact,
            phone=f"0700-DEMO-{index:02d}",
            email=f"supplier{index:02d}@example.com",
            address=f"{location}, Kenya",
        )

        created_suppliers += 1

    # Create customers
    for index, (name, location) in enumerate(customers, start=1):
        if Customer.objects.filter(name__iexact=name).exists():
            continue

        Customer.objects.create(
            name=name,
            phone=f"0710-DEMO-{index:02d}",
            email=f"customer{index:02d}@example.com",
            address=f"{location}, Kenya",
        )

        created_customers += 1


print("\nDEMO DATA CREATED SUCCESSFULLY")
print("-" * 40)

print(f"New products: {created_products}")
print(f"New suppliers: {created_suppliers}")
print(f"New customers: {created_customers}")

print("-" * 40)

print(f"Total categories: {Category.objects.count()}")
print(f"Total products: {Product.objects.count()}")
print(f"Total suppliers: {Supplier.objects.count()}")
print(f"Total customers: {Customer.objects.count()}")
print(f"Total warehouses: {Warehouse.objects.count()}")
