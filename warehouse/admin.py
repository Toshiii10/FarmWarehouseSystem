from django.contrib import admin
from .models import Product, StockMovement, Supplier

admin.site.site_header = 'Farm Warehouse Administration'
admin.site.register(Supplier)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['sku', 'name', 'quantity', 'unit', 'reorder_level', 'location']
    search_fields = ['sku', 'name']
    readonly_fields = ['quantity']

    def get_readonly_fields(self, request, obj=None):
        return ['quantity', 'sku', 'unit'] if obj and obj.movements.exists() else ['quantity']

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ['product', 'kind', 'quantity', 'balance_after', 'created_by', 'created_at']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
