"""Purchases."""
from services.data_service import now
from services.stock_service import check_items, move


def create_purchase(db, supplier_id, items):
    db.get("suppliers", supplier_id)
    checked = check_items(db, items)
    purchase = db.insert("purchases", supplier_id=supplier_id, purchase_date=now(),
                         total_amount=round(sum(q * c for _, q, c in checked), 2),
                         status="CONFIRMED")
    pid = purchase["purchase_id"]
    for product, qty, cost in checked:
        db.insert("purchase_items", purchase_id=pid, product_id=product["product_id"],
                  quantity=qty, unit_cost=cost, subtotal=round(qty * cost, 2))
        move(db, product, qty, "IN", f"PUR-{pid}", "Purchase")
    db.save()
    return purchase
