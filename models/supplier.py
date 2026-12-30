"""Supplier record layout: table -> (primary key, fields)."""
TABLES = {
    "suppliers": ("supplier_id",
        "supplier_name contact_person phone email address"),
}
