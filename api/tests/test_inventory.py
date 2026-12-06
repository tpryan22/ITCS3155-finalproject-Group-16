from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from ..services.inventory import (
    calculate_requirements,
    validate_availability
)


def test_calculate_requirements():
    recipes = [
        SimpleNamespace(
            menu_item_id=1,
            ingredient_id=1,
            quantity_required=Decimal("2")
        )
    ]

    items = [(1, 3)]

    result = calculate_requirements(items, recipes)

    assert result[1] == Decimal("6")


def test_combined_ingredient_requirements():
    recipes = [
        SimpleNamespace(
            menu_item_id=1,
            ingredient_id=1,
            quantity_required=Decimal("2")
        ),
        SimpleNamespace(
            menu_item_id=2,
            ingredient_id=1,
            quantity_required=Decimal("3")
        )
    ]

    items = [(1, 2), (2, 3)]

    result = calculate_requirements(items, recipes)

    assert result[1] == Decimal("13")


def test_sufficient_inventory():
    required = {1: Decimal("5")}

    ingredients = {
        1: SimpleNamespace(
            name="Burger Buns",
            stock_quantity=Decimal("10"),
            unit="pieces"
        )
    }

    validate_availability(required, ingredients)


def test_insufficient_inventory():
    required = {1: Decimal("15")}

    ingredients = {
        1: SimpleNamespace(
            name="Burger Buns",
            stock_quantity=Decimal("10"),
            unit="pieces"
        )
    }

    with pytest.raises(HTTPException) as error:
        validate_availability(required, ingredients)

    assert error.value.status_code == 409
    assert error.value.detail["message"] == (
        "Insufficient ingredients"
    )

    assert ingredients[1].stock_quantity == Decimal("10")


def test_exact_inventory_quantity():
    required = {1: Decimal("10")}

    ingredients = {
        1: SimpleNamespace(
            name="Burger Buns",
            stock_quantity=Decimal("10"),
            unit="pieces"
        )
    }

    validate_availability(required, ingredients)


def test_missing_recipe():
    with pytest.raises(HTTPException) as error:
        calculate_requirements([(1, 2)], [])

    assert error.value.status_code == 409


def test_invalid_order_quantity():
    with pytest.raises(HTTPException) as error:
        calculate_requirements([(1, -1)], [])

    assert error.value.status_code == 422
