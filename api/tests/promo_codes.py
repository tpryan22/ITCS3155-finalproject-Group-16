from decimal import Decimal
from api.controllers.promo_codes import calculate_discount


def test_calculate_discount_ten_percent():
    discount, new_total = calculate_discount(50, 10)
    assert discount == Decimal("5.00")
    assert new_total == Decimal("45.00")


def test_calculate_discount_rounds_to_cents():
    discount, new_total = calculate_discount(Decimal("9.99"), 15)
    assert discount == Decimal("1.50")
    assert new_total == Decimal("8.49")


def test_calculate_discount_full_discount():
    discount, new_total = calculate_discount(20, 100)
    assert new_total == Decimal("0.00")