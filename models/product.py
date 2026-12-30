"""Product record layout: table -> (primary key, fields)."""
TABLES = {
    "products": ("product_id",
        "product_name category_id supplier_id purchase_price selling_price quantity reorder_level created_at"),
}
