from django import forms

from .models import (
    BusinessSettings,
    Category,
    Customer,
    Product,
    Supplier,
    Warehouse,
    WarehouseStock,
)


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product

        fields = [  # noqa: RUF012
            "name",
            "category_ref",
            "quantity",
            "price",
        ]

        labels = {  # noqa: RUF012
            "category_ref": "Category"
        }

        widgets = {  # noqa: RUF012
            "name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Enter product name"}
            ),
            "category_ref": forms.Select(attrs={"class": "form-control"}),
            "quantity": forms.NumberInput(attrs={"class": "form-control", "min": "0"}),
            "price": forms.NumberInput(
                attrs={"class": "form-control", "min": "0", "step": "0.01"}
            ),
        }

    def clean_quantity(self):
        quantity = self.cleaned_data["quantity"]

        if quantity < 0:
            raise forms.ValidationError("Quantity cannot be negative.")

        return quantity

    def clean_price(self):
        price = self.cleaned_data["price"]

        if price < 0:
            raise forms.ValidationError("Price cannot be negative.")

        return price


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category

        fields = ["name", "description"]  # noqa: RUF012

        widgets = {  # noqa: RUF012
            "name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Enter category name"}
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter category description",
                    "rows": 4,
                }
            ),
        }


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier

        fields = [  # noqa: RUF012
            "name",
            "contact_person",
            "phone",
            "email",
            "address",
        ]

        widgets = {  # noqa: RUF012
            "name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Enter supplier name"}
            ),
            "contact_person": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Enter contact person"}
            ),
            "phone": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Enter phone number"}
            ),
            "email": forms.EmailInput(
                attrs={"class": "form-control", "placeholder": "Enter email address"}
            ),
            "address": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Enter supplier address",
                }
            ),
        }


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer

        fields = [  # noqa: RUF012
            "name",
            "phone",
            "email",
            "address",
        ]

        widgets = {  # noqa: RUF012
            "name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Enter customer name"}
            ),
            "phone": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Enter phone number"}
            ),
            "email": forms.EmailInput(
                attrs={"class": "form-control", "placeholder": "Enter email address"}
            ),
            "address": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Enter customer address",
                }
            ),
        }


class WarehouseForm(forms.ModelForm):
    class Meta:
        model = Warehouse

        fields = [  # noqa: RUF012
            "name",
            "location",
            "manager",
            "phone",
            "description",
        ]

        widgets = {  # noqa: RUF012
            "name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Enter warehouse name"}
            ),
            "location": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter warehouse location",
                }
            ),
            "manager": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Enter manager name"}
            ),
            "phone": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Enter phone number"}
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Enter warehouse description",
                }
            ),
        }


class WarehouseStockForm(forms.ModelForm):
    class Meta:
        model = WarehouseStock
        fields = ["warehouse", "product", "quantity"]  # noqa: RUF012

        widgets = {  # noqa: RUF012
            "warehouse": forms.Select(attrs={"class": "form-control"}),
            "product": forms.Select(attrs={"class": "form-control"}),
            "quantity": forms.NumberInput(attrs={"class": "form-control", "min": "0"}),
        }


class StockReceiveForm(forms.Form):
    product = forms.ModelChoiceField(queryset=Product.objects.all())

    warehouse = forms.ModelChoiceField(queryset=Warehouse.objects.all())

    quantity = forms.IntegerField(min_value=1)

    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))


class StockTransferForm(forms.Form):
    product = forms.ModelChoiceField(queryset=Product.objects.all())

    from_warehouse = forms.ModelChoiceField(queryset=Warehouse.objects.all())

    to_warehouse = forms.ModelChoiceField(queryset=Warehouse.objects.all())

    quantity = forms.IntegerField(min_value=1)

    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))

    def clean(self):
        cleaned_data = super().clean()

        source = cleaned_data.get("from_warehouse")
        destination = cleaned_data.get("to_warehouse")

        if source and destination and source == destination:
            raise forms.ValidationError(
                "Source and destination warehouses must be different."
            )

        return cleaned_data


class BusinessSettingsForm(forms.ModelForm):
    class Meta:
        model = BusinessSettings

        fields = [  # noqa: RUF012
            "business_name",
            "email",
            "phone",
            "address",
        ]

        widgets = {  # noqa: RUF012
            "business_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter business name",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter business email",
                }
            ),
            "phone": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter phone number",
                }
            ),
            "address": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter business address",
                    "rows": 3,
                }
            ),
        }
