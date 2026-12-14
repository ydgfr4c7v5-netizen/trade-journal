DROP TABLE IF EXISTS trades;
DROP TABLE IF EXISTS strategies;
DROP TABLE IF EXISTS accounts;

CREATE TABLE accounts (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE strategies (
    id         INTEGER PRIMARY KEY,
    account_id INTEGER NOT NULL REFERENCES accounts(id),
    name       TEXT NOT NULL,
    UNIQUE (account_id, name),
    UNIQUE (id, account_id)
);

CREATE TABLE trades (
    id          INTEGER PRIMARY KEY,
    account_id  INTEGER NOT NULL REFERENCES accounts(id),
    strategy_id INTEGER NOT NULL,
    ticker      TEXT    NOT NULL,
    entry_price REAL    NOT NULL CHECK (entry_price > 0),
    exit_price  REAL    NOT NULL CHECK (exit_price > 0),
    quantity    INTEGER NOT NULL CHECK (quantity > 0),
    entry_date  TEXT    NOT NULL,
    exit_date   TEXT    NOT NULL CHECK (exit_date >= entry_date),
    notes       TEXT    NOT NULL DEFAULT '',
    -- a trade can only use a strategy that belongs to the same account
    FOREIGN KEY (strategy_id, account_id) REFERENCES strategies (id, account_id)
);
