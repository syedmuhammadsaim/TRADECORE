from django import forms
from .models import Product, Category, Unit

class ProductForm(forms.ModelForm):
    initial_stock = forms.DecimalField(
        required=False, initial=0.00, min_value=0.00,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'placeholder': '0.00'})
    )

    class Meta:
        model = Product
        fields = [
            'name', 'sku', 'barcode', 'category', 'unit',
            'purchase_price', 'selling_price', 'tax_rate', 'discount_rate',
            'alert_quantity', 'description', 'image'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Wireless Barcode Scanner'}),
            'sku': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'SKU-1001'}),
            'barcode': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'EAN/UPC barcode'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'unit': forms.Select(attrs={'class': 'form-select'}),
            'purchase_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'selling_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'tax_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'discount_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'alert_quantity': forms.NumberInput(attrs={'class': 'form-control', 'step': '1'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, business=None, **kwargs):
        super().__init__(*args, **kwargs)
        if business:
            self.fields['category'].queryset = Category.objects.for_business(business).filter(is_active=True)
            self.fields['unit'].queryset = Unit.objects.for_business(business)

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image:
            # File size limit (5MB)
            if image.size > 5 * 1024 * 1024:
                raise forms.ValidationError("Product image file size cannot exceed 5MB.")
            # Extension validation
            ext = image.name.split('.')[-1].lower()
            if ext not in ['jpg', 'jpeg', 'png', 'webp']:
                raise forms.ValidationError("Unsupported image format. Allowed formats: JPG, JPEG, PNG, WEBP.")
        return image

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'parent', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'parent': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def __init__(self, *args, business=None, **kwargs):
        super().__init__(*args, **kwargs)
        if business:
            self.fields['parent'].queryset = Category.objects.for_business(business).filter(parent__isnull=True)

class UnitForm(forms.ModelForm):
    class Meta:
        model = Unit
        fields = ['name', 'short_name']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Kilogram'}),
            'short_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. kg'}),
        }
