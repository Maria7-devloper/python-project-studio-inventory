<p align="center"><img src="assets/banner.svg" alt="banner" width="900"></p>

# Inventory Management System

<p align="center">
  <a href="https://Maria7-devloper.github.io/python-project-studio-inventory/">
    <img src="https://img.shields.io/badge/Live_Preview-Open_App-128a7e?style=for-the-badge" alt="Live Preview">
  </a>
</p>

<p align="center"><a href="#system-features">Features</a> | <a href="#database-design">Database</a> | <a href="#installation-and-execution">Installation</a> | <a href="#screenshots">Screenshots</a> | <a href="#testing-and-test-results">Testing</a></p>

## Project Overview
A retail inventory system in Python with JSON storage, offering a menu-driven console app and a  web dashboard.

## System Features
<p align="center"><img src="assets/features.svg" alt="features" width="900"></p>

Category, supplier and product management; purchases; sales with receipt; stock adjustment and history; relationship reports; filtering, sorting and analytics.

## Database Design
![ER diagram](database_design/inventory_erd.png)

| Entity | Primary key | Foreign keys |
|---|---|---|
| categories | category_id | - |
| suppliers | supplier_id | - |
| products | product_id | category_id, supplier_id |
| purchases | purchase_id | supplier_id |
| purchase_items | purchase_item_id | purchase_id, product_id |
| sales | sale_id | - |
| sale_items | sale_item_id | sale_id, product_id |
| stock_movements | movement_id | product_id |

### Entity fields
| Entity | Fields |
|---|---|
| categories | category_id, category_name, description |
| suppliers | supplier_id, supplier_name, contact_person, phone, email, address |
| products | product_id, product_name, category_id, supplier_id, purchase_price, selling_price, quantity, reorder_level, created_at |
| purchases | purchase_id, supplier_id, purchase_date, total_amount, status |
| purchase_items | purchase_item_id, purchase_id, product_id, quantity, unit_cost, subtotal |
| sales | sale_id, customer_name, sale_date, total_amount |
| sale_items | sale_item_id, sale_id, product_id, quantity, unit_price, subtotal |
| stock_movements | movement_id, product_id, movement_type, quantity, reference_id, movement_date, remarks |

### Relationships
| Relationship | Type |
|---|---|
| Category to Products | One-to-many |
| Supplier to Products | One-to-many |
| Supplier to Purchases | One-to-many |
| Purchase to Purchase Items | One-to-many |
| Product to Purchase Items | One-to-many |
| Sale to Sale Items | One-to-many |
| Product to Sale Items | One-to-many |
| Product to Stock Movements | One-to-many |

Purchases-Products and Sales-Products are many-to-many through the item tables. IDs are generated automatically, so they cannot be duplicated.

## Join Operations
<p align="center"><img src="assets/joins.svg" alt="joins" width="900"></p>

Records store IDs only. `report_service.py` looks up the related record when displaying. Example: `product_view` uses `category_id` to fetch `category_name` and `supplier_id` to fetch `supplier_name`.

```python
category = db.get("categories", product["category_id"])["category_name"]
supplier = db.get("suppliers", product["supplier_id"])["supplier_name"]
```
Output: `{'id': 1, 'product': 'Mouse', 'category': 'Electronics', 'supplier': 'TechSource', 'cost': 800.0, 'price': 1200.0, 'qty': 13}`

Purchases join `purchases`, `suppliers`, `purchase_items` and `products`; sales join `sales`, `sale_items` and `products`; history joins `products` and `stock_movements`.

## Filtering and Sorting
Products: category, supplier, price range, stock status; sort by name, price, cost or quantity, ascending or descending. Transactions: date, supplier (purchases), product, movement type; purchases and sales sort by date or total. Example: category 1, price 1000-10000, sort by price descending. Result: Keyboard (Rs 2200.0), Mouse (Rs 1200.0).

## Python Concepts Used
<p align="center"><img src="assets/stock_flow.svg" alt="stock flow" width="900"></p>

Lists, dictionaries, functions, lambdas, loops, conditions, comprehensions, `sorted()`, exception handling, modules, JSON file handling.

| Concept | Where it is used |
|---|---|
| Lists and dictionaries | Each table is a list of dictionaries |
| Functions | One function per operation in `services/` |
| Loops and conditions | Menus, stock checks, filters |
| Exceptions | `ValueError` for invalid input, caught in the menu and web app |
| File handling | JSON load and save in `data_service.py` |

