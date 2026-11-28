from django import forms
from apps.accounts.models import User
from apps.businesses.models import BusinessMembership
from .models import EmployeeProfile, Department

class EmployeeCreateForm(forms.Form):
    first_name = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}))
    last_name = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'staff@company.com'}))
    phone = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+1 555 0192'}))
    role = forms.ChoiceField(choices=BusinessMembership.ROLES[1:], widget=forms.Select(attrs={'class': 'form-select'}))
    department = forms.ModelChoiceField(required=False, queryset=Department.objects.none(), widget=forms.Select(attrs={'class': 'form-select'}))
    designation = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Sales Associate, Accountant'}))
    salary = forms.DecimalField(required=False, initial=0.00, widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}))

    def __init__(self, *args, business=None, **kwargs):
        super().__init__(*args, **kwargs)
        if business:
            self.fields['department'].queryset = Department.objects.for_business(business)

class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Sales, Operations, Finance'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }
