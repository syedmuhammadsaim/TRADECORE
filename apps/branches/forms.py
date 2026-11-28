from django import forms
from apps.accounts.models import User
from apps.inventory.models import Warehouse
from .models import Branch

class BranchForm(forms.ModelForm):
    class Meta:
        model = Branch
        fields = ['name', 'code', 'address', 'city', 'phone', 'email', 'manager', 'default_warehouse', 'is_main']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Uptown Branch'}),
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'BR-01'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'manager': forms.Select(attrs={'class': 'form-select'}),
            'default_warehouse': forms.Select(attrs={'class': 'form-select'}),
            'is_main': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, business=None, **kwargs):
        super().__init__(*args, **kwargs)
        if business:
            self.fields['default_warehouse'].queryset = Warehouse.objects.for_business(business).filter(is_active=True)
            self.fields['manager'].queryset = User.objects.filter(memberships__business=business, memberships__is_active=True)
