"""Inventory Management System - menu-driven console application."""
from pathlib import Path
from models import SCHEMA
from services import (category_service, product_service, purchase_service, sales_service,
                      stock_service, supplier_service)
from services import report_service as rs
from services.data_service import Database, number

SERVICES = {"categories": category_service, "suppliers": supplier_service,
            "products": product_service}


def show(rows):
    if not rows:
        print("No records found.")
        return
    heads = list(rows[0])
    widths = [max(len(str(h)), *(len(str(r[h])) for r in rows)) for h in heads]
    for line in [heads] + [[r[h] for h in heads] for r in rows]:
        print(" | ".join(str(v).ljust(w) for v, w in zip(line, widths)))


def report(data):
    for label, value in data.items():
        print(f"{label}: {value}")


def ask_int(label):
    return number(input(f"{label}: "), label, int)


def optional(label, kind=int):
    value = input(f"{label} (blank = any): ").strip()
    return number(value, label, kind) if value else None


def menu(title, options):
    """options = [(label, function)]; loops until 0."""
    while True:
        print(f"\n--- {title} ---")
        for n, (label, _) in enumerate(options, 1):
            print(f"{n}. {label}")
        print("0. Back")
        choice = input("Choice: ").strip()
        if choice == "0":
            return
        try:
            if not choice.isdigit() or not 1 <= int(choice) <= len(options):
                raise ValueError("Invalid choice")
            options[int(choice) - 1][1]()
        except ValueError as error:
            print(f"Error: {error}")


def done(message, action, *args):
    action(*args)
    print(message)


def manage(db, table, title):
    key, fields = SCHEMA[table]
    fields = [f for f in fields.split() if f != "created_at"]
    listing = (lambda rows: show(rs.product_view(db, rows))) if table == "products" else show
    options = [
        ("Add", lambda: done("Added.", SERVICES[table].add, db,
                             {f: input(f"{f}: ") for f in fields})),
        ("View all", lambda: listing(db.all(table))),
        ("Search by ID or name", lambda: listing(SERVICES[table].search(db, input("ID or name: ")))),
        ("Update", lambda: update()),
        ("Delete", lambda: done("Deleted.", SERVICES[table].delete, db, ask_int(key))),
    ]

    def update():
        record_id = ask_int(key)
        db.get(table, record_id)
        # Stock quantity changes only through Stock Management, so history stays complete.
        changes = {f: input(f"New {f} (blank = keep): ") for f in fields if f != "quantity"}
        done("Updated.", SERVICES[table].update, db, record_id, changes)

    menu(title, options)


def read_items(with_cost):
    items = []
    while True:
        product = input("Product ID (blank = finish): ").strip()
        if not product:
            return items
        item = [number(product, "Product ID", int), ask_int("Quantity")]
        if with_cost:
            item.append(number(input("Unit cost: "), "Unit cost"))
        items.append(tuple(item))


def confirmed():
    return input("Confirm? (y/n): ").strip().lower() == "y"


def purchases(db):
    def new():
        supplier = ask_int("Supplier ID")
        db.get("suppliers", supplier)
        items = read_items(True)
        print("Total:", sum(q * c for _, q, c in items))
        if confirmed():
            row = purchase_service.create_purchase(db, supplier, items)
            show(rs.purchase_view(db, [row]))

    menu("Purchase Management", [("New purchase", new),
                                 ("History", lambda: show(rs.purchase_view(db)))])


def sales(db):
    def new():
        customer = input("Customer name: ")
        items = read_items(False)
        if confirmed():
            row = sales_service.create_sale(db, customer, items)
            print("\n===== RECEIPT =====")
            show(rs.sale_view(db, [row]))
            print("TOTAL: Rs.", row["total_amount"])

    menu("Sales Management", [("New sale", new),
                              ("History", lambda: show(rs.sale_view(db)))])


def stock(db):
    menu("Stock Management", [
        ("Current stock", lambda: show(rs.product_view(db))),
        ("Adjust quantity", lambda: done("Stock adjusted.", stock_service.adjust_stock, db,
                                         ask_int("Product ID"), ask_int("New quantity"),
                                         input("Reason: "))),
        ("All movements", lambda: show(rs.movement_view(db))),
        ("Movements of a product",
         lambda: show(rs.product_transactions(db, ask_int("Product ID")))),
        ("Low stock", lambda: show(rs.product_view(db, rs.stock_status(db, "low")))),
        ("Out of stock", lambda: show(rs.product_view(db, rs.stock_status(db, "out")))),
    ])


