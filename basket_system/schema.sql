CREATE TABLE IF NOT EXISTS members (
    member_number INTEGER PRIMARY KEY CHECK(member_number > 0)
);

CREATE TABLE IF NOT EXISTS items (
    item_id INTEGER PRIMARY KEY,
    description TEXT NOT NULL UNIQUE COLLATE NOCASE
        CHECK(length(trim(description)) > 0 AND description = trim(description))
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id INTEGER PRIMARY KEY,
    member_number INTEGER NOT NULL REFERENCES members(member_number),
    transaction_date TEXT NOT NULL
        CHECK(
            transaction_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
            AND date(transaction_date) = transaction_date
        ),
    UNIQUE(member_number, transaction_date)
);

CREATE TABLE IF NOT EXISTS basket_items (
    transaction_id INTEGER NOT NULL REFERENCES transactions(transaction_id) ON DELETE CASCADE,
    item_id INTEGER NOT NULL REFERENCES items(item_id),
    PRIMARY KEY(transaction_id, item_id)
);

CREATE TABLE IF NOT EXISTS import_history (
    import_id INTEGER PRIMARY KEY,
    imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    source_path TEXT NOT NULL,
    source_rows INTEGER NOT NULL CHECK(source_rows >= 0),
    cleaned_rows INTEGER NOT NULL CHECK(cleaned_rows >= 0),
    duplicate_rows INTEGER NOT NULL CHECK(duplicate_rows >= 0),
    invalid_rows INTEGER NOT NULL CHECK(invalid_rows >= 0),
    missing_rows INTEGER NOT NULL CHECK(missing_rows >= 0)
);

CREATE INDEX IF NOT EXISTS idx_transactions_date
    ON transactions(transaction_date);

CREATE INDEX IF NOT EXISTS idx_basket_items_item
    ON basket_items(item_id);

DROP INDEX IF EXISTS idx_transactions_member;
