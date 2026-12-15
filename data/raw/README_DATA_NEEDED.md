# Raw Dataset Drop-In Folder (`data/raw/`)

Place your downloaded **Kaggle dataset** or **canteen-approved daily log CSV** inside this folder (`data/raw/`).

## Rules
1. **Do NOT modify or overwrite** the original raw CSV file stored here.
2. Once you place a CSV here, run the column analyzer before integrating it:
   ```bash
   python -m ml.pipeline.data_loader --inspect data/raw/your_dataset.csv
   ```
3. The analyzer will inspect actual column names, report which of the 9 official ML-05 fields are present or missing, and help generate a transparent column mapping.

## Required Official ML-05 Schema
- `service_date` (YYYY-MM-DD)
- `meal_slot` (e.g., Breakfast, Lunch, Snacks, Dinner)
- `item_id` (unique item identifier, e.g., ITEM-01)
- `units_prepared` (integer >= 0)
- `units_sold` (integer >= 0)
- `leftover_units` (integer >= 0)
- `price_band` (Budget, Standard, Premium)
- `event_flag` (0 or 1)
- `day_type` (Weekday, Weekend, Exam, Holiday)
