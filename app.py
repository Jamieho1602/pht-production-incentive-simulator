from decimal import Decimal, ROUND_HALF_UP

import streamlit as st


TEAMS = {
    "Production": {
        "salary": 2018, "limits": [145, 150, 155, 158, 160],
        "quality": ["Rework hours per converted unit"],
        "quality_limits": [0.10, 0.20, 0.30, 0.40],
        "history": [(164.37, [0.396]), (152.84, [0.876]),
                    (148.82, [0.161]), (149.12, [0.222])],
    },
    "QC": {
        "salary": 2384, "limits": [11.9, 12.4, 12.9, 13.4, 13.9],
        "quality": ["IQC escape rate (%)", "OQC escape rate (%)"],
        "quality_limits": [0.50, 1.00, 1.50, 2.00],
        "history": [(12.19, [0, 0]), (11.39, [0, 0.57]),
                    (13.20, [0, 4.09]), (13.96, [1.10, 0])],
    },
    "Store": {
        "salary": 1988, "limits": [9, 9.5, 10, 10.5, 11],
        "quality": ["Packing accuracy (%)", "Goods receipt (GRN) accuracy (%)"],
        "quality_limits": [99.9, 97, 95, 90],
        "history": [(17.01, []), (13.15, []), (9.48, []), (8.98, [])],
    },
}
QUARTERS = ["Jul–Sep 2025", "Oct–Dec 2025", "Jan–Mar 2026", "Apr–Jun 2026"]


def payout(team, salary, pool_months, hours, quality, safety, attendance):
    config = TEAMS[team]
    prod_tier = next((tier for limit, tier in zip(config["limits"], [110, 100, 90, 80, 70])
                      if hours <= limit), 0)
    quality_tiers = []
    for value in quality:
        limits = config["quality_limits"]
        pairs = zip(limits, [100, 90, 80, 70])
        if team == "Store":
            tier = next((tier for limit, tier in pairs if value >= limit), 0)
        else:
            tier = next((tier for limit, tier in pairs if value <= limit), 0)
        quality_tiers.append(tier)

    pool = Decimal(str(salary)) * Decimal(str(pool_months))
    reserve = min(pool, Decimal(300))
    balance = pool - reserve
    awards = reserve * Decimal(3 * safety + 50 * attendance) / 300
    productivity = balance * Decimal("0.70") * prod_tier / 100
    quality_awards = [
        balance * Decimal("0.30") * tier / (100 * len(config["quality"]))
        for tier in quality_tiers
    ]
    return awards, productivity, quality_awards, prod_tier, quality_tiers


def money(value):
    rounded = Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"RM {rounded:,.2f}"


st.set_page_config(page_title="PHT Incentive Simulator", layout="wide")
st.title("PHT Incentive Simulator")
team = st.radio("Choose a team", list(TEAMS), horizontal=True)
config = TEAMS[team]
if team == "Production":
    st.write("Try Aiman’s example using the Production team’s average basic pay.")
else:
    st.write(f"Try a quarterly payout using the {team} team’s average basic pay.")

demo, replay = st.tabs(["Try a quarter", "FY2026 replay"])
with demo:
    controls, results = st.columns([1, 1])
    with controls:
        st.subheader("Scenario inputs")
        salary = st.number_input("Monthly basic pay (RM)", min_value=1,
                                 value=config["salary"], step=10, key=f"salary-{team}")
        target = float(config["limits"][1])
        hours = st.number_input("Hours per converted unit", min_value=0.0, value=target,
                                step=0.1, format="%.2f", key=f"hours-{team}")
        quality_values = []
        include_quality = team != "Store" or st.checkbox(
            "Include estimated Store accuracy", value=False
        )
        if include_quality:
            for label in config["quality"]:
                quality_values.append(st.number_input(
                    label, min_value=0.0, max_value=100.0 if team != "Production" else None,
                    value=config["quality_limits"][0], step=0.01, format="%.2f"
                ))
        safety = st.selectbox("Monthly safety reward (RM)", [50, 40, 30, 20, 0])
        attendance = st.selectbox("Months qualifying for attendance reward", [3, 2, 1, 0])
        pool_options = [0.25, 0.35] + [step / 4 for step in range(2, 17)]
        pool = st.selectbox("Pool (months of basic pay)", pool_options, index=2)
        st.caption("The selected safety reward applies to all three months.")

    awards, productivity, quality_awards, prod_tier, quality_tiers = payout(
        team, salary, pool, hours, quality_values, safety, attendance
    )
    with results:
        st.subheader("Estimated quarterly payout")
        st.metric("Total", money(awards + productivity + sum(quality_awards)))
        rows = [
            {"Component": "Safety and attendance", "Payout": money(awards)},
            {"Component": f"Productivity · {prod_tier}%", "Payout": money(productivity)},
        ]
        for label, tier, amount in zip(config["quality"], quality_tiers, quality_awards):
            rows.append({"Component": f"{label} · {tier}%", "Payout": money(amount)})
        st.table(rows)
        st.caption(f"Productivity target is {target:g} hours per converted unit. Lower is better.")
        if not include_quality:
            st.caption("This scenario excludes Store accuracy. Enable the checkbox to model it.")

with replay:
    rows = []
    annual = Decimal(0)
    for quarter, (actual_hours, actual_quality) in zip(QUARTERS, config["history"]):
        awards, productivity, quality_awards, _, _ = payout(
            team, config["salary"], 0.5, actual_hours, actual_quality, 50, 3
        )
        quarterly = awards + productivity + sum(quality_awards)
        annual += quarterly
        rows.append({"Quarter": quarter, "Hours per unit": actual_hours,
                     "Payout": money(quarterly)})
    employee = "Aiman’s" if team == "Production" else f"{team} employee’s"
    st.metric(f"{employee} illustrative annual payout", money(annual))
    st.table(rows)
    st.caption("Uses the team’s average basic pay, a 0.5-month pool each quarter, "
               "and full safety and attendance rewards.")
    if team == "Store":
        st.caption("The historical replay excludes Store accuracy because the source data was unavailable.")
