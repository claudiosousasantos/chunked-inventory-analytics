import os
import pandas as pd

FILE = "inventory_movements.csv"
CHUNK_ROWS = 5000

# ---------- 1. Process the big file in chunks ----------
daily_parts = []
hourly_parts = []
chunks = 0
rows = 0

reader = pd.read_csv(
    FILE,
    chunksize=CHUNK_ROWS,
    usecols=["ts", "sku", "movement_type", "qty"],
    parse_dates=["ts"],
    dtype={"qty": "int16"},
)

for chunk in reader:
    chunks += 1
    rows += len(chunk)

    chunk["qty"] = chunk["qty"].astype("int64")
    chunk["date"] = chunk["ts"].dt.date

    daily = chunk.groupby(["date", "sku", "movement_type"]).agg(
        units=("qty", "sum"),
        lines=("qty", "count"),
    )
    daily_parts.append(daily)

    picks = chunk[chunk["movement_type"] == "PICK"]
    hourly = picks.groupby(picks["ts"].dt.hour.rename("hour")).agg(
        units=("qty", "sum"),
        lines=("qty", "count"),
    )
    hourly_parts.append(hourly)

daily = pd.concat(daily_parts).groupby(level=["date", "sku", "movement_type"]).sum().reset_index()
hourly = pd.concat(hourly_parts).groupby(level="hour").sum()

print(f"File: {os.path.getsize(FILE) / 1e6:.2f} MB | chunks: {chunks} | rows: {rows:,}")
print(f"Summary table: {len(daily)} rows (down from {rows:,})")

# ---------- 2. Stock on hand ----------
sign = {"PICK": -1, "RECEIPT": 1, "RETURN": 1, "DAMAGE": -1}
daily["signed_units"] = daily["units"] * daily["movement_type"].map(sign)

opening = pd.read_csv("opening_stock.csv")
net = daily.groupby("sku")["signed_units"].sum().rename("net_change").reset_index()

stock = pd.merge(opening, net, on="sku", how="left")
stock["net_change"] = stock["net_change"].fillna(0)
stock["on_hand"] = stock["opening_stock"] + stock["net_change"]

print("\nSTOCK ON HAND")
print(stock.to_string(index=False))
print("\nNegative stock (impossible, so check the data):")
print(stock[stock["on_hand"] < 0][["sku", "on_hand"]].to_string(index=False))

# ---------- 3. End-of-day balances ----------
day_sku = (daily.groupby(["sku", "date"])["signed_units"].sum().reset_index()
                .sort_values(["sku", "date"]))
day_sku = pd.merge(day_sku, opening, on="sku")
day_sku["end_of_day"] = day_sku["opening_stock"] + day_sku.groupby("sku")["signed_units"].cumsum()

negative_days = day_sku[day_sku["end_of_day"] < 0]
print("\nSKUs WITH NEGATIVE END-OF-DAY BALANCE")
print(negative_days.groupby("sku").agg(
    first_date=("date", "min"),
    days_negative=("date", "count"),
    lowest=("end_of_day", "min"),
))

# ---------- 4. Daily volume and peak hours ----------
print("\nDAILY PICKED UNITS")
print(daily[daily["movement_type"] == "PICK"].groupby("date")["units"].sum())

hourly["share_pct"] = (hourly["units"] / hourly["units"].sum() * 100).round(1)
print("\nBUSIEST PICK HOURS")
print(hourly.sort_values("units", ascending=False).head(3))

# ---------- 5. ABC analysis ----------
pick_lines = (daily[daily["movement_type"] == "PICK"]
              .groupby("sku")["lines"].sum()
              .sort_values(ascending=False))

abc = pick_lines.reset_index()
abc["share_pct"] = abc["lines"] / abc["lines"].sum() * 100
abc["cum_pct"] = abc["share_pct"].cumsum()
abc["cum_before"] = abc["cum_pct"] - abc["share_pct"]


def abc_class(cum_before):
    if cum_before < 80:
        return "A"
    elif cum_before < 95:
        return "B"
    else:
        return "C"


abc["class"] = abc["cum_before"].apply(abc_class)

print("\nABC ANALYSIS (by pick lines)")
print(abc[["sku", "lines", "share_pct", "cum_pct", "class"]].round(1).to_string(index=False))
print(abc.groupby("class").agg(skus=("sku", "count"), share_pct=("share_pct", "sum")).round(1))

# ---------- 6. Slow movers ----------
as_of = pd.Timestamp(daily["date"].max())
last_pick = daily[daily["movement_type"] == "PICK"].groupby("sku")["date"].max()
days_since = (as_of - pd.to_datetime(last_pick)).dt.days.rename("days_since_last_pick")

print("\nLONGEST SINCE LAST PICK")
print(days_since.sort_values(ascending=False).head(3))

# ---------- 7. Verify: chunked result equals full-load result ----------
full = pd.read_csv(FILE, parse_dates=["ts"])
full["date"] = full["ts"].dt.date
check = (full.groupby(["date", "sku", "movement_type"])
             .agg(units=("qty", "sum"), lines=("qty", "count"))
             .reset_index())

same = check.equals(daily[["date", "sku", "movement_type", "units", "lines"]])
print(f"\nChunked result matches full load: {same}")

# ---------- 8. Save the results ----------
stock.to_csv("stock_on_hand.csv", index=False)
abc.to_csv("abc_analysis.csv", index=False)