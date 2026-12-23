from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Supplier(models.Model):
    name = models.CharField(max_length=160, unique=True)
    contact_person = models.CharField(max_length=120, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    address = models.TextField(blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Product(models.Model):
    class Category(models.TextChoices):
        SEED = 'seed', 'Seeds'
        FERTILIZER = 'fertilizer', 'Fertilizer'
        FEED = 'feed', 'Animal feed'
        HARVEST = 'harvest', 'Harvest'
        EQUIPMENT = 'equipment', 'Equipment'
        OTHER = 'other', 'Other'

    sku = models.CharField('SKU', max_length=40, unique=True)
    name = models.CharField(max_length=160)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    unit = models.CharField(max_length=20, help_text='For example: kg, bags, liters, pieces')
    location = models.CharField(max_length=100, blank=True)
    supplier = models.ForeignKey(Supplier, null=True, blank=True, on_delete=models.SET_NULL)
    quantity = models.DecimalField(max_digits=14, decimal_places=3, default=0, editable=False)
    reorder_level = models.DecimalField(max_digits=14, decimal_places=3, default=0, validators=[MinValueValidator(0)])
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gte=0), name='product_nonnegative_quantity'),
            models.CheckConstraint(condition=Q(reorder_level__gte=0), name='product_nonnegative_reorder'),
            models.CheckConstraint(condition=Q(unit_cost__gte=0), name='product_nonnegative_cost'),
        ]

    @property
    def low_stock(self):
        return self.quantity <= self.reorder_level

    @property
    def stock_value(self):
        return self.quantity * self.unit_cost

    def __str__(self):
        return f'{self.sku} · {self.name}'


class StockMovement(models.Model):
    class Kind(models.TextChoices):
        RECEIPT = 'receipt', 'Stock receipt'
        WITHDRAWAL = 'withdrawal', 'Stock withdrawal'

    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='movements')
    kind = models.CharField(max_length=12, choices=Kind.choices)
    quantity = models.DecimalField(max_digits=14, decimal_places=3, validators=[MinValueValidator(Decimal('0.001'))])
    balance_after = models.DecimalField(max_digits=14, decimal_places=3)
    reference = models.CharField(max_length=100, blank=True, help_text='Delivery, invoice, or issue reference')
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-pk']
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gt=0), name='movement_positive_quantity'),
            models.CheckConstraint(condition=Q(balance_after__gte=0), name='movement_nonnegative_balance'),
            models.CheckConstraint(condition=Q(kind__in=['receipt', 'withdrawal']), name='movement_valid_kind'),
        ]
