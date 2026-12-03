from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def role_required(*allowed_roles):

    def decorator(view_func):

        @login_required
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):

            # Superusers have full access
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)

            # Check assigned user role
            if request.user.groups.filter(name__in=allowed_roles).exists():
                return view_func(request, *args, **kwargs)

            # Deny unauthorized access
            raise PermissionDenied("You do not have permission to access this page.")

        return wrapper

    return decorator