def relations(db):
    def by(table, key, label, view):
        value = ask_int(label)
        db.get({"category_id": "categories", "supplier_id": "suppliers",
                "sale_id": "sales"}[key], value)
        show(view(db, db.where(table, **{key: value})))

    menu("Relationship Reports", [
        ("Product + Category + Supplier", lambda: show(rs.product_view(db))),
        ("Purchase + Supplier + Items + Products", lambda: show(rs.purchase_view(db))),
        ("Sale + Items + Products", lambda: show(rs.sale_view(db))),
        ("Product + Stock Movements", lambda: show(rs.movement_view(db))),
        ("Products in a category",
         lambda: by("products", "category_id", "Category ID", rs.product_view)),
        ("Products of a supplier",
         lambda: by("products", "supplier_id", "Supplier ID", rs.product_view)),
        ("Purchases of a supplier",
         lambda: by("purchases", "supplier_id", "Supplier ID", rs.purchase_view)),
        ("Items in a sale", lambda: by("sales", "sale_id", "Sale ID", rs.sale_view)),
        ("Transactions of a product",
         lambda: show(rs.product_transactions(db, ask_int("Product ID")))),
    ])


def filtering(db):
    def products():
        status = input("Stock status available/low/out (blank = any): ").strip().lower()
        if status not in ("", "available", "low", "out"):
            raise ValueError("Invalid status")
        rows = rs.filter_products(db, optional("Category ID"), optional("Supplier ID"),
                                  optional("Min price", float), optional("Max price", float),
                                  status or None)
        key = input("Sort by name/price/cost/qty [name]: ").strip() or "name"
        if key not in ("name", "price", "cost", "qty"):
            raise ValueError("Invalid sort key")
        reverse = input("Descending? (y/n): ").lower() == "y"
        show(rs.sort_rows(rs.product_view(db, rows), "product" if key == "name" else key, reverse))

    def transactions(table, view, amount=True):
        date = input("Date YYYY-MM-DD (blank = any): ").strip()
        supplier = optional("Supplier ID") if table == "purchases" else None
        product = optional("Product ID")
        kind = input("Type IN/OUT/ADJUSTMENT (blank = any): ").strip() if not amount else None
        rows = rs.filter_transactions(db, table, date, supplier, product, kind)
        if amount:
            key = input("Sort by date/total [date]: ").strip() or "date"
            if key not in ("date", "total"):
                raise ValueError("Invalid sort key")
            reverse = input("Descending? (y/n): ").lower() == "y"
            show(rs.sort_rows(view(db, rows), key, reverse))
        else:
            show(view(db, rows))

    menu("Filtering and Sorting", [
        ("Products", products),
        ("Purchases", lambda: transactions("purchases", rs.purchase_view)),
        ("Sales", lambda: transactions("sales", rs.sale_view)),
        ("Stock movements",
         lambda: transactions("stock_movements", rs.movement_view, False)),
    ])


def reports(db):
    def inventory():
        if not db.all("products"):
            raise ValueError("Add products first")
        report(rs.inventory_report(db))

    menu("Reports and Analytics", [
        ("Inventory", inventory),
        ("Supplier", lambda: report(rs.supplier_report(db))),
        ("Sales", lambda: report(rs.sales_report(db))),
        ("Purchase", lambda: report(rs.purchase_report(db))),
    ])


def main():
    db = Database(Path(__file__).parent / "data")
    sections = [
        ("Category Management", lambda: manage(db, "categories", "Categories")),
        ("Supplier Management", lambda: manage(db, "suppliers", "Suppliers")),
        ("Product Management", lambda: manage(db, "products", "Products")),
        ("Purchase Management", lambda: purchases(db)),
        ("Sales Management", lambda: sales(db)),
        ("Stock Management", lambda: stock(db)),
        ("Product Relationship Reports", lambda: relations(db)),
        ("Filtering and Sorting", lambda: filtering(db)),
        ("Inventory Reports and Analytics", lambda: reports(db)),
    ]
    while True:
        print("\n===== INVENTORY MANAGEMENT SYSTEM =====")
        for n, (label, _) in enumerate(sections, 1):
            print(f"{n}. {label}")
        print("10. Exit")
        choice = input("Choice: ").strip()
        if choice == "10":
            break
        if choice.isdigit() and 1 <= int(choice) <= len(sections):
            sections[int(choice) - 1][1]()
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")
