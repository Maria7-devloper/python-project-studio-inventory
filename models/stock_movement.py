"""Stock Movement record layout: table -> (primary key, fields)."""
TABLES = {
    "stock_movements": ("movement_id",
        "product_id movement_type quantity reference_id movement_date remarks"),
}
