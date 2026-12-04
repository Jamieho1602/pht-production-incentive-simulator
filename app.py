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
               "and full safety and attendance rewards.")import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="PHT Incentive Simulator", page_icon="⚙️", layout="wide"
)

st.title("🏭 PHT Tiered Production Incentive Simulator")
st.markdown(
    "### Executive Gainsharing Dashboard: Efficiency, Safety & Attendance"
)

# ==========================================
# SIDEBAR INPUTS
# ==========================================
st.sidebar.header("📊 Production Volume & Rates")
units = st.sidebar.slider(
    "Monthly Radiators Produced", min_value=80, max_value=200, value=150, step=5
)
rate = st.sidebar.number_input(
    "Loaded Conversion Rate (RM/hr)", value=25.0, step=1.0
)

st.sidebar.markdown("---")
st.sidebar.header("⏱️ Actual Hours per Unit")
prod_actual_h = st.sidebar.slider(
    "Production Actual (Target: 150h)", 130.0, 170.0, 145.0, 0.5
)
qc_actual_h = st.sidebar.slider(
    "QC Actual (Target: 13.0h)", 10.0, 16.0, 12.5, 0.1
)
store_actual_h = st.sidebar.slider(
    "Store Actual (Target: 10.0h)", 8.0, 13.0, 9.5, 0.1
)

st.sidebar.markdown("---")
st.sidebar.header("🛡️ Plant Compliance Controls")
safety_achieved = st.sidebar.checkbox(
    "Zero Safety Incidents (Plant-wide)", value=True
)
safety_monthly_amt = st.sidebar.number_input(
    "Safety Monthly Reward / Worker (RM)", value=50.0, step=10.0
)

attendance_achieved = st.sidebar.checkbox(
    "Attendance Target Met (>=95%)", value=True
)
attendance_monthly_amt = st.sidebar.number_input(
    "Attendance Monthly Reward / Worker (RM)", value=30.0, step=10.0
)

st.sidebar.markdown("---")
st.sidebar.header("👥 Headcounts")
prod_hc = st.sidebar.number_input("Production Headcount", value=60)
qc_hc = st.sidebar.number_input("QC Headcount", value=6)
store_hc = st.sidebar.number_input("Store Headcount", value=5)


# ==========================================
# TIER LOGIC FUNCTIONS
# ==========================================
def get_prod_tier(h):
  if h < 140.0:
    return "Highest (<140h)", 1.25, "✅ Tier 1"
  elif 140.0 <= h <= 149.9:
    return "Higher (140-149.9h)", 1.00, "✅ Tier 2"
  elif h == 150.0:
    return "Baseline (150h)", 0.50, "✅ Baseline"
  elif 150.1 <= h <= 160.0:
    return "Lesser (150.1-160h)", 0.25, "⚠️ Tier 4"
  else:
    return "No Reward (>160h)", 0.00, "❌ No Reward"


def get_qc_tier(h):
  if h < 11.5:
    return "Highest (<11.5h)", 1.25, "✅ Tier 1"
  elif 11.5 <= h <= 12.9:
    return "Higher (11.5-12.9h)", 1.00, "✅ Tier 2"
  elif h == 13.0:
    return "Baseline (13h)", 0.50, "✅ Baseline"
  elif 13.1 <= h <= 14.5:
    return "Lesser (13.1-14.5h)", 0.25, "⚠️ Tier 4"
  else:
    return "No Reward (>14.5h)", 0.00, "❌ No Reward"


def get_store_tier(h):
  if h < 9.0:
    return "Highest (<9h)", 1.25, "✅ Tier 1"
  elif 9.0 <= h <= 9.9:
    return "Higher (9-9.9h)", 1.00, "✅ Tier 2"
  elif h == 10.0:
    return "Baseline (10h)", 0.50, "✅ Baseline"
  elif 10.1 <= h <= 11.5:
    return "Lesser (10.1-11.5h)", 0.25, "⚠️ Tier 4"
  else:
    return "No Reward (>11.5h)", 0.00, "❌ No Reward"


prod_tier, prod_mult, prod_status = get_prod_tier(prod_actual_h)
qc_tier, qc_mult, qc_status = get_qc_tier(qc_actual_h)
store_tier, store_mult, store_status = get_store_tier(store_actual_h)

# ==========================================
# CALCULATIONS
# ==========================================
eff_rate = rate * 0.6

# Gainsharing pools (Quarterly)
prod_gain_q = (
    max(0.0, (150.0 - prod_actual_h) * units) * eff_rate * prod_mult * 3
    if prod_mult > 0
    else 0
)
if prod_actual_h == 150.0:
  prod_gain_q = (15.0 * units * eff_rate * 0.5) * 3

qc_gain_q = (
    max(0.0, (13.0 - qc_actual_h) * units) * eff_rate * qc_mult * 3
    if qc_mult > 0
    else 0
)
if qc_actual_h == 13.0:
  qc_gain_q = (3.0 * units * eff_rate * 0.5) * 3

