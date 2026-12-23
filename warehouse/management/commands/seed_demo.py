import secrets
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from warehouse.models import Product, StockMovement, Supplier
from warehouse.services import record_movement


class Command(BaseCommand):
    help = 'Initialize fictional trial data and a local demo staff account in an empty database.'

    @transaction.atomic
    def handle(self, *args, **options):
        if Product.objects.exists() or get_user_model().objects.filter(username='demo').exists():
            raise CommandError('Demo data already exists or inventory is not empty. No changes made.')
        password = secrets.token_urlsafe(12)
        user = get_user_model().objects.create_user('demo', password=password, is_staff=True)
        supplier = Supplier.objects.create(name='Greenfield Agricultural Supply (sample)',
                                            contact_person='Sample contact', email='supply@example.com')
        samples = [
            ('SEED-001', 'Hybrid corn seeds', 'seed', 'bags', 'A-01', '28', '10', '125.00'),
            ('FERT-001', 'Organic fertilizer', 'fertilizer', 'bags', 'B-02', '8', '15', '42.00'),
            ('FEED-001', 'Poultry grower feed', 'feed', 'kg', 'C-01', '850', '200', '1.80'),
            ('CROP-001', 'Harvested rice', 'harvest', 'kg', 'D-01', '2400', '500', '0.65'),
            ('TOOL-001', 'Irrigation hose', 'equipment', 'pieces', 'E-03', '3', '5', '28.50'),
        ]
        for sku, name, category, unit, location, quantity, reorder, cost in samples:
            product = Product.objects.create(sku=sku, name=name, category=category, unit=unit,
                    location=location, supplier=supplier, reorder_level=Decimal(reorder), unit_cost=Decimal(cost))
            record_movement(product=product, kind=StockMovement.Kind.RECEIPT,
                            quantity=Decimal(quantity), user=user, reference='DEMO-OPENING', notes='Fictional trial inventory')
        self.stdout.write(self.style.SUCCESS('Fictional demo inventory created. Local trial only.'))
        self.stdout.write(f'Username: demo\nPassword: {password}')
