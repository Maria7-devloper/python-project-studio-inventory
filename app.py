"""Web dashboard. Uses the same services as main.py. Run: python app.py"""
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from models import SCHEMA
from services import auth_service as auth
from services import (category_service, product_service, purchase_service, sales_service,
                      stock_service, supplier_service)
from services import report_service as rs
from services.data_service import Database, number
from pathlib import Path

SERVICES = {"categories": category_service, "suppliers": supplier_service,
            "products": product_service}

app = Flask(__name__)
app.secret_key = auth.secret_key(Path(__file__).parent / ".secret_key")
app.config.update(SESSION_COOKIE_SAMESITE="Strict", SESSION_COOKIE_HTTPONLY=True)
DATA = Path(__file__).parent / "data"
MASTERS = ("categories", "suppliers", "products")


def admin_file():
    return Path(app.config.get("DATA", DATA)) / "admin.json"


@app.before_request
def require_admin():
    """Every page except login and static files needs a signed-in admin."""
    if request.endpoint not in ("login", "static") and not session.get("admin"):
        return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("admin"):
        return redirect(url_for("dashboard"))
    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        if auth.verify(admin_file(), username, request.form.get("password", "")):
            session.clear()
            session["admin"] = username.strip()
            return redirect(url_for("dashboard"))
        error = "Incorrect username or password."
    return render_template("login.html", error=error,
                           setup=not auth.admin_exists(admin_file()))


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.before_request
def load():
    g.db = Database(app.config.get("DATA", DATA))


@app.errorhandler(ValueError)
def invalid(error):
    flash(str(error), "error")
    return redirect(request.referrer or url_for("dashboard"))


def saved(message, endpoint, **args):
    flash(message, "ok")
    return redirect(url_for(endpoint, **args))


def num(name, kind=int):
    value = request.args.get(name, "").strip()
    return number(value, name, kind) if value else None


def sort(rows, allowed):
    key = request.args.get("sort", "")
    return rs.sort_rows(rows, key, request.args.get("desc") == "1") if key in allowed else rows


def fields(table):
    return [f for f in SCHEMA[table][1].split() if f != "created_at"]


@app.route("/")
def dashboard():
    return render_template("dashboard.html", inv=g.db.all("products") and rs.inventory_report(g.db),
                           sales=rs.sales_report(g.db), low=rs.product_view(
                               g.db, [p for p in g.db.all("products")
                                      if p["quantity"] <= p["reorder_level"]]),
                           recent=g.db.all("sales")[-5:][::-1])


@app.route("/m/<table>", methods=["GET", "POST"])
def master(table):
    if table not in MASTERS:
        abort(404)
    if request.method == "POST":
        SERVICES[table].add(g.db, {f: request.form.get(f, "") for f in fields(table)})
        return saved("Record added.", "master", table=table)
    term = request.args.get("q", "").strip()
    rows = SERVICES[table].search(g.db, term) if term else g.db.all(table)
    if table == "products":
        found = {p["product_id"] for p in rows}
        matched = rs.filter_products(g.db, num("category_id"), num("supplier_id"),
                                     num("min", float), num("max", float),
                                     request.args.get("status") if request.args.get("status")
                                     in ("available", "low", "out") else None)
        rows = sort(rs.product_view(g.db, [p for p in matched if p["product_id"] in found]),
                    ("product", "price", "cost", "qty"))
        ids = [r["id"] for r in rows]
    else:
        ids = [r[SCHEMA[table][0]] for r in rows]
    return render_template("master.html", table=table, rows=rows, ids=ids, fields=fields(table))


@app.route("/m/<table>/<int:record_id>/edit", methods=["GET", "POST"])
def edit(table, record_id):
    if table not in MASTERS:
        abort(404)
    row = g.db.get(table, record_id)
    editable = [f for f in fields(table) if f != "quantity"]
    if request.method == "POST":
        SERVICES[table].update(g.db, record_id, {f: request.form.get(f, "") for f in editable})
        return saved("Record updated.", "master", table=table)
    return render_template("edit.html", table=table, row=row, fields=editable)


@app.post("/m/<table>/<int:record_id>/delete")
def delete(table, record_id):
    if table not in MASTERS:
        abort(404)
    SERVICES[table].delete(g.db, record_id)
    return saved("Record deleted.", "master", table=table)


def form_items(with_cost):
    items = []
    for product, qty, cost in zip(request.form.getlist("product"), request.form.getlist("qty"),
                                  request.form.getlist("cost") or [""] * 99):
        if product:
            item = [number(product, "Product", int), qty]
            items.append(tuple(item + [cost] if with_cost else item))
    return items


@app.route("/<any(purchases, sales):kind>", methods=["GET", "POST"])
def trade(kind):
    buying = kind == "purchases"
    if request.method == "POST":
        if buying:
            supplier = number(request.form.get("supplier_id"), "Supplier", int)
            purchase_service.create_purchase(g.db, supplier, form_items(True))
            return saved("Purchase confirmed, stock increased.", "trade", kind=kind)
        sale = sales_service.create_sale(g.db, request.form.get("customer", ""), form_items(False))
        return saved("Sale completed.", "receipt", sale_id=sale["sale_id"])
    found = rs.filter_transactions(g.db, kind, request.args.get("date"),
                                   num("supplier_id"), num("product_id"))
    view = rs.purchase_view if buying else rs.sale_view
    return render_template("trade.html", kind=kind, buying=buying,
                           rows=sort(view(g.db, found), ("date", "total")))


@app.route("/sale/<int:sale_id>")
def receipt(sale_id):
    sale = g.db.get("sales", sale_id)
    return render_template("receipt.html", sale=sale, rows=rs.sale_view(g.db, [sale]))


@app.route("/stock", methods=["GET", "POST"])
def stock():
    if request.method == "POST":
        stock_service.adjust_stock(g.db, number(request.form.get("product_id"), "Product", int),
                        request.form.get("quantity"), request.form.get("reason", ""))
        return saved("Stock adjusted.", "stock")
    found = rs.filter_transactions(g.db, "stock_movements", request.args.get("date"),
                                   product=num("product_id"), kind=request.args.get("type"))
    return render_template("stock.html", current=rs.product_view(g.db),
                           rows=rs.movement_view(g.db, found))


@app.route("/reports")
def reports():
    data = {"Supplier report": rs.supplier_report(g.db), "Sales report": rs.sales_report(g.db),
            "Purchase report": rs.purchase_report(g.db)}
    if g.db.all("products"):
        data = {"Inventory report": rs.inventory_report(g.db), **data}
    return render_template("reports.html", data=data)


if __name__ == "__main__":
    app.run()
