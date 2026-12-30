"""Run: python tests.py  (uses a temporary folder, your data is not touched)."""
import tempfile
from services import (category_service, product_service, purchase_service, sales_service,
                      stock_service, supplier_service)
from services import report_service as rs
from services.data_service import Database

SERVICES = {"categories": category_service, "suppliers": supplier_service,
            "products": product_service}

db = Database(tempfile.mkdtemp())
SERVICES["categories"].add(db, {"category_name": "Electronics", "description": "Devices"})
SERVICES["suppliers"].add(db, dict(supplier_name="TechSource", contact_person="Ali", phone="0300",
                             email="a@example.com", address="Lahore"))
item = dict(product_name="Mouse", category_id=1, supplier_id=1, purchase_price=800,
            selling_price=1200, quantity=5, reorder_level=3)
SERVICES["products"].add(db, item)


def fails(action):
    try:
        action()
    except ValueError:
        return True
    return False


def qty():
    return db.get("products", 1)["quantity"]


tests = [
    ("Purchase 10 units increases stock to 15",
     lambda: purchase_service.create_purchase(db, 1, [(1, 10, 800)]) and qty() == 15),
    ("Sale of 4 units reduces stock to 11",
     lambda: sales_service.create_sale(db, "Sara", [(1, 4)]) and qty() == 11),
    ("Overselling is rejected", lambda: fails(lambda: sales_service.create_sale(db, "X", [(1, 99)]))),
    ("Repeated lines cannot oversell",
     lambda: fails(lambda: sales_service.create_sale(db, "X", [(1, 6), (1, 6)])) and qty() == 11),
    ("Negative price is rejected",
     lambda: fails(lambda: SERVICES["products"].add(db, {**item, "selling_price": -1}))),
    ("Unknown category is rejected",
     lambda: fails(lambda: SERVICES["products"].add(db, {**item, "category_id": 9}))),
    ("Category with products is kept", lambda: fails(lambda: SERVICES["categories"].delete(db, 1))),
    ("Referenced supplier is kept", lambda: fails(lambda: SERVICES["suppliers"].delete(db, 1))),
    ("Product with history is kept", lambda: fails(lambda: SERVICES["products"].delete(db, 1))),
    ("Adjustment to 2 marks low stock",
     lambda: stock_service.adjust_stock(db, 1, 2, "Damaged") or len(rs.stock_status(db, "low")) == 1),
    ("Sales revenue is 4800", lambda: rs.sales_report(db)["Revenue"] == 4800),
    ("Data reloads from JSON", lambda: Database(db.folder).tables == db.tables),
]
passed = 0
for name, check in tests:
    ok = bool(check())
    passed += ok
    print(f"{'PASS' if ok else 'FAIL'} - {name}")
print(f"{passed}/{len(tests)} passed")
