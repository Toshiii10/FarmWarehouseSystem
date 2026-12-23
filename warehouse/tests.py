from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, Client
from django.urls import reverse
from .forms import ProductForm
from .models import Product, StockMovement
from .services import record_movement


class WarehouseTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('staff', password='test-password-123', is_staff=True)
        self.product = Product.objects.create(sku='SEED-01', name='Corn seeds', unit='kg', reorder_level=5, unit_cost='2.50')
        self.client.force_login(self.user)

    def move(self, kind='receipt', quantity='10.125'):
        return record_movement(product=self.product, kind=kind, quantity=Decimal(quantity), user=self.user)

    def test_receipt_and_withdrawal_keep_exact_balances_and_actor(self):
        first = self.move()
        second = self.move('withdrawal', '2.125')
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, Decimal('8.000'))
        self.assertEqual(first.balance_after, Decimal('10.125'))
        self.assertEqual(second.balance_after, Decimal('8.000'))
        self.assertEqual(second.created_by, self.user)

    def test_insufficient_stock_does_not_change_inventory_or_history(self):
        self.move(quantity='2')
        with self.assertRaises(ValidationError):
            self.move('withdrawal', '3')
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 2)
        self.assertEqual(StockMovement.objects.count(), 1)

    def test_full_withdrawal_is_allowed(self):
        self.move(quantity='2')
        self.move('withdrawal', '2')
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 0)

    def test_invalid_quantity_and_kind_are_rejected(self):
        for kind, quantity in [('receipt', '0'), ('receipt', '-1'), ('receipt', '0.0001'), ('invalid', '1')]:
            with self.subTest(kind=kind, quantity=quantity), self.assertRaises(ValidationError):
                self.move(kind, quantity)
        self.assertEqual(StockMovement.objects.count(), 0)

    def test_login_and_staff_access(self):
        self.client.logout()
        self.assertRedirects(self.client.get('/'), '/login/?next=/')
        ordinary = get_user_model().objects.create_user('ordinary', password='another-password')
        self.client.force_login(ordinary)
        for name in ['dashboard', 'inventory', 'movements', 'suppliers', 'export_inventory', 'product_create', 'movement_create']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 403)

    def test_all_main_pages_render(self):
        self.move()
        for name in ['dashboard', 'inventory', 'movements', 'suppliers', 'product_create', 'supplier_create', 'movement_create']:
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)
        self.assertEqual(self.client.get(reverse('product_edit', args=[self.product.pk])).status_code, 200)

    def test_inventory_search_low_filter_and_htmx(self):
        Product.objects.create(sku='RICE', name='Rice', unit='kg')
        self.move()
        response = self.client.get('/inventory/', {'q': 'Corn'}, HTTP_HX_REQUEST='true')
        self.assertContains(response, 'Corn seeds')
        self.assertNotContains(response, '<!doctype html>')
        self.assertNotContains(response, '>Rice<')
        low = self.client.get('/inventory/', {'low': '1'})
        self.assertContains(low, 'Rice')
        self.assertNotContains(low, 'Corn seeds')

    def test_form_withdrawal_validation_and_no_get_mutation(self):
        self.move(quantity='1')
        response = self.client.post('/movements/new/', {'product': self.product.pk, 'kind': 'withdrawal', 'quantity': '2'})
        self.assertContains(response, 'Insufficient stock')
        self.assertEqual(StockMovement.objects.count(), 1)
        self.client.get('/movements/new/', {'product': self.product.pk, 'kind': 'receipt', 'quantity': '50'})
        self.assertEqual(StockMovement.objects.count(), 1)

    def test_post_receipt_updates_stock(self):
        response = self.client.post('/movements/new/', {'product': self.product.pk, 'kind': 'receipt', 'quantity': '5.250', 'reference': 'TEST'})
        self.assertRedirects(response, '/movements/')
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, Decimal('5.250'))

    def test_csrf_required(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post('/movements/new/', {'product': self.product.pk, 'kind': 'receipt', 'quantity': '5'}).status_code, 403)

    def test_csv_escapes_spreadsheet_formulas(self):
        self.product.name = '=1+1'
        self.product.save()
        response = self.client.get('/inventory/export/')
        self.assertContains(response, "'=1+1")
        self.assertEqual(response['Content-Type'], 'text/csv')

    def test_product_identity_cannot_change_after_stock_movements(self):
        self.move()
        data = {'sku': 'CHANGED', 'name': 'Corn', 'category': 'seed', 'unit': 'bags', 'reorder_level': '5', 'unit_cost': '2.50'}
        form = ProductForm(data, instance=self.product)
        self.assertFalse(form.is_valid())
        self.assertIn('unit', form.errors)
        self.assertIn('sku', form.errors)

    def test_inventory_pagination_preserves_filters(self):
        Product.objects.bulk_create([Product(sku=f'X{i}', name=f'Corn {i}', unit='kg') for i in range(26)])
        response = self.client.get('/inventory/', {'q': 'Corn', 'low': '1'})
        self.assertContains(response, 'page=2')
        self.assertContains(response, 'q=Corn')

    def test_non_post_logout_is_rejected(self):
        self.assertEqual(self.client.get('/logout/').status_code, 405)
