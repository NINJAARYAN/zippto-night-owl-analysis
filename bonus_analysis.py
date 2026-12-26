import pandas as pd
import numpy as np
from scipy import stats
from analysis import load_and_clean_data

def run_bonus_analysis():
    delivered, _, _, _, _ = load_and_clean_data()
    launch_dt = pd.Timestamp("2026-09-28 00:00:00")

    # 1. Daytime Habit / Halo Effect (Difference-in-Differences)
    sl_night_users = set(
        delivered[(delivered["since_launch"]) & (delivered["is_night"])]["customer_id"].unique()
    )
    all_users = set(delivered["customer_id"].unique())

    day_pre = delivered[(~delivered["since_launch"]) & (~delivered["is_night"])].groupby("customer_id")["order_id"].count()
    day_post = delivered[(delivered["since_launch"]) & (~delivered["is_night"])].groupby("customer_id")["order_id"].count()

    b1 = pd.DataFrame({"customer_id": list(all_users)})
    b1["is_night_user"] = b1["customer_id"].isin(sl_night_users)
    b1["day_pre"] = b1["customer_id"].map(day_pre).fillna(0)
    b1["day_post"] = b1["customer_id"].map(day_post).fillna(0)
    b1["day_diff"] = b1["day_post"] - b1["day_pre"]

    nu = b1[b1["is_night_user"]]
    du = b1[~b1["is_night_user"]]
    did = nu["day_diff"].mean() - du["day_diff"].mean()
    _, p_val = stats.ttest_ind(nu["day_diff"], du["day_diff"], equal_var=False)

    print("=== Daytime Habit (DiD) ===")
    print(f"Night users (n={len(nu):,}): Pre={nu['day_pre'].mean():.3f}, Post={nu['day_post'].mean():.3f}, Change={nu['day_diff'].mean():+.3f}")
    print(f"Day-only users (n={len(du):,}): Pre={du['day_pre'].mean():.3f}, Post={du['day_post'].mean():.3f}, Change={du['day_diff'].mean():+.3f}")
    print(f"DiD: {did:+.3f} day orders/user (p={p_val:.4f})")

    # 2. 4-Week Night Demand Forecast (Linear Trend on Weeks 1-8)
    sl_night = delivered[(delivered["since_launch"]) & (delivered["is_night"])].copy()
    sl_night["week_num"] = ((sl_night["created_at_ist"] - launch_dt).dt.days // 7) + 1
    wk_counts = sl_night.groupby("week_num")["order_id"].count().reset_index(name="night_orders")

    slope, intercept, r_val, _, _ = stats.linregress(wk_counts["week_num"], wk_counts["night_orders"])
    print("\n=== 4-Week Night Demand Forecast (Weeks 9-12) ===")
    print(f"Linear trend: slope={slope:+.2f} orders/week, intercept={intercept:.2f}, R^2={r_val**2:.4f}")
    for w in [9, 10, 11, 12]:
        print(f"Week {w}: {intercept + slope * w:,.0f} night orders")

if __name__ == "__main__":
    run_bonus_analysis()
