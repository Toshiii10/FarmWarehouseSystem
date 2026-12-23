from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from .models import Product, StockMovement


@transaction.atomic
def record_movement(*, product, kind, quantity, user, reference='', notes=''):
    movement = StockMovement(product=product, kind=kind, quantity=quantity, created_by=user,
                             reference=reference, notes=notes, balance_after=0)
    movement.full_clean()
    # Row locking serializes receipts and withdrawals on PostgreSQL. The conditional
    # update also prevents negative stock on databases without SELECT FOR UPDATE.
    Product.objects.select_for_update().get(pk=product.pk)
    query = Product.objects.filter(pk=product.pk)
    if kind == StockMovement.Kind.WITHDRAWAL:
        changed = query.filter(quantity__gte=quantity).update(quantity=F('quantity') - quantity, updated_at=timezone.now())
        if not changed:
            raise ValidationError('Insufficient stock. This withdrawal would make the balance negative.')
    else:
        query.update(quantity=F('quantity') + quantity, updated_at=timezone.now())
    product.refresh_from_db()
    movement.balance_after = product.quantity
    movement.save()
    return movement
