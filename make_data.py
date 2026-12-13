import numpy as np
import pandas as pd

rs = np.random.RandomState(42)      # fixed seed: everyone gets the same data
n = 20000

skus = ["SKU-%02d" % i for i in range(1, 13)]
popularity = np.array([0.30, 0.20, 0.14, 0.10, 0.08, 0.06, 0.04, 0.03, 0.02, 0.015, 0.01, 0.005])
popularity = popularity / popularity.sum()

movement_types = np.array(["PICK", "RECEIPT", "RETURN", "DAMAGE"])
type_probs = [0.88, 0.04, 0.06, 0.02]

hour_weights = np.array([0, 0, 0, 0, 0, 0, 3, 5, 7, 9, 10, 8,
                         5, 6, 9, 10, 8, 6, 4, 3, 2, 1, 0, 0], dtype=float)
hour_probs = hour_weights / hour_weights.sum()

day = rs.randint(0, 7, size=n)
hour = rs.choice(24, size=n, p=hour_probs)
second = rs.randint(0, 3600, size=n)

seconds = np.sort(day * 86400 + hour * 3600 + second)
ts = pd.Timestamp("2024-01-08") + pd.to_timedelta(seconds, unit="s")

movement = rs.choice(movement_types, size=n, p=type_probs)
sku = rs.choice(skus, size=n, p=popularity)

qty = np.where(movement == "PICK", rs.randint(1, 6, size=n),
      np.where(movement == "RECEIPT", rs.randint(20, 101, size=n),
      np.where(movement == "RETURN", rs.randint(1, 4, size=n), rs.randint(1, 3, size=n))))

log = pd.DataFrame({"event_id": np.arange(1, n + 1), "ts": ts, "sku": sku,
                    "movement_type": movement, "qty": qty})

# Simulate a "dead" item: SKU-12 stops moving after January 10
log = log[~((log["sku"] == "SKU-12") & (log["ts"] >= "2024-01-11"))]
log.to_csv("inventory_movements.csv", index=False)

opening = pd.DataFrame({"sku": skus,
                        "opening_stock": [1200, 900, 700, 500, 400, 300, 250, 200, 150, 120, 100, 80]})
opening.to_csv("opening_stock.csv", index=False)

print(len(log), log["ts"].min(), log["ts"].max())
print(log["movement_type"].value_counts())

import os
print(os.getcwd())