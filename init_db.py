import sqlite3
import os

def init_db():
    # Define the path for the database file in the current directory
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "restaurant.db")
    
    # Connect to the SQLite database (this creates the file if it doesn't exist)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 1. Create Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT
        )
    ''')

    # 2. Create Menu table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            category TEXT
        )
    ''')

    # 3. Create Orders table (belongs to users)
    # We also include a menu_id to link what was ordered, 
    # though in a complex system you might use a separate order_items table.
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            menu_id INTEGER NOT NULL,
            quantity INTEGER DEFAULT 1,
            status TEXT DEFAULT 'pending',
            order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (menu_id) REFERENCES menu (id)
        )
    ''')

    # 4. Insert Mock Data
    print("Inserting mock data...")
    
    # Insert a single mock user
    cursor.execute('''
        INSERT OR IGNORE INTO users (id, name, email, phone) 
        VALUES (1, 'John Doe', 'johndoe@example.com', '555-0100')
    ''')

    # Insert a couple of mock menu items to reference in the orders
    cursor.executemany('''
        INSERT OR IGNORE INTO menu (id, item_name, description, price, category) 
        VALUES (?, ?, ?, ?, ?)
    ''', [
        (1, 'Cheeseburger', 'Classic beef burger with cheese', 8.99, 'Main'),
        (2, 'Fries', 'Golden crispy french fries', 3.49, 'Side'),
        (3, 'Caesar Salad', 'Crispy romaine with parmesan and croutons', 7.50, 'Starter'),
        (4, 'Margherita Pizza', 'Classic tomato, mozzarella, and basil', 12.00, 'Main'),
        (5, 'Pepperoni Pizza', 'Tomato, mozzarella, and spicy pepperoni', 13.50, 'Main'),
        (6, 'Spaghetti Carbonara', 'Pasta with creamy egg and pancetta sauce', 14.25, 'Main'),
        (7, 'Garlic Bread', 'Toasted bread with garlic butter and herbs', 4.00, 'Side'),
        (8, 'Onion Rings', 'Crispy battered onion rings', 4.50, 'Side'),
        (9, 'Grilled Salmon', 'Fresh salmon fillet with seasonal vegetables', 18.50, 'Main'),
        (10, 'Tomato Soup', 'Warm and creamy roasted tomato soup', 5.00, 'Starter'),
        (11, 'Veggie Burger', 'Plant-based patty with lettuce and tomato', 9.50, 'Main'),
        (12, 'Chicken Nuggets', 'Crispy fried chicken breast pieces', 5.50, 'Side'),
        (13, 'Chicken Caesar Wrap', 'Grilled chicken, romaine, and Caesar dressing', 8.50, 'Main'),
        (14, 'Chocolate Fudge Cake', 'Decadent multi-layered chocolate cake', 6.00, 'Dessert'),
        (15, 'New York Cheesecake', 'Classic creamy cheesecake with graham crust', 6.50, 'Dessert'),
        (16, 'Vanilla Bean Ice Cream', 'Two scoops of rich vanilla ice cream', 4.00, 'Dessert'),
        (17, 'Fresh Lemonade', 'House-made sweet and tart lemonade', 2.50, 'Drink'),
        (18, 'Iced Tea', 'Brewed black tea served over ice', 2.00, 'Drink'),
        (19, 'Classic Cola', 'Chilled carbonated cola beverage', 1.50, 'Drink'),
        (20, 'Hot Coffee', 'Freshly brewed house blend coffee', 2.00, 'Drink')
    ])

    # Insert 5 orders all belonging to user_id=1 (1 completed, 4 pending)
    cursor.executemany('''
        INSERT OR IGNORE INTO orders (id, user_id, menu_id, quantity, status) 
        VALUES (?, ?, ?, ?, ?)
    ''', [
        (1, 1, 1, 2, 'completed'),
        (2, 1, 2, 1, 'pending'),
        (3, 1, 1, 1, 'pending'),
        (4, 1, 2, 2, 'pending'),
        (5, 1, 1, 3, 'pending')
    ])

    # Commit the changes and close the connection
    conn.commit()
    conn.close()
    
    print(f"Database initialized successfully at: {db_path}")
    print("Tables created: users, menu, orders")

if __name__ == "__main__":
    init_db()