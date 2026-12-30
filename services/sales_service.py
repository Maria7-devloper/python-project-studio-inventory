"""Sales."""
from services.data_service import now, text
from services.stock_service import check_items, move


def create_sale(db, customer, items):
    """items = [(product_id, quantity)]; price is the product's selling price."""
    customer = text(customer, "Customer name")
    checked = check_items(db, [(i, q, db.get("products", i)["selling_price"]) for i, q in items])
    needed = {}
    for product, qty, _ in checked:
        needed[product["product_id"]] = needed.get(product["product_id"], 0) + qty
    for product_id, qty in needed.items():
        stock = db.get("products", product_id)["quantity"]
        if qty > stock:
            raise ValueError(f"Insufficient stock for product {product_id}: only {stock}")
    sale = db.insert("sales", customer_name=customer, sale_date=now(),
                     total_amount=round(sum(q * p for _, q, p in checked), 2))
    sid = sale["sale_id"]
    for product, qty, price in checked:
        db.insert("sale_items", sale_id=sid, product_id=product["product_id"],
                  quantity=qty, unit_price=price, subtotal=round(qty * price, 2))
        move(db, product, -qty, "OUT", f"SAL-{sid}", "Sale")
    db.save()
    return sale
