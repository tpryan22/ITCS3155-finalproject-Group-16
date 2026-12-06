from datetime import datetime, timedelta

from api.dependencies.database import SessionLocal
from api.models import model_loader
from api.models.customers import Customer
from api.models.saved_payment_methods import SavedPaymentMethod
from api.models.menu_items import MenuItem
from api.models.orders import Order
from api.models.enums import OrderStatus
from api.controllers import orders as orders_controller
from api.schemas.orders import OrderCreate

# Run seed_menu.py first: orders need menu items with recipes and ingredients in stock.


def seed_database():
    model_loader.index()
    db = SessionLocal()

    try:
        def add_customer(name, email, phone, address):
            customer = db.query(Customer).filter_by(email=email).first()

            if not customer:
                customer = Customer(
                    name=name,
                    email=email,
                    phone=phone,
                    address=address
                )
                db.add(customer)
                db.flush()

            return customer.id

        def add_saved_card(customer_id, brand, last_four, expiration, is_default):
            card = db.query(SavedPaymentMethod).filter_by(
                customer_id=customer_id,
                card_last_four=last_four
            ).first()

            if not card:
                card = SavedPaymentMethod(
                    customer_id=customer_id,
                    card_brand=brand,
                    card_last_four=last_four,
                    expiration=expiration,
                    is_default=is_default
                )
                db.add(card)
                db.flush()

            return card.id

        def menu_id(name):
            item = db.query(MenuItem).filter_by(name=name).first()

            if not item:
                raise SystemExit(
                    f"Menu item '{name}' not found. Run seed_menu.py first."
                )

            return item.id

        def add_order(days_ago, status, items, **details):
            # Orders are identified by name + phone so running this twice doesn't duplicate them.
            existing = db.query(Order).filter_by(
                customer_name=details["customer_name"],
                phone=details["phone"]
            ).first()

            if existing:
                return existing.id

            # Created through the real controller so stock, prices and totals are correct.
            order = orders_controller.create(db, OrderCreate(
                items=[
                    {"menu_item_id": menu_id(name), "amount": amount}
                    for name, amount in items
                ],
                **details
            ))

            # Back-date and set a status so tracking, status updates and
            # date-range filtering have realistic data to work with.
            order.order_date = datetime.now() - timedelta(days=days_ago)
            order.order_status = status
            db.commit()

            return order.id

        # Registered customers
        alice = add_customer("Alice Johnson", "alice@example.com", "704-555-0101", "101 College Ave, Charlotte, NC")
        marcus = add_customer("Marcus Lee", "marcus@example.com", "704-555-0102", "220 University Blvd, Charlotte, NC")
        priya = add_customer("Priya Patel", "priya@example.com", "704-555-0103", None)

        # Saved cards (accounts only)
        add_saved_card(alice, "Visa", "4242", "08/28", True)
        add_saved_card(alice, "Mastercard", "5454", "11/27", False)
        add_saved_card(marcus, "Amex", "1005", "03/29", True)
        db.commit()

        # Account orders
        add_order(
            6, OrderStatus.completed,
            [("Classic Cheeseburger", 2), ("French Fries", 2)],
            customer_id=alice, customer_name="Alice Johnson", phone="704-555-0101",
            email="alice@example.com", order_type="delivery",
            address="101 College Ave, Charlotte, NC"
        )
        add_order(
            3, OrderStatus.completed,
            [("Double Cheeseburger", 1), ("French Fries", 1)],
            customer_id=marcus, customer_name="Marcus Lee", phone="704-555-0102",
            email="marcus@example.com", order_type="takeout",
            special_instructions="No pickles"
        )
        add_order(
            0, OrderStatus.preparing,
            [("Garden Salad", 1), ("Veggie Burger", 1)],
            customer_id=priya, customer_name="Priya Patel", phone="704-555-0103",
            email="priya@example.com", order_type="takeout"
        )

        # Guest orders (no account)
        add_order(
            5, OrderStatus.completed,
            [("Veggie Burger", 2)],
            customer_name="Sam Rivera", phone="704-555-0201", order_type="takeout"
        )
        add_order(
            1, OrderStatus.out_for_delivery,
            [("Classic Cheeseburger", 1), ("Garden Salad", 1)],
            customer_name="Jordan Smith", phone="704-555-0202", email="jordan@example.com",
            order_type="delivery", address="45 Main St, Charlotte, NC",
            special_instructions="Leave at the front desk"
        )
        add_order(
            0, OrderStatus.pending,
            [("French Fries", 3)],
            customer_name="Taylor Kim", phone="704-555-0203", order_type="takeout"
        )

        print("Customer and order data populated successfully!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
