INSERT INTO accounts (id, name) VALUES (1, 'Demo Account');
INSERT INTO strategies (id, account_id, name) VALUES
    (1, 1, 'Breakout'), (2, 1, 'Pullback'), (3, 1, 'Swing');
INSERT INTO trades (account_id, strategy_id, ticker, entry_price, exit_price,
                    quantity, entry_date, exit_date, notes)
VALUES (1, 1, 'AAPL', 180.00, 185.50, 10, '2026-11-02', '2026-11-05',
        'Sample trade: broke above resistance.');
