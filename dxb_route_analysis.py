"""DXB route profitability analysis (synthetic data). Uses pandas, matplotlib, statistics only."""
import random
import statistics as st
import pandas as pd
import matplotlib.pyplot as plt

random.seed(42)  # same data every run

# 1. Route assumptions: distance (km), seats, base fare (AED), cost per km (AED)
ROUTES = {
    "DXB-LHR": (5500, 354, 2600, 95),
    "DXB-JFK": (11000, 354, 4200, 85),
    "DXB-BOM": (1930, 300, 900, 100),
    "DXB-CAI": (2400, 180, 1200, 80),
    "DXB-CMB": (3000, 180, 1100, 120),
}

# 2. Build 200 synthetic flights with random variation
rows = []
for _ in range(200):
    route = random.choice(list(ROUTES))
    dist, cap, fare, cpk = ROUTES[route]
    rows.append({
        "route": route,
        "distance_km": dist,
        "aircraft_capacity": cap,
        "seats_sold": int(cap * random.uniform(0.60, 0.95)),
        "avg_ticket_price_aed": round(fare * random.uniform(0.90, 1.10)),
        "operating_cost_aed": round(dist * cpk * random.uniform(0.95, 1.05)),
    })
df = pd.DataFrame(rows)

# 3. Per-flight metrics
df["load_factor_pct"] = df["seats_sold"] / df["aircraft_capacity"] * 100
df["revenue_aed"] = df["seats_sold"] * df["avg_ticket_price_aed"]
df["profit_aed"] = df["revenue_aed"] - df["operating_cost_aed"]
# Break-even LF = load factor at which revenue exactly covers cost
df["breakeven_lf_pct"] = (
    df["operating_cost_aed"] / (df["aircraft_capacity"] * df["avg_ticket_price_aed"]) * 100
)

# 4. Route summary using groupby with statistics.mean / stdev
summary = df.groupby("route").agg(
    flights=("route", "count"),
    avg_load_factor=("load_factor_pct", st.mean),
    avg_profit=("profit_aed", st.mean),
    profit_stdev=("profit_aed", st.stdev),
    breakeven_lf=("breakeven_lf_pct", st.mean),
).round(1).sort_values("avg_profit", ascending=False)
print(summary, "\n")

# 5. Charts
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

colors = ["seagreen" if p > 0 else "indianred" for p in summary["avg_profit"]]
ax1.bar(summary.index, summary["avg_profit"], color=colors)
ax1.axhline(0, color="black", linewidth=0.8)
ax1.set(title="Average Profit per Flight by Route", ylabel="Profit (AED)")

for route, grp in df.groupby("route"):
    ax2.scatter(grp["load_factor_pct"], grp["profit_aed"], label=route, alpha=0.6)
ax2.axhline(0, color="black", linewidth=0.8)
ax2.set(title="Load Factor vs Profit", xlabel="Load Factor (%)", ylabel="Profit (AED)")
ax2.legend()

plt.tight_layout()
plt.savefig("dxb_route_charts.png", dpi=150)
plt.show()

# 6. Business summary
print("BUSINESS SUMMARY")
for route, r in summary.iterrows():
    if r["avg_profit"] > 0 and r["avg_load_factor"] > r["breakeven_lf"] + 10:
        print(f"EXPAND {route}: profitable, LF {r['avg_load_factor']}% vs break-even {r['breakeven_lf']}%")
    elif r["avg_profit"] > 0:
        print(f"KEEP   {route}: profitable but thin margin of safety")
    else:
        print(f"CUT/FIX {route}: loses AED {abs(r['avg_profit']):,.0f}/flight; needs {r['breakeven_lf']}% LF to break even")
