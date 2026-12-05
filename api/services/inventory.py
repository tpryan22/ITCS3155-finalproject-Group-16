from collections import defaultdict
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..models.ingredients import Ingredient
from ..models.menu_items import MenuItem
from ..models.recipes import Recipe


def calculate_requirements(items, recipes):
    required = defaultdict(Decimal)
    recipes_by_item = defaultdict(list)

    for recipe in recipes:
        recipes_by_item[recipe.menu_item_id].append(recipe)

    for menu_item_id, amount in items:
        if amount <= 0:
            raise HTTPException(
                status_code=422,
                detail="Order quantity must be greater than zero"
            )

        item_recipes = recipes_by_item[menu_item_id]

        if not item_recipes:
            raise HTTPException(
                status_code=409,
                detail=f"No recipe configured for menu item {menu_item_id}"
            )

        for recipe in item_recipes:
            required[recipe.ingredient_id] += (
                recipe.quantity_required * amount
            )

    return dict(required)


def validate_availability(required, ingredients):
    shortages = []

    for ingredient_id, quantity in required.items():
        ingredient = ingredients.get(ingredient_id)

        if ingredient is None:
            raise HTTPException(
                status_code=404,
                detail=f"Ingredient {ingredient_id} not found"
            )

        if ingredient.stock_quantity < quantity:
            shortages.append(
                f"{ingredient.name}: "
                f"required {quantity} {ingredient.unit}, "
                f"available {ingredient.stock_quantity} "
                f"{ingredient.unit}"
            )

    if shortages:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Insufficient ingredients",
                "shortages": shortages
            }
        )


def reserve_ingredients(db: Session, items):
    items = list(items)

    if not items:
        raise HTTPException(
            status_code=422,
            detail="Order must contain at least one item"
        )

    menu_item_ids = {item_id for item_id, amount in items}

    menu_items = db.query(MenuItem).filter(
        MenuItem.id.in_(menu_item_ids)
    ).all()

    found_items = {item.id: item for item in menu_items}

    for item_id in menu_item_ids:
        item = found_items.get(item_id)

        if item is None:
            raise HTTPException(
                status_code=404,
                detail=f"Menu item {item_id} not found"
            )

        if not item.is_active:
            raise HTTPException(
                status_code=409,
                detail=f"{item.name} is currently unavailable"
            )

    recipes = db.query(Recipe).filter(
        Recipe.menu_item_id.in_(menu_item_ids)
    ).all()

    required = calculate_requirements(items, recipes)

    ingredient_records = db.query(Ingredient).filter(
        Ingredient.id.in_(required.keys())
    ).order_by(
        Ingredient.id
    ).populate_existing().with_for_update().all()

    ingredients = {
        ingredient.id: ingredient
        for ingredient in ingredient_records
    }

    validate_availability(required, ingredients)

    for ingredient_id, quantity in required.items():
        ingredients[ingredient_id].stock_quantity -= quantity

    return required
