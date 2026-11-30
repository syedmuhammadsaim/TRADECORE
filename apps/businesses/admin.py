from django.contrib import admin
from .models import Business, BusinessMembership

@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'business_type', 'city', 'country', 'currency', 'is_active', 'created_at')
    list_filter = ('business_type', 'is_active', 'country')
    search_fields = ('name', 'slug', 'email', 'city')
    prepopulated_fields = {'slug': ('name',)}

@admin.register(BusinessMembership)
class BusinessMembershipAdmin(admin.ModelAdmin):
    list_display = ('user', 'business', 'role', 'is_owner', 'is_active', 'created_at')
    list_filter = ('role', 'is_owner', 'is_active')
    search_fields = ('user__email', 'business__name')
