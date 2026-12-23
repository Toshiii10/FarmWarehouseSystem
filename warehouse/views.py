import csv
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import F, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from .forms import MovementForm, ProductForm, SupplierForm
from .models import Product, StockMovement, Supplier
from .services import record_movement


def staff_required(view):
    from functools import wraps
    @wraps(view)
    @login_required
    def wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied('A staff account is required.')
        return view(request, *args, **kwargs)
    return wrapped


@staff_required
def dashboard(request):
    products = Product.objects.all()
    return render(request, 'warehouse/dashboard.html', {
        'product_count': products.count(), 'supplier_count': Supplier.objects.count(),
        'low_count': products.filter(quantity__lte=F('reorder_level')).count(),
        'stock_value': sum((p.stock_value for p in products), Decimal('0')),
        'low_products': products.filter(quantity__lte=F('reorder_level'))[:6],
        'recent_movements': StockMovement.objects.select_related('product', 'created_by')[:6],
    })


@staff_required
def inventory(request):
    products = Product.objects.select_related('supplier')
    search = request.GET.get('q', '').strip()
    if search:
        products = products.filter(Q(name__icontains=search) | Q(sku__icontains=search) | Q(location__icontains=search))
    category = request.GET.get('category', '')
    if category:
        products = products.filter(category=category)
    low = request.GET.get('low') == '1'
    if low:
        products = products.filter(quantity__lte=F('reorder_level'))
    context = {'page_obj': Paginator(products, 25).get_page(request.GET.get('page')),
               'q': search, 'category': category, 'low': low, 'categories': Product.Category.choices}
    template = 'warehouse/product_table.html' if request.headers.get('HX-Request') == 'true' else 'warehouse/inventory.html'
    return render(request, template, context)


def edit_form(request, form_class, title, return_to, instance=None):
    form = form_class(request.POST or None, instance=instance)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Saved successfully.')
        return redirect(return_to)
    return render(request, 'warehouse/form.html', {'form': form, 'title': title, 'return_to': return_to})


@staff_required
def product_create(request):
    return edit_form(request, ProductForm, 'Add product', 'inventory')


@staff_required
def product_edit(request, pk):
    return edit_form(request, ProductForm, 'Edit product', 'inventory', get_object_or_404(Product, pk=pk))


@staff_required
def suppliers(request):
    return render(request, 'warehouse/suppliers.html', {'suppliers': Supplier.objects.all()})


@staff_required
def supplier_create(request):
    return edit_form(request, SupplierForm, 'Add supplier', 'suppliers')


@staff_required
def movements(request):
    query = StockMovement.objects.select_related('product', 'created_by')
    return render(request, 'warehouse/movements.html', {'page_obj': Paginator(query, 30).get_page(request.GET.get('page'))})


@staff_required
def movement_create(request):
    form = MovementForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            record_movement(**form.cleaned_data, user=request.user)
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(request, 'Stock movement recorded. Inventory has been updated.')
            return redirect('movements')
    return render(request, 'warehouse/form.html', {'form': form, 'title': 'Record stock movement', 'return_to': 'movements',
                  'description': 'Receipts add stock. Withdrawals remove stock. Every movement is kept in the audit history.'})


@staff_required
def export_inventory(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="farm-inventory.csv"'
    writer = csv.writer(response)
    writer.writerow(['SKU', 'Product', 'Category', 'Quantity', 'Unit', 'Reorder level', 'Unit cost', 'Location'])
    def safe(value):
        return "'" + value if isinstance(value, str) and value.startswith(('=', '+', '-', '@', '\t', '\r', '\n')) else value
    for p in Product.objects.all():
        writer.writerow([safe(v) for v in [p.sku, p.name, p.get_category_display(), p.quantity, p.unit, p.reorder_level, p.unit_cost, p.location]])
    return response
