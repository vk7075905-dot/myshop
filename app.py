from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3

app = Flask(__name__,template_folder="templates")
app.secret_key = "myshop_secret_key"


# ================= DATABASE =================

def get_db():
    conn = sqlite3.connect("myshop.db")
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():

    conn = get_db()

    # ================= USERS =================

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    # ================= ORDERS =================

    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            product_name TEXT,
            price INTEGER,
            quantity INTEGER,
            total INTEGER,
            name TEXT,
            phone TEXT,
            address TEXT,
            city TEXT,
            pincode TEXT,
            status TEXT DEFAULT 'Pending'
        )
    """)

    # Existing database me missing columns automatically add honge

    columns = conn.execute(
        "PRAGMA table_info(orders)"
    ).fetchall()

    column_names = [column["name"] for column in columns]

    if "name" not in column_names:
        conn.execute(
            "ALTER TABLE orders ADD COLUMN name TEXT"
        )

    if "phone" not in column_names:
        conn.execute(
            "ALTER TABLE orders ADD COLUMN phone TEXT"
        )

    if "address" not in column_names:
        conn.execute(
            "ALTER TABLE orders ADD COLUMN address TEXT"
        )

    if "city" not in column_names:
        conn.execute(
            "ALTER TABLE orders ADD COLUMN city TEXT"
        )

    if "pincode" not in column_names:
        conn.execute(
            "ALTER TABLE orders ADD COLUMN pincode TEXT"
        )

    if "status" not in column_names:
        conn.execute(
            "ALTER TABLE orders ADD COLUMN status TEXT DEFAULT 'Pending'"
        )

    conn.commit()
    conn.close()


# ================= PRODUCTS =================

products = [

    {
        "id": 1,
        "name": "Laptop",
        "price": 50000,
        "category": "Electronics"
    },

    {
        "id": 2,
        "name": "Mobile",
        "price": 20000,
        "category": "Electronics"
    },

    {
        "id": 3,
        "name": "Headphones",
        "price": 1500,
        "category": "Accessories"
    },

    {
        "id": 4,
        "name": "Keyboard",
        "price": 1000,
        "category": "Accessories"
    },

    {
        "id": 5,
        "name": "Mouse",
        "price": 700,
        "category": "Accessories"
    },

    {
        "id": 6,
        "name": "Smart Watch",
        "price": 3000,
        "category": "Electronics"
    }
]


# ================= HOME =================

@app.route("/")
def home():

    search = request.args.get("search", "")
    category = request.args.get("category", "")

    filtered_products = products

    if search:
        filtered_products = [
            p for p in filtered_products
            if search.lower() in p["name"].lower()
        ]

    if category:
        filtered_products = [
            p for p in filtered_products
            if p["category"] == category
        ]

    return render_template(
        "index.html",
        products=filtered_products,
        search=search,
        category=category
    )


# ================= REGISTER =================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")

        if not name or not email or not password:
            return "Please fill all fields!"

        conn = get_db()

        try:

            conn.execute(
                """
                INSERT INTO users
                (name, email, password)
                VALUES (?, ?, ?)
                """,
                (name, email, password)
            )

            conn.commit()
            conn.close()

            return redirect(url_for("login"))

        except sqlite3.IntegrityError:

            conn.close()

            return "Email already registered!"

    return render_template("register.html")


# ================= LOGIN =================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email")
        password = request.form.get("password")

        conn = get_db()

        user = conn.execute(
            """
            SELECT *
            FROM users
            WHERE email = ? AND password = ?
            """,
            (email, password)
        ).fetchone()

        conn.close()

        if user:

            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["user_email"] = user["email"]

            return redirect(url_for("home"))

        return "Invalid email or password!"

    return render_template("login.html")


# ================= LOGOUT =================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))


# ================= PROFILE =================

@app.route("/profile")
def profile():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "profile.html",
        name=session["user_name"],
        email=session["user_email"]
    )


# ================= ADD TO CART =================

@app.route("/add/<int:product_id>")
def add_product(product_id):

    product = next(
        (p for p in products if p["id"] == product_id),
        None
    )

    if product is None:
        return "Product not found!"

    cart = session.get("cart", [])

    found = False

    for item in cart:

        if item["id"] == product_id:

            item["quantity"] += 1
            found = True
            break

    if not found:

        cart.append({
            "id": product["id"],
            "name": product["name"],
            "price": product["price"],
            "quantity": 1
        })

    session["cart"] = cart

    return redirect(url_for("home"))


# ================= CART =================

@app.route("/cart")
def cart():

    cart = session.get("cart", [])

    total = sum(
        item["price"] * item["quantity"]
        for item in cart
    )

    return render_template(
        "cart.html",
        cart=cart,
        total=total
    )


# ================= REMOVE FROM CART =================

@app.route("/remove/<int:product_id>")
def remove_product(product_id):

    cart = session.get("cart", [])

    cart = [
        item for item in cart
        if item["id"] != product_id
    ]

    session["cart"] = cart

    return redirect(url_for("cart"))


# ================= CHECKOUT =================

@app.route("/checkout", methods=["GET", "POST"])
def checkout():

    if "user_id" not in session:
        return redirect(url_for("login"))

    cart = session.get("cart", [])

    if not cart:
        return "Cart is empty!"

    total = sum(
        item["price"] * item["quantity"]
        for item in cart
    )

    # GET
    if request.method == "GET":

        return render_template(
            "checkout.html",
            cart=cart,
            total=total
        )

    # POST

    name = request.form.get("name", "")
    phone = request.form.get("phone", "")
    address = request.form.get("address", "")
    city = request.form.get("city", "")
    pincode = request.form.get("pincode", "")

    conn = get_db()

    for item in cart:

        item_total = item["price"] * item["quantity"]

        conn.execute(
            """
            INSERT INTO orders
            (
                user_id,
                product_name,
                price,
                quantity,
                total,
                name,
                phone,
                address,
                city,
                pincode,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session["user_id"],
                item["name"],
                item["price"],
                item["quantity"],
                item_total,
                name,
                phone,
                address,
                city,
                pincode,
                "Pending"
            )
        )

    conn.commit()
    conn.close()

    # Cart empty
    session["cart"] = []

    return redirect(url_for("orders"))


