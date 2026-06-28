"""Member endpoints: create, list, get, update, and a member's loans."""
from flask import Blueprint, jsonify, request

from .db import get_cursor
from .errors import APIError
from .validation import require, valid_email

bp = Blueprint("members", __name__, url_prefix="/members")


@bp.post("")
def create_member():
    data = request.get_json(silent=True) or {}
    require(data, "name", "email")
    valid_email(data["email"])

    with get_cursor(commit=True) as cur:
        cur.execute(
            "INSERT INTO members (name, email, phone) "
            "VALUES (%s, %s, %s) RETURNING *",
            (data["name"], data["email"], data.get("phone")),
        )
        return jsonify(cur.fetchone()), 201


@bp.get("")
def list_members():
    with get_cursor() as cur:
        cur.execute("SELECT * FROM members ORDER BY name")
        return jsonify(cur.fetchall())


@bp.get("/<int:member_id>")
def get_member(member_id):
    with get_cursor() as cur:
        cur.execute("SELECT * FROM members WHERE id = %s", (member_id,))
        member = cur.fetchone()
    if not member:
        raise APIError("Member not found", 404)
    return jsonify(member)


@bp.put("/<int:member_id>")
def update_member(member_id):
    data = request.get_json(silent=True) or {}
    if data.get("email"):
        valid_email(data["email"])

    with get_cursor(commit=True) as cur:
        cur.execute("SELECT id FROM members WHERE id = %s FOR UPDATE", (member_id,))
        if not cur.fetchone():
            raise APIError("Member not found", 404)
        cur.execute(
            """
            UPDATE members
               SET name  = COALESCE(%s, name),
                   email = COALESCE(%s, email),
                   phone = COALESCE(%s, phone)
             WHERE id = %s
             RETURNING *
            """,
            (data.get("name"), data.get("email"), data.get("phone"), member_id),
        )
        return jsonify(cur.fetchone())


@bp.delete("/<int:member_id>")
def delete_member(member_id):
    """Delete a member. Blocked while they have books still out; otherwise the
    member and their (returned) loan history are removed together."""
    with get_cursor(commit=True) as cur:
        cur.execute("SELECT id FROM members WHERE id = %s FOR UPDATE", (member_id,))
        if not cur.fetchone():
            raise APIError("Member not found", 404)

        cur.execute(
            "SELECT 1 FROM loans WHERE member_id = %s AND returned_at IS NULL LIMIT 1",
            (member_id,),
        )
        if cur.fetchone():
            raise APIError(
                "Cannot delete a member who still has borrowed books. "
                "Return them first.", 409,
            )

        cur.execute("DELETE FROM loans WHERE member_id = %s", (member_id,))
        cur.execute("DELETE FROM members WHERE id = %s", (member_id,))
        return jsonify({"deleted": member_id})


@bp.get("/<int:member_id>/loans")
def member_loans(member_id):
    """List the books a member has borrowed. ?active=true for currently-out only."""
    active_only = request.args.get("active") == "true"
    clause = "AND l.returned_at IS NULL" if active_only else ""

    with get_cursor() as cur:
        cur.execute("SELECT id FROM members WHERE id = %s", (member_id,))
        if not cur.fetchone():
            raise APIError("Member not found", 404)
        cur.execute(
            f"""
            SELECT l.*, b.title AS book_title, b.author AS book_author
              FROM loans l
              JOIN books b ON b.id = l.book_id
             WHERE l.member_id = %s {clause}
             ORDER BY l.borrowed_at DESC
            """,
            (member_id,),
        )
        return jsonify(cur.fetchall())
