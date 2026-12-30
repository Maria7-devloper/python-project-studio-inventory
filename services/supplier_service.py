"""Supplier management."""
from services.data_service import search_rows, text


def add(db, values):
    values = {k: text(v, k) for k, v in values.items()}
    row = db.insert("suppliers", **values)
    db.save()
    return row


def update(db, record_id, changes):
    """Blank value = keep the old one."""
    row = db.get("suppliers", record_id)
    row.update({k: text(v, k) for k, v in changes.items() if str(v).strip()})
    db.save()
    return row


def delete(db, record_id):
    row = db.get("suppliers", record_id)
    if (db.where("products", supplier_id=record_id)
            or db.where("purchases", supplier_id=record_id)):
        raise ValueError("Supplier is referenced by records; cannot delete")
    db.all("suppliers").remove(row)
    db.save()


def search(db, term):
    return search_rows(db, "suppliers", "supplier_name", term)
