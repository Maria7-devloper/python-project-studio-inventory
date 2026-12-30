"""Join-like operations, filtering, sorting and reports."""
from collections import defaultdict


def name_of(db, table, record_id, field):
    return db.get(table, record_id)[field]


def product_view(db, rows=None):
    return [{"id": p["product_id"], "product": p["product_name"],
             "category": name_of(db, "categories", p["category_id"], "category_name"),
             "supplier": name_of(db, "suppliers", p["supplier_id"], "supplier_name"),
             "cost": p["purchase_price"], "price": p["selling_price"], "qty": p["quantity"]}
            for p in (db.all("products") if rows is None else rows)]


def purchase_view(db, rows=None):
    result = []
    for p in (db.all("purchases") if rows is None else rows):
        for i in db.where("purchase_items", purchase_id=p["purchase_id"]):
            result.append({
                "purchase": p["purchase_id"], "date": p["purchase_date"],
                "supplier": name_of(db, "suppliers", p["supplier_id"], "supplier_name"),
                "product": name_of(db, "products", i["product_id"], "product_name"),
                "qty": i["quantity"], "unit_cost": i["unit_cost"],
                "subtotal": i["subtotal"], "total": p["total_amount"]})
    return result


def sale_view(db, rows=None):
    result = []
    for s in (db.all("sales") if rows is None else rows):
        for i in db.where("sale_items", sale_id=s["sale_id"]):
            result.append({
                "sale": s["sale_id"], "date": s["sale_date"], "customer": s["customer_name"],
                "product": name_of(db, "products", i["product_id"], "product_name"),
                "qty": i["quantity"], "unit_price": i["unit_price"],
                "subtotal": i["subtotal"], "total": s["total_amount"]})
    return result


def movement_view(db, rows=None):
    return [{"product": name_of(db, "products", m["product_id"], "product_name"),
             "type": m["movement_type"], "qty": m["quantity"], "date": m["movement_date"],
             "reference": m["reference_id"], "remarks": m["remarks"]}
            for m in (db.all("stock_movements") if rows is None else rows)]


def product_transactions(db, product_id):
    db.get("products", product_id)
    return movement_view(db, db.where("stock_movements", product_id=product_id))


def stock_status(db, status):
    test = {"available": lambda p: p["quantity"] > 0,
            "low": lambda p: 0 < p["quantity"] <= p["reorder_level"],
            "out": lambda p: p["quantity"] == 0}[status]
    return [p for p in db.all("products") if test(p)]


def filter_products(db, category=None, supplier=None, low=None, high=None, status=None):
    rows = stock_status(db, status) if status else db.all("products")
    return [p for p in rows
            if (category is None or p["category_id"] == category)
            and (supplier is None or p["supplier_id"] == supplier)
            and (low is None or p["selling_price"] >= low)
            and (high is None or p["selling_price"] <= high)]


def filter_transactions(db, table, date=None, supplier=None, product=None, kind=None):
    """table is purchases, sales or stock_movements."""
    date_key = {"purchases": "purchase_date", "sales": "sale_date",
                "stock_movements": "movement_date"}[table]
    rows = [r for r in db.all(table) if not date or r[date_key].startswith(date)]
    if supplier is not None and table == "purchases":
        rows = [r for r in rows if r["supplier_id"] == supplier]
    if product is not None:
        if table == "stock_movements":
            rows = [r for r in rows if r["product_id"] == product]
        else:
            items, key = (("purchase_items", "purchase_id") if table == "purchases"
                          else ("sale_items", "sale_id"))
            ids = {i[key] for i in db.where(items, product_id=product)}
            rows = [r for r in rows if r[key] in ids]
    if kind and table == "stock_movements":
        rows = [r for r in rows if r["movement_type"] == kind.upper()]
    return rows


def sort_rows(rows, key, reverse=False):
    return sorted(rows, reverse=reverse,
                  key=lambda r: r[key].lower() if isinstance(r[key], str) else r[key])


def totals(rows, key, value):
    result = defaultdict(int)
    for row in rows:
        result[row[key]] += row[value]
    return dict(result)


def best(data):
    if not data:
        return "None"
    top = max(data.values())
    return ", ".join(str(k) for k, v in data.items() if v == top) + f" ({top})"


def inventory_report(db):
    products = db.all("products")
    names = lambda rows: ", ".join(p["product_name"] for p in rows) or "None"
    prices = [p["selling_price"] for p in products]
    return {
        "Total products": len(products),
        "Total categories": len(db.all("categories")),
        "Total stock quantity": sum(p["quantity"] for p in products),
        "Stock purchase value": sum(p["quantity"] * p["purchase_price"] for p in products),
        "Potential selling value": sum(p["quantity"] * p["selling_price"] for p in products),
        "Low stock": names(stock_status(db, "low")),
        "Out of stock": names(stock_status(db, "out")),
        "Highest priced": names(p for p in products if p["selling_price"] == max(prices)),
        "Lowest priced": names(p for p in products if p["selling_price"] == min(prices)),
    }


def supplier_report(db):
    report = {"Total suppliers": len(db.all("suppliers"))}
    spent = {}
    for s in db.all("suppliers"):
        sid, name = s["supplier_id"], s["supplier_name"]
        supplied = [p["product_name"] for p in db.where("products", supplier_id=sid)]
        amount = sum(p["total_amount"] for p in db.where("purchases", supplier_id=sid))
        if amount:
            spent[name] = amount
        report[name] = f"products: {', '.join(supplied) or 'None'}; purchases: {amount}"
    report["Highest purchase value"] = best(spent)
    return report


def sales_report(db):
    sales, view = db.all("sales"), sale_view(db)
    by_date = defaultdict(float)
    for s in sales:
        by_date[s["sale_date"][:10]] += s["total_amount"]
    return {
        "Total sales": len(sales),
        "Revenue": sum(s["total_amount"] for s in sales),
        "Products sold (units)": sum(r["qty"] for r in view),
        "Best-selling product": best(totals(view, "product", "qty")),
        "Highest-value sale": best({f"Sale {s['sale_id']}": s["total_amount"] for s in sales}),
        "Sales by date": dict(by_date),
    }


def purchase_report(db):
    purchases, view = db.all("purchases"), purchase_view(db)
    times = defaultdict(int)
    for row in view:
        times[row["product"]] += 1
    by_supplier = defaultdict(float)
    for p in purchases:
        by_supplier[name_of(db, "suppliers", p["supplier_id"], "supplier_name")] += p["total_amount"]
    return {
        "Total purchases": len(purchases),
        "Expenditure": sum(p["total_amount"] for p in purchases),
        "Most frequently purchased": best(times),
        "By supplier": dict(by_supplier),
    }
