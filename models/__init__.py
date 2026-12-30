from models import category, supplier, product, purchase, sale, stock_movement

SCHEMA = {}
for model in (category, supplier, product, purchase, sale, stock_movement):
    SCHEMA.update(model.TABLES)
