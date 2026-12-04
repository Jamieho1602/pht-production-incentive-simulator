from decimal import Decimal, ROUND_HALF_UP

import streamlit as st


def payout(salary, pool_months, hours, rework, safety, attendance_months):
    productivity_tier = next(
        (tier for limit, tier in [(145, 110), (150, 100), (155, 90),
                                  (158, 80), (160, 70)] if hours <= limit),
        0,
    )
    quality_tier = next(
        (tier for limit, tier in [(0.10, 100), (0.20, 90),
                                  (0.30, 80), (0.40, 70)] if rework <= limit),
        0,
    )
    pool = Decimal(str(salary)) * Decimal(str(pool_months))
    monthly_reserve = min(pool, Decimal(300))
    balance = pool - monthly_reserve
    monthly_awards = monthly_reserve * Decimal(3 * safety + 50 * attendance_months) / 300
    productivity = balance * Decimal("0.70") * productivity_tier / 100
    quality = balance * Decimal("0.30") * quality_tier / 100
    return monthly_awards, productivity, quality, productivity_tier, quality_tier


def money(value):
    rounded = Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"RM {rounded:,.2f}"


st.set_page_config(page_title="Aiman’s PHT Incentive Simulator", layout="wide")
st.title("Aiman’s PHT Incentive Simulator")
st.write("See how Production results change one operator’s quarterly payout.")
demo, replay = st.tabs(["Try a quarter", "FY2026 replay"])

with demo:
    controls, results = st.columns([1, 1])
    with controls:
        st.subheader("Scenario inputs")
        salary = st.number_input("Monthly basic pay (RM)", min_value=1, value=2018, step=10)
        hours = st.number_input("Production hours per converted unit", min_value=0.0,
                                value=150.0, step=0.1, format="%.2f")
        rework = st.number_input("Rework hours per converted unit", min_value=0.0,
                                 value=0.10, step=0.01, format="%.2f")
        safety = st.selectbox("Monthly safety reward (RM)", [50, 40, 30, 20, 0])
        attendance = st.selectbox("Months qualifying for attendance reward", [3, 2, 1, 0])
        pool = st.selectbox("Pool (months of basic pay)", [0.25, 0.35, 0.5, 1.0], index=2)
        st.caption("The selected safety reward applies to all three months.")
    awards, productivity, quality, prod_tier, quality_tier = payout(
        salary, pool, hours, rework, safety, attendance
    )
    with results:
        st.subheader("Estimated quarterly payout")
        st.metric("Total", money(awards + productivity + quality))
        st.table([
            {"Component": "Safety and attendance", "Payout": money(awards)},
            {"Component": f"Productivity · {prod_tier}%", "Payout": money(productivity)},
            {"Component": f"Quality · {quality_tier}%", "Payout": money(quality)},
        ])
        st.caption("Production target is 150 hours per converted unit. At 145 hours or less, "
                   "the productivity component pays at 110%.")

with replay:
    history = [
        ("Jul–Sep 2025", 164.37, 0.396),
        ("Oct–Dec 2025", 152.84, 0.876),
        ("Jan–Mar 2026", 148.82, 0.161),
        ("Apr–Jun 2026", 149.12, 0.222),
    ]
    rows = []
    annual = Decimal(0)
    for quarter, actual_hours, actual_rework in history:
        actual = payout(2018, 0.5, actual_hours, actual_rework, 50, 3)
        quarterly = sum(actual[:3])
        annual += quarterly
        rows.append({"Quarter": quarter, "Hours per unit": actual_hours,
                     "Rework hours per unit": actual_rework, "Payout": money(quarterly)})
    st.metric("Aiman’s illustrative annual payout", money(annual))
    st.table(rows)
    st.caption("Assumes RM 2,018 monthly basic pay, a 0.5-month pool each quarter, "
               "and full safety and attendance rewards.")
