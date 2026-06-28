"""Loan endpoints: borrow a book, return a book, and list/query loans.

Borrowing and returning each touch two tables (loans + books.available_copies)
and must stay consistent, so both run inside a single transaction and lock the
book row with SELECT ... FOR UPDATE to avoid two people grabbing the last copy.
"""
from flask import Blueprint, jsonify, request

from .db import get_cursor
from .errors import APIError
from .validation import positive_int, require

bp = Blueprint("loans", __name__)

DEFAULT_LOAN_DAYS = 14


@bp.post("/loans")
def borrow_book():
    """A member borrows a book. Body: {book_id, member_id, loan_days?}."""
    data = request.get_json(silent=True) or {}
    require(data, "book_id", "member_id")
    loan_days = positive_int(data.get("loan_days"), "loan_days", default=DEFAULT_LOAN_DAYS)

    with get_cursor(commit=True) as cur:
        cur.execute(
            "SELECT available_copies FROM books WHERE id = %s FOR UPDATE",
            (data["book_id"],),
        )
        book = cur.fetchone()
        if not book:
            raise APIError("Book not found", 404)

        cur.execute("SELECT id FROM members WHERE id = %s", (data["member_id"],))
        if not cur.fetchone():
            raise APIError("Member not found", 404)

        if book["available_copies"] < 1:
            raise APIError("Book is not available - all copies are checked out.", 409)

        cur.execute(
            "UPDATE books SET available_copies = available_copies - 1 WHERE id = %s",
            (data["book_id"],),
        )
        cur.execute(
            """
            INSERT INTO loans (book_id, member_id, due_date)
            VALUES (%s, %s, now() + make_interval(days => %s))
            RETURNING *
            """,
            (data["book_id"], data["member_id"], loan_days),
        )
        return jsonify(cur.fetchone()), 201


@bp.post("/loans/<int:loan_id>/return")
def return_book(loan_id):
    """Record the return of a borrowed book and free up a copy."""
    with get_cursor(commit=True) as cur:
        cur.execute("SELECT * FROM loans WHERE id = %s FOR UPDATE", (loan_id,))
        loan = cur.fetchone()
        if not loan:
            raise APIError("Loan not found", 404)
        if loan["returned_at"] is not None:
            raise APIError("This book has already been returned.", 409)

        cur.execute(
            "UPDATE loans SET returned_at = now() WHERE id = %s RETURNING *",
            (loan_id,),
        )
        updated = cur.fetchone()
        cur.execute(
            "UPDATE books SET available_copies = available_copies + 1 WHERE id = %s",
            (loan["book_id"],),
        )
        return jsonify(updated)


@bp.post("/loans/<int:loan_id>/extend")
def extend_loan(loan_id):
    """Push out the due date of an active loan. Body: {extra_days?} (default 7).

    Extends from the current due date, so repeated extensions accumulate.
    A returned loan cannot be extended.
    """
    data = request.get_json(silent=True) or {}
    extra_days = positive_int(data.get("extra_days"), "extra_days", default=7)

    with get_cursor(commit=True) as cur:
        cur.execute("SELECT returned_at FROM loans WHERE id = %s FOR UPDATE", (loan_id,))
        loan = cur.fetchone()
        if not loan:
            raise APIError("Loan not found", 404)
        if loan["returned_at"] is not None:
            raise APIError("Cannot extend a loan that has already been returned.", 409)

        cur.execute(
            """
            UPDATE loans
               SET due_date = due_date + make_interval(days => %s)
             WHERE id = %s
             RETURNING *
            """,
            (extra_days, loan_id),
        )
        return jsonify(cur.fetchone())


@bp.get("/loans")
def list_loans():
    """List loans with book/member details.

    Filters: ?member_id=<id>  ?active=true  ?overdue=true
    """
    member_id = request.args.get("member_id", type=int)
    active_only = request.args.get("active") == "true"
    overdue_only = request.args.get("overdue") == "true"

    clauses, params = [], []
    if member_id:
        clauses.append("l.member_id = %s")
        params.append(member_id)
    if active_only:
        clauses.append("l.returned_at IS NULL")
    if overdue_only:
        clauses.append("l.returned_at IS NULL AND l.due_date < now()")

    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    with get_cursor() as cur:
        cur.execute(
            f"""
            SELECT l.*,
                   b.title  AS book_title,
                   b.author AS book_author,
                   m.name   AS member_name,
                   (l.returned_at IS NULL AND l.due_date < now()) AS is_overdue
              FROM loans l
              JOIN books   b ON b.id = l.book_id
              JOIN members m ON m.id = l.member_id
              {where}
             ORDER BY l.borrowed_at DESC
            """,
            params,
        )
        return jsonify(cur.fetchall())
