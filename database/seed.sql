-- =============================================================================
-- Smart Canteen Food Waste Planner (ML-05)
-- Initial Seed Data (Manager Account, Cost Settings, Menu Items, Events, Closures)
-- Update or rotate the seeded manager account password after local initialization.
-- =============================================================================

USE smart_canteen_db;

-- Create your manager account securely via `python -m database.init_db` using
-- `INITIAL_MANAGER_USERNAME` and `INITIAL_MANAGER_PASSWORD` from your local `.env` file,
-- or insert a custom PBKDF2 hash generated locally with `werkzeug.security.generate_password_hash`.

INSERT IGNORE INTO cost_settings (
    setting_key,
    shortage_penalty_multiplier,
    waste_penalty_multiplier,
    high_perishability_max_overprep_pct,
    medium_perishability_max_overprep_pct,
    low_perishability_max_overprep_pct,
    currency_symbol,
    time_horizon_label
) VALUES (
    'default',
    1.50,
    1.00,
    12.00,
    25.00,
    40.00,
    'INR',
    'Next single meal service'
);

INSERT IGNORE INTO food_items (item_code, item_name, category, unit_cost, selling_price, price_band, perishability, shelf_life_hours, is_active)
VALUES
    ('ITEM-01', 'Masala Veg Thali', 'Main Meal', 42.00, 75.00, 'Standard', 'High', 4, TRUE),
    ('ITEM-02', 'Paneer Biryani Bowl', 'Main Meal', 58.00, 110.00, 'Premium', 'High', 4, TRUE),
    ('ITEM-03', 'Samosa & Chutney (2pc)', 'Snacks', 12.00, 25.00, 'Budget', 'Medium', 6, TRUE),
    ('ITEM-04', 'Curd Rice & Pickle', 'Main Meal', 26.00, 50.00, 'Budget', 'High', 5, TRUE),
    ('ITEM-05', 'Grilled Sandwich Combo', 'Fast Food', 35.00, 70.00, 'Standard', 'Medium', 6, TRUE);

INSERT IGNORE INTO events (event_date, event_name, event_type, expected_boost_pct, is_active, is_cancelled, notes)
VALUES
    ('2026-10-08', 'Annual Tech Symposium Day 1', 'Campus Fest', 30.00, TRUE, FALSE, 'Seeded campus calendar event'),
    ('2026-10-09', 'Annual Tech Symposium Day 2', 'Campus Fest', 30.00, TRUE, FALSE, 'Seeded campus calendar event'),
    ('2026-10-22', 'Inter-Department Sports Meet', 'Sports Event', 25.00, TRUE, FALSE, 'Seeded campus calendar event'),
    ('2026-11-02', 'Alumni Homecoming Lunch', 'Special Event', 30.00, TRUE, FALSE, 'Seeded campus calendar event'),
    ('2026-11-19', 'Campus Cultural Evening', 'Campus Fest', 32.00, TRUE, FALSE, 'Upcoming campus event'),
    ('2026-12-14', 'Winter Hackathon Kickoff', 'Tech Event', 28.00, TRUE, FALSE, 'Upcoming campus event');

INSERT IGNORE INTO closure_days (closure_date, reason, is_closed, corrected_by_manager)
VALUES
    ('2026-10-14', 'Campus Power & Kitchen Maintenance Closure', TRUE, TRUE),
    ('2026-10-28', 'Public Holiday - Canteen Closed', TRUE, TRUE);
