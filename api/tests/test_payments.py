from decimal import Decimal

import pytest
from fastapi import HTTPException

from ..models.customers import Customer
from ..models.saved_payment_methods import SavedPaymentMethod
from ..models.enums import OrderStatus, PaymentStatus
from ..controllers import payments as controller
from ..controllers import orders as orders_controller
from ..controllers import order_details as details_controller
from ..schemas.payments import PaymentCreate, PaymentUpdate
from ..schemas.order_details import OrderDetailUpdate
from .test_orders import make_db, guest_order


def make_account_order():
    db, burger, double, patty = make_db()
    customer = Customer(name="Alice", email="alice@example.com", phone="555-0101")
    other = Customer(name="Bob", email="bob@example.com", phone="555-0102")
    db.add_all([customer, other])
    db.flush()
    card = SavedPaymentMethod(customer_id=customer.id, card_brand="Visa", card_last_four="4242", expiration="08/28")
    other_card = SavedPaymentMethod(customer_id=other.id, card_brand="Amex", card_last_four="1005", expiration="03/29")
    db.add_all([card, other_card])
    db.commit()
    order = orders_controller.create(db, guest_order(
        [{"menu_item_id": burger.id, "amount": 2}], customer_id=customer.id, customer_name="Alice"
    ))
    return db, order, card, other_card


def test_saved_card_payment_marks_paid_and_confirms_order():
    db, order, card, other_card = make_account_order()

    payment = controller.create(db, PaymentCreate(
        order_id=order.id, method="card", amount=order.total, saved_payment_method_id=card.id
    ))

    assert payment.status == PaymentStatus.paid
    assert payment.paid_at is not None
    assert payment.card_last_four == "4242"  # copied from the saved card
    assert orders_controller.read_one(db, order.id).order_status == OrderStatus.confirmed


def test_cash_payment_stays_pending_until_staff_marks_it_paid():
    db, order, card, other_card = make_account_order()

    payment = controller.create(db, PaymentCreate(order_id=order.id, method="cash", amount=order.total))
    assert payment.status == PaymentStatus.pending
    assert payment.paid_at is None

    payment = controller.update(db, payment.id, PaymentUpdate(status="paid"))
    assert payment.status == PaymentStatus.paid
    assert payment.paid_at is not None


def test_payment_amount_must_match_order_total():
    db, order, card, other_card = make_account_order()

    with pytest.raises(HTTPException) as error:
        controller.create(db, PaymentCreate(order_id=order.id, method="cash", amount=Decimal("1.00")))
    assert error.value.status_code == 422


def test_cannot_use_another_customers_saved_card():
    db, order, card, other_card = make_account_order()

    with pytest.raises(HTTPException) as error:
        controller.create(db, PaymentCreate(
            order_id=order.id, method="card", amount=order.total, saved_payment_method_id=other_card.id
        ))
    assert error.value.status_code == 403


def test_guest_card_payment_needs_last_four():
    db, burger, double, patty = make_db()
    order = orders_controller.create(db, guest_order([{"menu_item_id": burger.id, "amount": 1}]))

    with pytest.raises(HTTPException) as error:
        controller.create(db, PaymentCreate(order_id=order.id, method="card", amount=order.total))
    assert error.value.status_code == 422

    payment = controller.create(db, PaymentCreate(
        order_id=order.id, method="card", amount=order.total, card_last_four="1234"
    ))
    assert payment.saved_payment_method_id is None


def test_one_payment_per_order_and_paid_order_is_locked():
    db, order, card, other_card = make_account_order()
    controller.create(db, PaymentCreate(order_id=order.id, method="cash", amount=order.total))

    with pytest.raises(HTTPException) as error:
        controller.create(db, PaymentCreate(order_id=order.id, method="cash", amount=order.total))
    assert error.value.status_code == 409

    with pytest.raises(HTTPException) as error:
        details_controller.update(db, order.order_details[0].id, OrderDetailUpdate(amount=5))
    assert error.value.status_code == 409

    with pytest.raises(HTTPException) as error:
        orders_controller.delete(db, order.id)
    assert error.value.status_code == 409


def test_cannot_pay_for_cancelled_order():
    db, order, card, other_card = make_account_order()
    orders_controller.update_status(db, order.id, OrderStatus.cancelled)

    with pytest.raises(HTTPException) as error:
        controller.create(db, PaymentCreate(order_id=order.id, method="cash", amount=order.total))
    assert error.value.status_code == 409


def test_delete_payment():
    db, order, card, other_card = make_account_order()
    payment = controller.create(db, PaymentCreate(order_id=order.id, method="cash", amount=order.total))

    controller.delete(db, payment.id)

    with pytest.raises(HTTPException) as error:
        controller.read_one(db, payment.id)
    assert error.value.status_code == 404