## Project Structure
<p align="center"><img src="assets/architecture.svg" alt="architecture" width="900"></p>

- `main.py`: menus and input
- `app.py`, `templates/`, `static/`: web dashboard
- `models/entities.py`: entity fields and primary keys
- `services/data_service.py`: JSON load/save and lookups
- `services/master_service.py`: categories, suppliers, products
- `services/transaction_service.py`: purchases, sales, stock
- `services/report_service.py`: joins, filters, sorting, reports
- `data/`: JSON files (with sample data)
- `tests.py`: automated tests

## Installation and Execution
Python 3.8 or later. The web dashboard needs Flask (`pip install -r requirements.txt`), then create the admin once with `python create_admin.py`, then `python app.py` and open http://127.0.0.1:5000. Do not run both interfaces at the same time.

    python main.py
    python tests.py

## Sample Input and Output
    Sales Management > New sale
    Customer name: Ayesha
    Product ID: 1
    Quantity: 2
    Product ID:            (blank to finish)
    Confirm? y
    -> Mouse x 2, TOTAL: Rs. 2400.0

Selling an out-of-stock product (USB Cable):

    Error: Insufficient stock for product 4: only 0

Purchase of 10 USB Cables:

    Input:  Supplier ID 1, Product ID 4, Quantity 10, Unit cost 200
    Result: stock becomes 10 and an IN movement is saved

## Screenshots
**Main menu**: All ten options of the console menu.

![Main menu](screenshots/01_main_menu.png)

**Category creation and listing**: Adding a category and viewing the list.

![Category creation and listing](screenshots/02_categories.png)

**Supplier creation and listing**: Adding a supplier and viewing the list.

![Supplier creation and listing](screenshots/03_suppliers.png)

**Product creation and listing**: Adding a product and viewing the list.

![Product creation and listing](screenshots/04_products.png)

**Product with category and supplier names**: A product shown with its category and supplier names.

![Product with category and supplier names](screenshots/05_product_details.png)

**Purchase creation and history**: A new purchase and the purchase history.

![Purchase creation and history](screenshots/06_purchases.png)

**Sale and receipt**: A confirmed sale with its receipt.

![Sale and receipt](screenshots/07_sale_receipt.png)

**Stock changes and movement history**: Stock before and after a change, with its movements.

![Stock changes and movement history](screenshots/08_stock_history.png)

**Product/category/supplier join**: Product, category and supplier combined.

![Product/category/supplier join](screenshots/09_product_join.png)

**Purchase and sales joins**: Purchase and sale records joined with their items.

![Purchase and sales joins](screenshots/10_purchase_sale_join.png)

**Filtering and sorting**: Filtered and sorted results.

![Filtering and sorting](screenshots/11_filter_sort.png)

**Inventory and sales reports**: Inventory and sales report output.

![Inventory and sales reports](screenshots/12_reports.png)

**JSON files with records**: Saved records inside the JSON files.

![JSON files with records](screenshots/13_json_data.png)

## Testing and Test Results
Automated with `python tests.py`: 12/12 passed.

| Test case | Expected | Actual | Status |
|---|---|---|---|
| Purchase 10 units (stock 5) | Stock 15 | As expected | Pass |
| Sell 4 units | Stock 11 | As expected | Pass |
| Sell 99 units | Rejected | As expected | Pass |
| Two lines of 6 with stock 11 | Rejected, stock unchanged | As expected | Pass |
| Negative selling price | Rejected | As expected | Pass |
| Unknown category ID | Rejected | As expected | Pass |
| Delete category with products | Rejected | As expected | Pass |
| Delete referenced supplier | Rejected | As expected | Pass |
| Delete product with history | Rejected | As expected | Pass |
| Adjust stock to 2 (reorder level 3) | Listed as low stock | As expected | Pass |
| Sales revenue after 4 x 1200 | 4800 | As expected | Pass |
| Reload JSON | Same records | As expected | Pass |

## Limitations and Future Improvements
# Limitations and Future Improvements
Single user; no login or authentication; confirmed transactions cannot be cancelled; files are saved one by one, so a power cut during saving could leave them out of step. Future: returns, database storage.
## Author Details
- Name: Maria Shabbir
- GitHub: Maria7-devloper
- Email: mariashabbirdev@gmail.com

<p align="center"><img src="assets/footer.svg" alt="footer" width="900"></p>
