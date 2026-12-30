"""Purchase record layout: table -> (primary key, fields)."""
TABLES = {
    "purchases": ("purchase_id",
        "supplier_id purchase_date total_amount status"),
    "purchase_items": ("purchase_item_id",
        "purchase_id product_id quantity unit_cost subtotal"),
}
