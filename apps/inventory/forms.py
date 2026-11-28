from django import forms
from .models import Warehouse
from apps.products.models import Product

class WarehouseForm(forms.ModelForm):
    class Meta:
        model = Warehouse
        fields = ['name', 'code', 'address', 'phone', 'is_primary']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Central Distribution Hub'}),
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'WH-01'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'is_primary': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class StockAdjustmentForm(forms.Form):
    TYPE_CHOICES = (
        ('adjustment_add', 'Surplus / Discovered (+ Add Stock)'),
        ('adjustment_sub', 'Damaged / Lost (- Deduct Stock)'),
    )

    warehouse = forms.ModelChoiceField(queryset=Warehouse.objects.none(), widget=forms.Select(attrs={'class': 'form-select'}))
    product = forms.ModelChoiceField(queryset=Product.objects.none(), widget=forms.Select(attrs={'class': 'form-select'}))
    adjustment_type = forms.ChoiceField(choices=TYPE_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    quantity = forms.DecimalField(min_value=0.01, max_digits=10, decimal_places=2, widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '1'}))
    reason = forms.CharField(required=True, widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Audit reconciliation notes'}))

    def __init__(self, *args, business=None, **kwargs):
        super().__init__(*args, **kwargs)
        if business:
            self.fields['warehouse'].queryset = Warehouse.objects.for_business(business).filter(is_active=True)
            self.fields['product'].queryset = Product.objects.for_business(business).filter(is_active=True)

class StockTransferForm(forms.Form):
    from_warehouse = forms.ModelChoiceField(queryset=Warehouse.objects.none(), widget=forms.Select(attrs={'class': 'form-select'}))
    to_warehouse = forms.ModelChoiceField(queryset=Warehouse.objects.none(), widget=forms.Select(attrs={'class': 'form-select'}))
    product = forms.ModelChoiceField(queryset=Product.objects.none(), widget=forms.Select(attrs={'class': 'form-select'}))
    quantity = forms.DecimalField(min_value=0.01, max_digits=10, decimal_places=2, widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '1'}))
    notes = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Transfer reference / dispatch details'}))

    def __init__(self, *args, business=None, **kwargs):
        super().__init__(*args, **kwargs)
        if business:
            whs = Warehouse.objects.for_business(business).filter(is_active=True)
            self.fields['from_warehouse'].queryset = whs
            self.fields['to_warehouse'].queryset = whs
            self.fields['product'].queryset = Product.objects.for_business(business).filter(is_active=True)

    def clean(self):
        cleaned_data = super().clean()
        from_wh = cleaned_data.get('from_warehouse')
        to_wh = cleaned_data.get('to_warehouse')
        if from_wh and to_wh and from_wh == to_wh:
            self.add_error('to_warehouse', 'Source and destination warehouses cannot be the same.')
        return cleaned_data
