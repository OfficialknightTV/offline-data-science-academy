-- Disposable practice data for beginner SQL exercises.
CREATE TABLE products (
    product_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price REAL NOT NULL
);
INSERT INTO products(product_id, name, category, price) VALUES
    (1, 'Notebook', 'Stationery', 35.00),
    (2, 'Pen set', 'Stationery', 48.50),
    (3, 'Water bottle', 'Lifestyle', 120.00),
    (4, 'Desk lamp', 'Home', 260.00);

CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY,
    customer_name TEXT NOT NULL,
    region TEXT NOT NULL
);
INSERT INTO customers(customer_id, customer_name, region) VALUES
    (1, 'Amina', 'East'),
    (2, 'Bongani', 'North'),
    (3, 'Chipo', 'East');

CREATE TABLE orders (
    order_id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    units INTEGER NOT NULL,
    FOREIGN KEY(customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY(product_id) REFERENCES products(product_id)
);
INSERT INTO orders(order_id, customer_id, product_id, units) VALUES
    (101, 1, 1, 2),
    (102, 1, 2, 1),
    (103, 2, 3, 1),
    (104, 3, 4, 1);
