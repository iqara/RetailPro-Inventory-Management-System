from .models import Product


def stock_notifications(request):
    if not request.user.is_authenticated:
        return {
            "stock_notifications": [],
            "notification_count": 0,
        }

    products = Product.objects.filter(quantity__lte=5).order_by("quantity", "name")

    return {
        "stock_notifications": products,
        "notification_count": products.count(),
    }
