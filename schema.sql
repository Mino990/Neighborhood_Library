-- ============================================================
--  Neighborhood Library Service - Database Schema
-- ============================================================
--  members : the people who borrow books
--  books   : the catalogue (a book can have several copies)
--  loans   : one row per borrow event (member <-> book link)
-- ============================================================

CREATE TABLE IF NOT EXISTS members (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(255)  NOT NULL,
    email       VARCHAR(255)  NOT NULL UNIQUE,
    phone       VARCHAR(50),
    created_at  TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS books (
    id               SERIAL PRIMARY KEY,
    title            VARCHAR(255)  NOT NULL,
    author           VARCHAR(255)  NOT NULL,
    isbn             VARCHAR(20)   UNIQUE,
    total_copies     INTEGER       NOT NULL DEFAULT 1 CHECK (total_copies >= 0),
    available_copies INTEGER       NOT NULL DEFAULT 1 CHECK (available_copies >= 0),
    created_at       TIMESTAMPTZ   NOT NULL DEFAULT now(),
    CONSTRAINT available_le_total CHECK (available_copies <= total_copies)
);

CREATE TABLE IF NOT EXISTS loans (
    id           SERIAL PRIMARY KEY,
    book_id      INTEGER     NOT NULL REFERENCES books(id),
    member_id    INTEGER     NOT NULL REFERENCES members(id),
    borrowed_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    due_date     TIMESTAMPTZ NOT NULL,
    returned_at  TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_loans_member ON loans(member_id);
CREATE INDEX IF NOT EXISTS idx_loans_book   ON loans(book_id);
CREATE INDEX IF NOT EXISTS idx_loans_active
    ON loans(member_id) WHERE returned_at IS NULL;
