# Neighborhood Library Service

A small service for a neighborhood library to manage **members**, **books**, and
**borrow/return** operations.

- **Backend:** Python + [Flask](https://flask.palletsprojects.com/) REST API
- **Database:** PostgreSQL (plain SQL via `psycopg2`, no ORM)
- **Frontend:** React / [Next.js](https://nextjs.org/) (optional)

> The assignment allows REST *or* gRPC. This service uses a REST/JSON interface.

---

## Architecture

```
┌──────────────┐      HTTP/JSON      ┌──────────────┐      SQL      ┌──────────────┐
│  Next.js UI  │ ──────────────────▶ │  Flask API   │ ────────────▶ │  PostgreSQL  │
│  (port 3000) │                     │  (port 8000) │               │  (port 5432) │
└──────────────┘                     └──────────────┘               └──────────────┘
```

The backend is organized as a small Flask application factory:

| Path | Purpose |
|------|---------|
| `library/__init__.py` | App factory, JSON config, central error handlers |
| `library/db.py`       | Connection pool + transactional cursor helper |
| `library/books.py`    | Book endpoints |
| `library/members.py`  | Member endpoints |
| `library/loans.py`    | Borrow / return / loan-query endpoints |
| `library/validation.py` | Lightweight input validation |
| `library/errors.py`   | `APIError` → JSON error responses |
| `schema.sql` / `seed.sql` | Database schema and sample data |
| `sample_client.py`    | End-to-end script that exercises the full flow |
| `frontend/`           | Next.js web UI |

---

## Data Model

Three tables (`schema.sql`):

- **members** — `id, name, email (unique), phone, created_at`
- **books** — `id, title, author, isbn (unique), total_copies, available_copies, created_at`
- **loans** — `id, book_id → books, member_id → members, borrowed_at, due_date, returned_at`

A book tracks `total_copies` and `available_copies`. Borrowing decrements
`available_copies`; returning increments it. Database `CHECK` constraints keep
`0 <= available_copies <= total_copies` at all times, so the invariant holds even
if a bug slips past the application layer. An active (unreturned) loan is one where
`returned_at IS NULL`.

---

## Setup & Run

### 1. Database

Install PostgreSQL and create the database:

```bash
sudo apt update && sudo apt install -y postgresql python3-venv
sudo -u postgres psql -c "CREATE ROLE library WITH LOGIN PASSWORD 'library';"
sudo -u postgres psql -c "CREATE DATABASE library OWNER library;"
psql postgresql://library:library@localhost:5432/library -f schema.sql
psql postgresql://library:library@localhost:5432/library -f seed.sql
```

### 2. Backend

```bash
cd library-service     # if not already there
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```

The API is now at `http://localhost:8000`. Check
`http://localhost:8000/health` → `{"status":"ok"}`.

In another terminal you can run the sample client to exercise the full
borrow/return flow:

```bash
source .venv/bin/activate && python sample_client.py
```

### 3. Frontend (optional)

Needs Node.js — `sudo apt install -y nodejs npm`.

```bash
cd frontend
cp .env.local.example .env.local
npm install
npm run dev
```

Open `http://localhost:3000`.

---

## Run with Docker (optional)

If you'd rather not install PostgreSQL locally, start just the database in a
container and point the backend at it:

```bash
docker run --name library-db -e POSTGRES_USER=library \
  -e POSTGRES_PASSWORD=library -e POSTGRES_DB=library \
  -p 5432:5432 -d postgres:16

# load schema + seed once the container is up
psql postgresql://library:library@localhost:5432/library -f schema.sql
psql postgresql://library:library@localhost:5432/library -f seed.sql
```

Then run the backend as in step 2 above (the default `DATABASE_URL` already points
at `localhost:5432`).

---

## Configuration

Environment variables (see `.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://library:library@localhost:5432/library` | PostgreSQL connection string |
| `FLASK_PORT`   | `8000` | Port the API listens on |

Frontend (`frontend/.env.local.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Base URL of the backend API |

---

## API Reference

All request/response bodies are JSON. Errors return `{"error": "<message>"}` with
an appropriate HTTP status (`400` validation, `404` not found, `409` conflict).

### Health

| Method | Path | Description |
|--------|------|-------------|
| `GET`  | `/health` | Liveness check |

### Members

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/members` | Create a member. Body: `{name, email, phone?}` |
| `GET`  | `/members` | List all members |
| `GET`  | `/members/{id}` | Get one member |
| `PUT`  | `/members/{id}` | Update member (partial; only sent fields change) |
| `DELETE` | `/members/{id}` | Delete a member (blocked while they have books out — `409`) |
| `GET`  | `/members/{id}/loans?active=true` | List a member's loans (optionally active only) |

### Books

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/books` | Create a book. Body: `{title, author, isbn?, total_copies?}` |
| `GET`  | `/books?q=<text>&available=true` | List/search books (by title/author; filter to available) |
| `GET`  | `/books/{id}` | Get one book |
| `PUT`  | `/books/{id}` | Update book metadata (`title/author/isbn`) |
| `DELETE` | `/books/{id}` | Delete a book (blocked while any copy is on loan — `409`) |

### Loans

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/loans` | Borrow a book. Body: `{book_id, member_id, loan_days?}` (default 14 days) |
| `POST` | `/loans/{id}/return` | Return a borrowed book |
| `POST` | `/loans/{id}/extend` | Extend an active loan's due date. Body: `{extra_days?}` (default 7) |
| `GET`  | `/loans?member_id=&active=true&overdue=true` | List loans with filters |

### Example requests

```bash
# Create a member
curl -X POST http://localhost:8000/members \
  -H 'Content-Type: application/json' \
  -d '{"name":"Demo User","email":"demo@example.com","phone":"555-0199"}'

# Create a book
curl -X POST http://localhost:8000/books \
  -H 'Content-Type: application/json' \
  -d '{"title":"A Demo Book","author":"Demo Author","total_copies":2}'

# Borrow it
curl -X POST http://localhost:8000/loans \
  -H 'Content-Type: application/json' \
  -d '{"book_id":1,"member_id":1,"loan_days":7}'

# Books a member currently has out
curl http://localhost:8000/members/1/loans?active=true

# Return it
curl -X POST http://localhost:8000/loans/1/return
```

---

## Design Notes

- **Concurrency safety.** Borrow and return each touch two tables (`loans` and
  `books.available_copies`) inside a single transaction and lock the book row with
  `SELECT ... FOR UPDATE`, so two members can't simultaneously grab the last copy.
- **Error handling.** Borrowing an out-of-stock book returns `409`; returning an
  already-returned loan returns `409`; unknown IDs return `404`. Validation errors
  return `400` with a descriptive message.
- **Validation.** Required fields and email format are checked before any DB write;
  `total_copies`/`loan_days` must be positive integers.
- **No ORM by choice.** Plain parameterized SQL keeps every query visible and
  injection-safe, which suits a service of this size.
