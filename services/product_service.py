"""Product management."""
from services.data_service import now, number, search_rows, text


def clean(db, field, value):
    if field in ("purchase_price", "selling_price"):
        return number(value, field)
    if field in ("quantity", "reorder_level"):
        return number(value, field, int)
    if field in ("category_id", "supplier_id"):
        value = number(value, field, int)
        db.get("categories" if field == "category_id" else "suppliers", value)
        return value
    return text(value, field)


def add(db, values):
    values = {k: clean(db, k, v) for k, v in values.items()}
    row = db.insert("products", **values, created_at=now())
    if row["quantity"]:
        db.insert("stock_movements", product_id=row["product_id"], movement_type="IN",
                  quantity=row["quantity"], reference_id="OPENING", movement_date=now(),
                  remarks="Opening stock")
    db.save()
    return row


def update(db, record_id, changes):
    """Blank value = keep the old one. All values are checked before any change."""
    row = db.get("products", record_id)
    row.update({k: clean(db, k, v) for k, v in changes.items() if str(v).strip()})
    db.save()
    return row


def delete(db, record_id):
    row = db.get("products", record_id)
    history = db.where("stock_movements", product_id=record_id)
    if (db.where("purchase_items", product_id=record_id)
            or db.where("sale_items", product_id=record_id)
            or any(m["reference_id"] != "OPENING" for m in history)):
        raise ValueError("Product has transaction history; cannot delete")
    for movement in history:
        db.all("stock_movements").remove(movement)
    db.all("products").remove(row)
    db.save()


def search(db, term):
    return search_rows(db, "products", "product_name", term)
