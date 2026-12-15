# REST API Documentation (`backend/`)

Base URL: `http://localhost:5000/api`  
Authentication: Bearer token (`Authorization: Bearer <token>`) returned from `POST /api/auth/login`.

## Health & Authentication
- `GET /api/health` — Public health check.
- `POST /api/auth/login` — Body: `{ "username": "...", "password": "..." }`. Returns `{ token, user }`.
- `POST /api/auth/logout` — Protected logout acknowledgement.
- `GET /api/auth/me` — Returns current authenticated manager profile.

## Dashboard
- `GET /api/dashboard/summary` — Returns KPIs (food items, prepared, sold, leftover, waste %, predicted demand, recommended prep, waste cost, lost-sales cost), 14-day daily series, weekly series, next-service item predictions, and `data_origins`.

## Food Items (CRUD)
- `GET /api/food-items` — List active menu items.
- `GET /api/food-items/<id>` — Get single food item details.
- `POST /api/food-items` — Create menu item (`item_code`, `item_name`, `category`, `unit_cost`, `selling_price`, `price_band`, `perishability`, `shelf_life_hours`).
- `PUT /api/food-items/<id>` — Update food item.
- `DELETE /api/food-items/<id>` — Delete food item.

## Inventory & Reconciliation (FR-01, FR-03)
- `GET /api/inventory?status=MISMATCH|MATCHED|DOCUMENTED_DISPOSAL` — List reconciled inventory records + summary counts.
- `GET /api/inventory/alerts` — List mismatch alerts only.
- `POST /api/inventory` — Record prepared, sold, leftover, optional `other_disposal_units` + `disposal_notes`; automatically evaluates FR-01 reconciliation and FR-03 stock-out censoring.
- `PUT /api/inventory/<id>` — Update inventory entry and recompute reconciliation.
- `DELETE /api/inventory/<id>` — Delete inventory entry.

## Demand Forecasting (FR-02, FR-05)
- `GET /api/forecasts/metrics` — Model benchmark table (Baseline, Ridge, RandomForest, GradientBoosting), chronological split details, per-item errors, top 3 error examples.
- `GET /api/forecasts/actual-vs-predicted` — Holdout test series comparing unconstrained demand, ML prediction, and baseline.
- `POST /api/forecasts/predict` — Generate live ML demand forecasts + 90% uncertainty intervals (`service_date`, `meal_slot`, optional `item_id`, `event_flag`, `day_type`).
- `GET /api/forecasts/history` — Recent saved forecasts.

## Preparation Recommendations & Manager Overrides (FR-03, FR-05)
- `GET /api/recommendations` — List recent recommendations and manager overrides.
- `POST /api/recommendations/generate` — Generate shelf-life-capped preparation recommendations with explanations.
- `POST /api/recommendations/override` — Save manager override (`item_id`, `service_date`, `meal_slot`, `original_recommended_qty`, `override_qty`, `override_reason`).
- `GET /api/recommendations/overrides` — Audit log of saved overrides.

## Waste Analytics & Scenario Simulator (FR-04)
- `GET /api/analytics/waste` — Daily, weekly, and item-wise waste percentages, waste costs, and high-wastage flags.
- `POST /api/simulator/run` — Compare Conservative, Balanced, and High-Service policies under user-specified `shortage_penalty`, `waste_penalty`, `event_flag`, and `perishability`.

## Reports & Settings
- `GET /api/reports/<daily|weekly|waste|forecast>?format=json|csv|pdf` — Generate and export operational reports.
- `GET / PUT /api/settings/costs` — Read or update cost multipliers, shelf-life caps, currency, and time horizon.
- `GET / POST /api/settings/events`, `PUT / DELETE /api/settings/events/<id>` — Manage campus events & cancellations (AT-02).
- `GET / POST /api/settings/closures`, `DELETE /api/settings/closures/<id>` — Correct unusual closure days (NFR-03).
- `GET /api/settings/dataset-status` & `POST /api/settings/dataset-inspect` — Inspect raw CSVs in `data/raw/`.
