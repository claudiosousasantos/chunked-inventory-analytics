# Inventory Movements Analysis

A Python script that analyzes a large warehouse movements file (picks, receipts, returns, and damages) in chunks, without loading it all into memory. It reports stock on hand, negative balances, peak pick hours, an ABC classification, and slow movers, and checks that the chunked result matches a full load.

## Input files
- `inventory_movements.csv`: timestamp, SKU, movement type, and quantity for every movement
- `opening_stock.csv`: the starting stock for each SKU

`make_data.py` creates sample versions of both (22,111 movements, 40 SKUs, fixed random seed).

## How it works
1. **Process in chunks of 5,000 rows:** read only the needed columns, summarize each chunk into per-day, per-SKU, per-movement-type totals (units and lines) plus picks per hour, keep only those small summaries, and combine them at the end
2. **Stock on hand:** picks and damages reduce stock, receipts and returns increase it. Net change is added to opening stock, and negative balances are listed
3. **End-of-day balances:** a running balance per SKU per day, showing which SKUs went below zero, when they first did, for how many days, and how low
4. **Daily picked units and the busiest pick hours**
5. **ABC analysis:** SKUs ranked by pick lines. Class A makes up the first 80% of picks, B the next 15%, and C the last 5%
6. **Slow movers:** days since each SKU was last picked
7. **Verification:** recalculates the daily summary from a full load and compares it with the chunked result
8. Exports `stock_on_hand.csv` and `abc_analysis.csv`

## Example results (sample data)
- 22,111 rows in 5 chunks shrink to a 1,312-row summary
- **Negative stock at the end:** SKU-006 (-1,050) and SKU-025 (-989)
- **Went negative at some point:** SKU-003 (5 days, low of -230), SKU-006 (11 days, -1,408), SKU-010 (1 day, -114), SKU-025 (11 days, -989)
- **Picked units** run between 8,940 and 10,141 a day
- **Busiest pick hours:** 10:00 (15.9% of picked units), 14:00 (14.6%), and 15:00 (12.0%)
- **ABC:** A is 16 SKUs (80.5% of pick lines), B is 14 SKUs (14.8%), and C is 9 SKUs (4.8%). SKU-001 alone accounts for 23.7%
- **Slow movers:** SKU-036 (11 days since last pick), SKU-037 (8 days), and SKU-038 (5 days)
- **Chunked result matches full load:** True

## How to run
```bash
python make_data.py     # creates the two input CSV files
python inventory_analysis.py
```

## What I learned
- Reading big files with `chunksize`, `usecols`, and `parse_dates`
- Why chunk summaries combine correctly: sums and counts add up, while averages don't
- Re-aggregating combined summaries with `groupby(level=...)`
- Signing movements with a dictionary to calculate net change
- Running balances with `groupby().cumsum()`
- ABC classification with cumulative shares, using the share *before* each SKU is added
- Verifying an optimized approach against the simple one with `DataFrame.equals()`
- Generating reproducible sample data with a seeded random generator

## Limitations
- **Sample data only.** The numbers come from a generator, not a real warehouse.
- The verification step loads the whole file, so it's for demonstration. Remove it for truly large files.
- `qty` is read as a 16-bit integer to save memory, so a single quantity above 32,767 would be corrupted.
- Movement types other than PICK, RECEIPT, RETURN, and DAMAGE are ignored in the stock calculation without a warning, and SKUs missing from the opening stock file are left out of the stock table.
- SKUs that were never picked don't appear in the ABC analysis or in the slow movers.
- End-of-day balances only cover days that had movements.
- ABC classes use how often a SKU is picked, not its value.

## Dependencies
Requires pandas and NumPy:
```bash
pip install pandas numpy
```
