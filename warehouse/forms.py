from django import forms
from .models import Product, StockMovement, Supplier


class ProductForm(forms.ModelForm):
    def clean(self):
        cleaned = super().clean()
        if self.instance.pk and self.instance.movements.exists():
            for field in ['sku', 'unit']:
                if field in self.changed_data:
                    self.add_error(field, 'Cannot change this after stock movements exist. Create a new product instead.')
        return cleaned

    class Meta:
        model = Product
        fields = ['sku', 'name', 'category', 'unit', 'location', 'supplier', 'reorder_level', 'unit_cost']


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ['name', 'contact_person', 'email', 'phone', 'address']
        widgets = {'address': forms.Textarea(attrs={'rows': 3})}


class MovementForm(forms.ModelForm):
    class Meta:
        model = StockMovement
        fields = ['product', 'kind', 'quantity', 'reference', 'notes']
        widgets = {'notes': forms.Textarea(attrs={'rows': 3})}
