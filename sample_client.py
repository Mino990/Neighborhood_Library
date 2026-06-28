"""Sample client - walks through the whole flow against a running server.

    python sample_client.py            # uses http://localhost:8000
    API_URL=http://host:port python sample_client.py
"""
import os

import requests

BASE = os.environ.get("API_URL", "http://localhost:8000")


def call(method, path, **kwargs):
    resp = requests.request(method, f"{BASE}{path}", **kwargs)
    print(f"{method} {path} -> {resp.status_code}")
    body = resp.json() if resp.content else None
    print("  ", body)
    print()
    resp.raise_for_status()
    return body


def main():
    call("GET", "/health")

    member = call("POST", "/members", json={
        "name": "Demo User",
        "email": f"demo+{os.getpid()}@example.com",
        "phone": "555-0199",
    })

    book = call("POST", "/books", json={
        "title": "A Demo Book",
        "author": "Demo Author",
        "total_copies": 1,
    })

    loan = call("POST", "/loans", json={
        "book_id": book["id"],
        "member_id": member["id"],
        "loan_days": 7,
    })

    dup = requests.post(f"{BASE}/loans", json={
        "book_id": book["id"], "member_id": member["id"],
    })
    print(f"POST /loans (second time) -> {dup.status_code} (expected 409)")
    print("  ", dup.json())
    print()

    call("GET", f"/members/{member['id']}/loans?active=true")
    call("POST", f"/loans/{loan['id']}/return")
    call("GET", f"/books/{book['id']}")

    print("Done.")


if __name__ == "__main__":
    main()
