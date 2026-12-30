"""Category management."""
from services.data_service import search_rows, text


def add(db, values):
    values = {k: text(v, k) for k, v in values.items()}
    if any(r["category_name"].lower() == values["category_name"].lower()
           for r in db.all("categories")):
        raise ValueError("Category already exists")
    row = db.insert("categories", **values)
    db.save()
    return row


def update(db, record_id, changes):
    """Blank value = keep the old one."""
    row = db.get("categories", record_id)
    row.update({k: text(v, k) for k, v in changes.items() if str(v).strip()})
    db.save()
    return row


def delete(db, record_id):
    row = db.get("categories", record_id)
    if db.where("products", category_id=record_id):
        raise ValueError("Category has products; cannot delete")
    db.all("categories").remove(row)
    db.save()


def search(db, term):
    return search_rows(db, "categories", "category_name", term)
