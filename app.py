from flask import Flask, render_template, request, redirect, url_for
import os
import sqlite3

app = Flask(__name__)
DATABASE = os.path.join(app.root_path, "bookstore.db")


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # SQLite normally gives us rows as tuples, where we access values by position (row[2])
                                    # The row factory lets us access values by column name instead (row["title"] or {{ row.title }})
    return conn


@app.template_global()
def cover_exists(filename):
    if not filename or os.path.basename(filename) != filename:
        return False
    return os.path.isfile(os.path.join(app.static_folder, "images", "books", filename))


@app.route("/", methods=["GET"])
def home():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM category
        ORDER BY categoryName
    """)
    categories = cursor.fetchall()

    conn.close()

    return render_template("index.html", categories=categories)


@app.route("/category", methods=["GET"])
def category():
    category_id = request.args.get("categoryId", type=int)
    min_price = request.args.get("min_price", "").strip()
    max_price = request.args.get("max_price", "").strip()

    query = "SELECT * FROM book WHERE categoryId = ?"
    parameters = [category_id]
    try:
        if min_price:
            query += " AND price >= ?"
            parameters.append(float(min_price))
        if max_price:
            query += " AND price <= ?"
            parameters.append(float(max_price))
    except ValueError:
        return render_template("error.html", error="Please enter a numeric price."), 400
    query += " ORDER BY title"

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM category
        ORDER BY categoryName
    """)
    categories = cursor.fetchall()

    cursor.execute("""
        SELECT *
        FROM category
        WHERE categoryId = ?
    """, (category_id,))
    selected_category = cursor.fetchone()

    if selected_category is None:
        conn.close()
        return render_template("error.html", categories=categories, error="Category not found."), 404

    cursor.execute(query, parameters)
    books = cursor.fetchall()

    conn.close()

    return render_template(
        "category.html",
        categories=categories,
        selectedCategory=selected_category,
        min_price=min_price,
        max_price=max_price,
        books=books,
        searchTerm=None,
        nothingFound=False
    )


@app.route("/search", methods=["POST"])
def search():
    term = request.form.get("search", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM category
        ORDER BY categoryName
    """)
    categories = cursor.fetchall()

    cursor.execute("""
        SELECT *
        FROM book
        WHERE lower(title) LIKE lower(?)
        ORDER BY title
    """, (f"%{term}%",))
    books = cursor.fetchall()

    conn.close()

    return render_template(
        "category.html",
        categories=categories,
        selectedCategory=None,
        books=books,
        searchTerm=term,
        nothingFound=(len(books) == 0)
    )

@app.route("/book", methods=["GET"])
def book_detail():
    book_id = request.args.get("bookId", type=int)

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM category ORDER BY categoryName
    """)
    categories = cursor.fetchall()

    cursor.execute("""
        SELECT book.*, category.categoryName
        FROM book
        JOIN category ON book.categoryId = category.categoryId
        WHERE book.bookId = ?
    """, (book_id,))
    book = cursor.fetchone()

    conn.close()

    if book is None:
        return render_template("error.html", categories=categories, error="Book not found."), 404

    return render_template(
        "book_detail.html",
        book=book,
        categories=categories
    )

@app.route("/add-book", methods=["GET", "POST"])
def add_book():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM category ORDER BY categoryName
    """)
    categories = cursor.fetchall()

    if request.method == "POST":
        title = request.form.get("title")
        author = request.form.get("author")
        isbn = request.form.get("isbn")
        price = request.form.get("price", type=float)
        image = request.form.get("image")
        category_id = request.form.get("categoryId", type=int)

        cursor.execute("""
            INSERT INTO book (categoryId, title, author, isbn, price, image, readNow)
            VALUES (?, ?, ?, ?, ?, ?, 0)
        """, (category_id, title, author, isbn, price, image))

        conn.commit()
        conn.close()

        return redirect(url_for("home"))

    conn.close()
    return render_template("add_book.html", categories=categories)


@app.errorhandler(Exception)
def handle_error(e):
    return render_template("error.html", error=e), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=True)