# ================= MY ORDERS =================

@app.route("/orders")
def orders():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    orders = conn.execute(
        """
        SELECT *
        FROM orders
        WHERE user_id = ?
        ORDER BY id DESC
        """,
        (session["user_id"],)
    ).fetchall()

    conn.close()

    return render_template(
        "orders.html",
        orders=orders
    )


# ================= ADMIN LOGIN =================

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        email = request.form.get("username")
        password = request.form.get("password")

        if email == "saini821885@gmail.com" and password == "1234":

            session["admin"] = True

            return redirect(url_for("admin"))

        return "Invalid Admin Email or Password!"

    return render_template("admin_login.html")


# ================= ADMIN LOGOUT =================

@app.route("/admin-logout")
def admin_logout():

    session.pop("admin", None)

    return redirect(url_for("home"))


# ================= ADMIN PANEL =================

@app.route("/admin")
def admin():

    if not session.get("admin"):
        return redirect(url_for("admin_login"))

    conn = get_db()

    users = conn.execute(
        "SELECT * FROM users"
    ).fetchall()

    orders = conn.execute(
        "SELECT * FROM orders ORDER BY id DESC"
    ).fetchall()

    conn.close()

    return render_template(
        "admin.html",
        users=users,
        orders=orders,
        products=products
    )


# ================= CHANGE ORDER STATUS =================

@app.route("/admin/order/<int:order_id>/<status>")
def change_order_status(order_id, status):

    if not session.get("admin"):
        return redirect(url_for("admin_login"))

    allowed_status = [
        "Pending",
        "Confirmed",
        "Shipped",
        "Delivered"
    ]

    if status not in allowed_status:
        return "Invalid status!"

    conn = get_db()

    conn.execute(
        """
        UPDATE orders
        SET status = ?
        WHERE id = ?
        """,
        (status, order_id)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("admin"))


# ================= RUN =================

if __name__ == "__main__":

    create_tables()

    app.run(debug=True)