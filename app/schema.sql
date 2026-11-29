CREATE TABLE IF NOT EXISTS books (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_book_id INTEGER UNIQUE,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    authors TEXT NOT NULL CHECK (length(trim(authors)) > 0),
    isbn TEXT,
    isbn13 TEXT,
    publication_year NUMERIC,
    language_code TEXT,
    average_rating NUMERIC,
    image_url TEXT
);
CREATE TABLE IF NOT EXISTS members (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    email TEXT NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE UNIQUE INDEX IF NOT EXISTS members_email_unique ON members (lower(email));
CREATE TABLE IF NOT EXISTS locations (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL CHECK (kind IN ('branch', 'mobile', 'community')),
    address TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS copies (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    book_id BIGINT NOT NULL REFERENCES books(id),
    barcode TEXT NOT NULL UNIQUE,
    location_id BIGINT NOT NULL REFERENCES locations(id),
    condition TEXT NOT NULL DEFAULT 'circulating'
        CHECK (condition IN ('circulating', 'lost', 'retired'))
);
CREATE TABLE IF NOT EXISTS loans (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    copy_id BIGINT NOT NULL REFERENCES copies(id),
    member_id BIGINT NOT NULL REFERENCES members(id),
    checked_out_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    due_date DATE NOT NULL,
    returned_at TIMESTAMPTZ,
    checkout_location_id BIGINT NOT NULL REFERENCES locations(id),
    return_location_id BIGINT REFERENCES locations(id),
    CHECK ((returned_at IS NULL) = (return_location_id IS NULL)),
    CHECK (due_date >= (checked_out_at AT TIME ZONE 'UTC')::date)
);
CREATE UNIQUE INDEX IF NOT EXISTS one_open_loan_per_copy ON loans(copy_id) WHERE returned_at IS NULL;
CREATE INDEX IF NOT EXISTS copies_book ON copies(book_id);
CREATE INDEX IF NOT EXISTS loans_member ON loans(member_id);
CREATE TABLE IF NOT EXISTS transfers (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    copy_id BIGINT NOT NULL REFERENCES copies(id),
    from_location_id BIGINT NOT NULL REFERENCES locations(id),
    to_location_id BIGINT NOT NULL REFERENCES locations(id),
    transferred_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (from_location_id <> to_location_id)
);
CREATE TABLE IF NOT EXISTS stops (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    mobile_location_id BIGINT NOT NULL REFERENCES locations(id),
    community_location_id BIGINT NOT NULL REFERENCES locations(id),
    starts_at TIMESTAMPTZ NOT NULL,
    ends_at TIMESTAMPTZ NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    CHECK (ends_at > starts_at),
    CHECK (mobile_location_id <> community_location_id)
);
CREATE INDEX IF NOT EXISTS stops_mobile_time ON stops(mobile_location_id, starts_at, ends_at);