store_gain_q = (
    max(0.0, (10.0 - store_actual_h) * units) * eff_rate * store_mult * 3
    if store_mult > 0
    else 0
)
if store_actual_h == 10.0:
  store_gain_q = (2.0 * units * eff_rate * 0.5) * 3

# Per worker quarterly bonuses
prod_gain_per_worker = prod_gain_q / prod_hc if prod_hc > 0 else 0
qc_gain_per_worker = qc_gain_q / qc_hc if qc_hc > 0 else 0
store_gain_per_worker = store_gain_q / store_hc if store_hc > 0 else 0

safety_q_per_worker = safety_monthly_amt * 3 if safety_achieved else 0.0
attendance_q_per_worker = (
    attendance_monthly_amt * 3 if attendance_achieved else 0.0
)

prod_total_worker = (
    prod_gain_per_worker + safety_q_per_worker + attendance_q_per_worker
)
qc_total_worker = (
    qc_gain_per_worker + safety_q_per_worker + attendance_q_per_worker
)
store_total_worker = (
    store_gain_per_worker + safety_q_per_worker + attendance_q_per_worker
)

total_quarterly_pool = prod_gain_q + qc_gain_q + store_gain_q + (
    (safety_q_per_worker + attendance_q_per_worker)
    * (prod_hc + qc_hc + store_hc)
)

annual_labour_savings = (
    max(
        0.0,
        (150.0 - prod_actual_h) * units
        + (13.0 - qc_actual_h) * units
        + (10.0 - store_actual_h) * units,
    )
    * rate
    * 0.4
) * 12

# ==========================================
# DASHBOARD DISPLAY (SPACIOUS 2-ROW METRICS)
# ==========================================
st.markdown("### 🌐 Plant-Wide Financial Summary")

# Row 1 of metrics
m1, m2 = st.columns(2)
m1.metric("Monthly Radiator Output", f"{units} Units")
m2.metric("Annual Labour Cost Savings", f"RM {annual_labour_savings:,.2f}")

# Row 2 of metrics
m3, m4 = st.columns(2)
m3.metric("Total Quarterly Worker Pool", f"RM {total_quarterly_pool:,.2f}")
m4.metric(
    "Plant Compliance Status",
    (
        "Safety ✅ | Attendance ✅"
        if (safety_achieved and attendance_achieved)
        else "Check Compliance Settings ⚠️"
    ),
)

st.markdown("---")

# ==========================================
# SECTION 2: SAFETY & ATTENDANCE SUMMARY CARD
# ==========================================
st.markdown("### 🛡️ Monthly Compliance & Fixed Rewards Breakdown")
col_s1, col_s2 = st.columns(2)
with col_s1:
  st.info(
      f"**Safety Bonus:** {'Achieved (RM ' + str(safety_monthly_amt) + '/mo per worker)' if safety_achieved else 'Not Achieved (RM 0.00)'}"
  )
with col_s2:
  st.info(
      f"**Attendance Bonus:** {'Achieved (RM ' + str(attendance_monthly_amt) + '/mo per worker)' if attendance_achieved else 'Not Achieved (RM 0.00)'}"
  )

st.markdown("---")

# ==========================================
# SECTION 3: DEPARTMENTAL DETAILED BREAKDOWN TABLE
# ==========================================
st.markdown("### 📊 Departmental Tier & Detailed Quarterly Payouts")

df = pd.DataFrame({
    "Department": [
        f"Production ({prod_hc} workers)",
        f"QC ({qc_hc} inspectors)",
        f"Store ({store_hc} handlers)",
    ],
    "Actual vs Target": [
        f"{prod_actual_h}h vs 150h",
        f"{qc_actual_h}h vs 13h",
        f"{store_actual_h}h vs 10h",
    ],
    "Tier": [prod_tier, qc_tier, store_tier],
    "Gainsharing": [
        f"RM {prod_gain_per_worker:,.2f}",
        f"RM {qc_gain_per_worker:,.2f}",
        f"RM {store_gain_per_worker:,.2f}",
    ],
    "Safety": [
        f"RM {safety_q_per_worker:,.2f}",
        f"RM {safety_q_per_worker:,.2f}",
        f"RM {safety_q_per_worker:,.2f}",
    ],
    "Attendance": [
        f"RM {attendance_q_per_worker:,.2f}",
        f"RM {attendance_q_per_worker:,.2f}",
        f"RM {attendance_q_per_worker:,.2f}",
    ],
    "Total / Worker": [
        f"RM {prod_total_worker:,.2f}",
        f"RM {qc_total_worker:,.2f}",
        f"RM {store_total_worker:,.2f}",
    ],
    "Status": [prod_status, qc_status, store_status],
})

st.dataframe(df, use_container_width=True, hide_index=True)
