import json
import pandas as pd
import numpy as np
from scipy import stats

def load_and_clean_data(data_dir="zippto_data"):
    orders = pd.read_csv(f"{data_dir}/orders.csv")
    exp = pd.read_csv(f"{data_dir}/experiment_assignment.csv")
    stores = pd.read_csv(f"{data_dir}/stores.csv")
    rider_cost = pd.read_csv(f"{data_dir}/cost_rider_by_hour.csv")
    with open(f"{data_dir}/cost_sheet.json") as f:
        cost_sheet = json.load(f)

    raw_rows = len(orders)
    utc_rows = int(orders["created_at"].astype(str).str.endswith("Z").sum())

    # Normalize city spellings
    city_map = {
        "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
        "mumbai": "Mumbai", "bombay": "Mumbai",
        "gurugram": "Gurugram", "gurgaon": "Gurugram",
        "hyderabad": "Hyderabad", "hyd": "Hyderabad"
    }
    orders["city_clean"] = orders["city"].astype(str).str.strip().str.lower().map(city_map)

    # Convert UTC timestamps to IST (+05:30)
    is_utc = orders["created_at"].astype(str).str.endswith("Z")
    ts_utc = pd.to_datetime(orders.loc[is_utc, "created_at"], utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    ts_ist = pd.to_datetime(orders.loc[~is_utc, "created_at"])
    orders["created_at_ist"] = pd.NaT
    orders.loc[is_utc, "created_at_ist"] = ts_utc
    orders.loc[~is_utc, "created_at_ist"] = ts_ist
    orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])

    # Remove duplicates on order_id (preferring 'app' over 'legacy_pos')
    orders = orders.sort_values(["order_id", "source_system"])
    dup_removed = int(orders.duplicated(subset=["order_id"], keep="first").sum())
    orders_dedup = orders.drop_duplicates(subset=["order_id"], keep="first").copy()

    # Remove test orders
    test_removed = int(orders_dedup["is_test"].sum())
    orders_clean = orders_dedup[~orders_dedup["is_test"]].copy()

    # Time flags
    orders_clean["hour"] = orders_clean["created_at_ist"].dt.hour
    orders_clean["is_night"] = (orders_clean["hour"] >= 0) & (orders_clean["hour"] < 4)
    launch_dt = pd.Timestamp("2026-09-28 00:00:00")
    orders_clean["since_launch"] = orders_clean["created_at_ist"] >= launch_dt

    # Refunds have '-R' suffix on order_id
    refunds = orders_clean[orders_clean["status"] == "REFUNDED"].copy()
    refunds["base_order_id"] = refunds["order_id"].str.replace(r"-R$", "", regex=True)
    refund_agg = (
        refunds.groupby("base_order_id", as_index=False)["gmv"]
        .sum()
        .rename(columns={"base_order_id": "order_id", "gmv": "refund_neg"})
    )
    refund_agg["refund_gmv"] = -refund_agg["refund_neg"]

    # Delivered orders only
    delivered = orders_clean[orders_clean["status"] == "DELIVERED"].copy()
    delivered = delivered.merge(refund_agg[["order_id", "refund_gmv"]], on="order_id", how="left")
    delivered["refund_gmv"] = delivered["refund_gmv"].fillna(0.0)
    delivered["net_gmv"] = delivered["gmv"] - delivered["refund_gmv"]
    delivered["on_time"] = delivered["delivered_minutes"] <= delivered["promised_minutes"]

    # Attach rider cost and revenue
    delivered = delivered.merge(rider_cost, on="hour", how="left")
    gm_rate = cost_sheet["gross_margin_on_goods"]
    pack_cost = cost_sheet["packaging_cost_per_order"]
    delivered["net_revenue"] = gm_rate * (delivered["gmv"] - delivered["discount"]) + delivered["delivery_fee"]
    delivered["cm_before_store"] = delivered["net_revenue"] - delivered["rider_cost_per_order"] - pack_cost

    # Attach experiment group
    delivered = delivered.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")

    return delivered, exp, stores, cost_sheet, {
        "raw_rows": raw_rows,
        "utc_rows": utc_rows,
        "dup_removed": dup_removed,
        "test_removed": test_removed,
        "delivered_all": len(delivered),
    }

def main():
    delivered, exp, stores, cost_sheet, audit = load_and_clean_data()
    launch_dt = pd.Timestamp("2026-09-28 00:00:00")
    sl = delivered[delivered["since_launch"]].copy()
    sl_night = sl[sl["is_night"]]
    sl_day = sl[~sl["is_night"]]

    night_stores = stores[stores["night_enabled"] == True]
    n_nights = (delivered["created_at_ist"].dt.date.max() - launch_dt.date()).days + 1
    store_cost_per_night = cost_sheet["night_store_cost_per_store_per_night_inr"]
    total_night_store_cost = len(night_stores) * n_nights * store_cost_per_night

    print("Q1 Delivered orders (16 wks):", audit["delivered_all"])
    print("Q2 Net GMV by city since launch:\n", sl.groupby("city_clean")["net_gmv"].sum().sort_values(ascending=False))
    print(f"Q3 Night order share: {100.0 * sl['is_night'].mean():.2f}%")
    print(f"Q4 AOV Night: {sl_night['gmv'].mean():.2f} | Day: {sl_day['gmv'].mean():.2f}")
    print(f"Q5 On-time Night: {100.0 * sl_night['on_time'].mean():.2f}% | Day: {100.0 * sl_day['on_time'].mean():.2f}%")
    print(f"Q6 CM/order Night: {(sl_night['cm_before_store'].sum() - total_night_store_cost) / len(sl_night):.2f} | Day: {sl_day['cm_before_store'].mean():.2f}")

    city_ns = night_stores.groupby("city")["store_id"].count().to_dict()
    for city, grp in sl_night.groupby("city_clean"):
        scost = city_ns[city] * n_nights * store_cost_per_night
        print(f"Q7 {city} CM/night order: {(grp['cm_before_store'].sum() - scost) / len(grp):.2f}")

    cust_nc = sl_night.groupby("customer_id")["order_id"].count()
    print(f"Q8 Night repeat rate: {100.0 * (cust_nc >= 2).mean():.2f}%")
    print(f"Q9 Refund rate Night: {100.0 * sl_night['refund_gmv'].sum() / sl_night['gmv'].sum():.2f}% | Day: {100.0 * sl_day['refund_gmv'].sum() / sl_day['gmv'].sum():.2f}%")
    print("Q10 Duplicates removed:", audit["dup_removed"])
    print("Q11 UTC raw rows:", audit["utc_rows"])

    npc = sl_night.groupby("customer_id")["order_id"].count().rename("night_orders")
    exp_df = exp.merge(npc, on="customer_id", how="left").fillna({"night_orders": 0})
    t = exp_df[exp_df["experiment_group"] == "free_delivery"]["night_orders"]
    c = exp_df[exp_df["experiment_group"] == "control"]["night_orders"]
    lift = 100.0 * (t.mean() - c.mean()) / c.mean()
    _, p_val = stats.ttest_ind(t, c, equal_var=False)
    print(f"Q12 Free delivery: {t.mean():.4f} | Control: {c.mean():.4f} | Lift: {lift:.2f}% | p={p_val:.4e}")

if __name__ == "__main__":
    main()
