"""Stock changes. Every change creates a movement record."""
from services.data_service import now, number, text


def move(db, product, change, kind, reference, remarks):
    product["quantity"] += change
    db.insert("stock_movements", product_id=product["product_id"], movement_type=kind,
              quantity=change if kind == "ADJUSTMENT" else abs(change),
              reference_id=reference, movement_date=now(), remarks=remarks)


def check_items(db, items):
    """items = [(product_id, quantity, price)]; validated before anything changes."""
    if not items:
        raise ValueError("Add at least one product")
    checked = []
    for product_id, qty, price in items:
        product = db.get("products", product_id)
        qty = number(qty, "quantity", int)
        if qty == 0:
            raise ValueError("Quantity must be more than zero")
        checked.append((product, qty, number(price, "price")))
    return checked


def adjust_stock(db, product_id, new_quantity, reason):
    product = db.get("products", product_id)
    new_quantity = number(new_quantity, "quantity", int)
    reason = text(reason, "Reason")
    if new_quantity == product["quantity"]:
        raise ValueError("Quantity is unchanged")
    move(db, product, new_quantity - product["quantity"], "ADJUSTMENT", "MANUAL", reason)
    db.save()
