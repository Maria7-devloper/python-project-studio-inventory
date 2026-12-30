"""Sale record layout: table -> (primary key, fields)."""
TABLES = {
    "sales": ("sale_id",
        "customer_name sale_date total_amount"),
    "sale_items": ("sale_item_id",
        "sale_id product_id quantity unit_price subtotal"),
}
