from django import forms
from .models import Business

class BusinessOnboardingForm(forms.ModelForm):
    CURRENCY_CHOICES = (
        ('USD', 'USD - United States Dollar ($)'),
        ('EUR', 'EUR - Euro (€)'),
        ('GBP', 'GBP - British Pound (£)'),
        ('CAD', 'CAD - Canadian Dollar ($)'),
        ('AUD', 'AUD - Australian Dollar ($)'),
        ('PKR', 'PKR - Pakistani Rupee (Rs)'),
        ('INR', 'INR - Indian Rupee (₹)'),
        ('AED', 'AED - UAE Dirham (AED)'),
        ('SAR', 'SAR - Saudi Riyal (SAR)'),
    )

    currency = forms.ChoiceField(choices=CURRENCY_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    currency_symbol = forms.CharField(max_length=10, required=False, initial='$', widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '$'}))
    invoice_prefix = forms.CharField(max_length=10, required=False, initial='INV-', widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'INV-'}))
    default_tax_rate = forms.DecimalField(max_digits=5, decimal_places=2, required=False, initial=0.00, widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}))
    country = forms.CharField(max_length=100, required=False, initial='United States', widget=forms.TextInput(attrs={'class': 'form-control'}))
    timezone = forms.CharField(max_length=50, required=False, initial='UTC', widget=forms.TextInput(attrs={'class': 'form-control'}))

    class Meta:
        model = Business
        fields = [
            'name', 'business_type', 'email', 'phone', 'website',
            'address', 'city', 'country', 'currency', 'currency_symbol',
            'tax_number', 'default_tax_rate', 'timezone', 'logo',
            'allow_negative_stock', 'invoice_prefix'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Apex Global Trading'}),
            'business_type': forms.Select(attrs={'class': 'form-select'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'business@company.com'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+1 555 123 4567'}),
            'website': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://company.com'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'HQ Street Address'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City'}),
            'country': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Country'}),
            'currency_symbol': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '$'}),
            'tax_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. VAT-98765432'}),
            'default_tax_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'timezone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'UTC'}),
            'logo': forms.FileInput(attrs={'class': 'form-control'}),
            'allow_negative_stock': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'invoice_prefix': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'INV-'}),
        }

    def clean_logo(self):
        logo = self.cleaned_data.get('logo')
        if logo:
            if logo.size > 2 * 1024 * 1024:
                raise forms.ValidationError("Company logo cannot exceed 2MB.")
            ext = logo.name.split('.')[-1].lower()
            if ext not in ['jpg', 'jpeg', 'png', 'webp', 'svg']:
                raise forms.ValidationError("Unsupported logo format. Allowed: JPG, PNG, WEBP, SVG.")
        return logo

class BusinessSettingsForm(forms.ModelForm):
    class Meta:
        model = Business
        fields = [
            'name', 'business_type', 'email', 'phone', 'website',
            'address', 'city', 'country', 'currency', 'currency_symbol',
            'tax_number', 'default_tax_rate', 'timezone', 'logo',
            'allow_negative_stock', 'invoice_prefix', 'fiscal_year_start_month'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'business_type': forms.Select(attrs={'class': 'form-select'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'website': forms.URLInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'country': forms.TextInput(attrs={'class': 'form-control'}),
            'currency': forms.TextInput(attrs={'class': 'form-control'}),
            'currency_symbol': forms.TextInput(attrs={'class': 'form-control'}),
            'tax_number': forms.TextInput(attrs={'class': 'form-control'}),
            'default_tax_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'timezone': forms.TextInput(attrs={'class': 'form-control'}),
            'logo': forms.FileInput(attrs={'class': 'form-control'}),
            'allow_negative_stock': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'invoice_prefix': forms.TextInput(attrs={'class': 'form-control'}),
            'fiscal_year_start_month': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 12}),
        }

    def clean_logo(self):
        logo = self.cleaned_data.get('logo')
        if logo:
            if logo.size > 2 * 1024 * 1024:
                raise forms.ValidationError("Company logo cannot exceed 2MB.")
            ext = logo.name.split('.')[-1].lower()
            if ext not in ['jpg', 'jpeg', 'png', 'webp', 'svg']:
                raise forms.ValidationError("Unsupported logo format. Allowed: JPG, PNG, WEBP, SVG.")
        return logo
