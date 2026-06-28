"""Book endpoints: create, list/search, get, update."""
from flask import Blueprint, jsonify, request

from .db import get_cursor
from .errors import APIError
from .validation import positive_int, require

bp = Blueprint("books", __name__, url_prefix="/books")


@bp.post("")
def create_book():
    data = request.get_json(silent=True) or {}
    require(data, "title", "author")
    total = positive_int(data.get("total_copies"), "total_copies", default=1)

    with get_cursor(commit=True) as cur:
        cur.execute(
            """
            INSERT INTO books (title, author, isbn, total_copies, available_copies)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING *
            """,
            (data["title"], data["author"], data.get("isbn"), total, total),
        )
        return jsonify(cur.fetchone()), 201


@bp.get("")
def list_books():
    """List books. Optional filters: ?q=<text> (title/author), ?available=true."""
    q = request.args.get("q")
    available_only = request.args.get("available") == "true"

    clauses, params = [], []
    if q:
        clauses.append("(title ILIKE %s OR author ILIKE %s)")
        params += [f"%{q}%", f"%{q}%"]
    if available_only:
        clauses.append("available_copies > 0")

    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    with get_cursor() as cur:
        cur.execute(f"SELECT * FROM books {where} ORDER BY title", params)
        return jsonify(cur.fetchall())


@bp.get("/<int:book_id>")
def get_book(book_id):
    with get_cursor() as cur:
        cur.execute("SELECT * FROM books WHERE id = %s", (book_id,))
        book = cur.fetchone()
    if not book:
        raise APIError("Book not found", 404)
    return jsonify(book)


@bp.put("/<int:book_id>")
def update_book(book_id):
    """Update book metadata (title/author/isbn). Copy counts are managed
    via borrow/return, so they are intentionally not editable here."""
    data = request.get_json(silent=True) or {}

    with get_cursor(commit=True) as cur:
        cur.execute("SELECT id FROM books WHERE id = %s FOR UPDATE", (book_id,))
        if not cur.fetchone():
            raise APIError("Book not found", 404)
        cur.execute(
            """
            UPDATE books
               SET title  = COALESCE(%s, title),
                   author = COALESCE(%s, author),
                   isbn   = COALESCE(%s, isbn)
             WHERE id = %s
             RETURNING *
            """,
            (data.get("title"), data.get("author"), data.get("isbn"), book_id),
        )
        return jsonify(cur.fetchone())


@bp.delete("/<int:book_id>")
def delete_book(book_id):
    """Delete a book. Blocked while any copy is still on loan; otherwise the
    book and its (returned) loan history are removed together."""
    with get_cursor(commit=True) as cur:
        cur.execute("SELECT id FROM books WHERE id = %s FOR UPDATE", (book_id,))
        if not cur.fetchone():
            raise APIError("Book not found", 404)

        cur.execute(
            "SELECT 1 FROM loans WHERE book_id = %s AND returned_at IS NULL LIMIT 1",
            (book_id,),
        )
        if cur.fetchone():
            raise APIError(
                "Cannot delete a book that is currently borrowed. "
                "Return all copies first.", 409,
            )

        cur.execute("DELETE FROM loans WHERE book_id = %s", (book_id,))
        cur.execute("DELETE FROM books WHERE id = %s", (book_id,))
        return jsonify({"deleted": book_id})
