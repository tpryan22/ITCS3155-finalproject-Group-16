from api.dependencies.database import SessionLocal
from api.models import model_loader
from api.models.categories import Category
from api.models.ingredients import Ingredient
from api.models.menu_items import MenuItem
from api.models.recipes import Recipe


def seed_database():
    db = SessionLocal()

    try:
        def add_category(name):
            category = db.query(Category).filter_by(name=name).first()

            if not category:
                category = Category(name=name)
                db.add(category)
                db.flush()

            return category.id

        def add_ingredient(name, stock, unit, threshold):
            ingredient = db.query(Ingredient).filter_by(name=name).first()

            if not ingredient:
                ingredient = Ingredient(
                    name=name,
                    stock_quantity=stock,
                    unit=unit,
                    low_stock_threshold=threshold
                )
                db.add(ingredient)
                db.flush()

            return ingredient.id

        def add_menu_item(name, description, price, calories, category_id):
            item = db.query(MenuItem).filter_by(
                name=name,
                category_id=category_id
            ).first()

            if not item:
                item = MenuItem(
                    name=name,
                    description=description,
                    price=price,
                    calories=calories,
                    category_id=category_id,
                    is_active=True
                )
                db.add(item)
                db.flush()

            return item.id

        def add_recipe(menu_item_id, ingredient_id, quantity):
            recipe = db.query(Recipe).filter_by(
                menu_item_id=menu_item_id,
                ingredient_id=ingredient_id
            ).first()

            if not recipe:
                recipe = Recipe(
                    menu_item_id=menu_item_id,
                    ingredient_id=ingredient_id,
                    quantity_required=quantity
                )
                db.add(recipe)

        # Categories
        burgers = add_category("Burgers")
        vegetarian = add_category("Vegetarian")
        sides = add_category("Sides")

        # Ingredients
        buns = add_ingredient("Burger Buns", 50, "pieces", 10)
        beef = add_ingredient("Beef Patties", 40, "pieces", 10)
        cheese = add_ingredient("Cheese Slices", 50, "pieces", 10)
        lettuce = add_ingredient("Lettuce", 1000, "grams", 100)
        tomatoes = add_ingredient("Tomatoes", 1000, "grams", 100)
        cucumber = add_ingredient("Cucumber", 1000, "grams", 100)
        veggie_patties = add_ingredient("Veggie Patties", 30, "pieces", 5)
        potatoes = add_ingredient("Potatoes", 2000, "grams", 200)
        oil = add_ingredient("Cooking Oil", 2000, "milliliters", 200)

        # Menu items
        cheeseburger = add_menu_item(
            "Classic Cheeseburger",
            "Beef patty with cheese, lettuce and tomato",
            10.99, 650, burgers
        )

        double_burger = add_menu_item(
            "Double Cheeseburger",
            "Two beef patties with cheese",
            13.99, 900, burgers
        )

        salad = add_menu_item(
            "Garden Salad",
            "Fresh lettuce, tomatoes and cucumbers",
            7.99, 250, vegetarian
        )

        veggie_burger = add_menu_item(
            "Veggie Burger",
            "Vegetable patty with lettuce and tomato",
            9.99, 450, vegetarian
        )

        fries = add_menu_item(
            "French Fries",
            "Crispy golden french fries",
            3.99, 350, sides
        )

        # Cheeseburger recipe
        add_recipe(cheeseburger, buns, 1)
        add_recipe(cheeseburger, beef, 1)
        add_recipe(cheeseburger, cheese, 1)
        add_recipe(cheeseburger, lettuce, 20)
        add_recipe(cheeseburger, tomatoes, 30)

        # Double cheeseburger recipe
        add_recipe(double_burger, buns, 1)
        add_recipe(double_burger, beef, 2)
        add_recipe(double_burger, cheese, 2)

        # Garden salad recipe
        add_recipe(salad, lettuce, 100)
        add_recipe(salad, tomatoes, 50)
        add_recipe(salad, cucumber, 50)

        # Veggie burger recipe
        add_recipe(veggie_burger, buns, 1)
        add_recipe(veggie_burger, veggie_patties, 1)
        add_recipe(veggie_burger, lettuce, 20)
        add_recipe(veggie_burger, tomatoes, 30)

        # French fries recipe
        add_recipe(fries, potatoes, 150)
        add_recipe(fries, oil, 20)

        db.commit()
        print("Menu and inventory data populated successfully!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
