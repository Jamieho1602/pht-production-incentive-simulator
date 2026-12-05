from math import cos, log, pi, sqrt
from decimal import Decimal, ROUND_HALF_UP

import streamlit as st


TEAMS = {
    "Production": {
        "salary": 2050, "limits": [145, 150, 155, 158, 160],
        "quality": ["Rework hours per converted unit"],
        "quality_limits": [0.10, 0.20, 0.30, 0.40],
        "history": [(164.37, [0.396]), (152.84, [0.876]),
                    (148.82, [0.161]), (149.12, [0.222])],
    },
    "QC": {
        "salary": 2050, "limits": [11.9, 12.4, 12.9, 13.4, 13.9],
        "quality": ["IQC escape rate (%)", "OQC escape rate (%)"],
        "quality_limits": [0.50, 1.00, 1.50, 2.00],
        "history": [(12.19, [0, 0]), (11.39, [0, 0.57]),
                    (13.20, [0, 4.09]), (13.96, [1.10, 0])],
    },
    "Store": {
        "salary": 2050, "limits": [9, 9.5, 10, 10.5, 11],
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


MODEL = {'prod': {'a': 8597.051,
          'b': 80.872,
          'res': [-152.2,
                  1442.8,
                  307.1,
                  2781.7,
                  -3078.6,
                  -736,
                  -573.1,
                  -943.3,
                  -1442.8,
                  2482,
                  847.5,
                  -935.1],
          'rwpu': [0.042,
                   0.411,
                   0.761,
                   0.136,
                   2.718,
                   0.047,
                   0.113,
                   0.067,
                   0.288,
                   0.14,
                   0.033,
                   0.476]},
 'qc': {'a': -227.487,
        'b': 14.668,
        'iqcE': [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
        'iqcL': [31, 53, 39, 45, 43, 59, 41, 20, 28, 32, 26, 33],
        'oqcE': [0, 0, 0, 0, 0, 1, 4, 1, 2, 0, 0, 0],
        'oqcS': [59, 51, 51, 54, 53, 69, 59, 60, 52, 56, 68, 65],
        'res': [-240.7, 74.1, 35, -15.5, -225.7, -204.9, -18.1, 168.8, 38.1, 238.9, 22.6, 127.4]},
 'store': {'hours': [1158.25, 982.04, 1043.5, 1088.32, 1124.67, 1494.4]}}
HEADCOUNTS = {"Production": 52, "QC": 6, "Store": 5}
POOLS = [0.25, 0.35] + [step / 4 for step in range(2, 17)]
TIERS = {0: ("Missed", "○"), 70: ("Bronze", "🥉"), 80: ("Bronze", "🥉"),
         90: ("Bronze", "🥉"), 100: ("Silver", "🥈"), 110: ("Gold", "🥇")}


def total_payout(team, salary, pool, hours, quality, safety=50, attendance=3):
    awards, productivity, quality_awards, _, _ = payout(
        team, salary, pool, hours, quality, safety, attendance
    )
    return awards + productivity + sum(quality_awards)


def replay_team(team, pools):
    config = TEAMS[team]
    return [
        total_payout(team, config["salary"], pool, hours, quality)
        for pool, (hours, quality) in zip(pools, config["history"])
    ]


def random_stream(seed=7):
    # Match the seeded random stream in the original advanced simulator.
    mask = 0xFFFFFFFF
    while True:
        seed = (seed + 0x6D2B79F5) & mask
        value = ((seed ^ (seed >> 15)) * (seed | 1)) & mask
        value ^= (value + (((value ^ (value >> 7)) * (value | 61)) & mask)) & mask
        yield (value ^ (value >> 14)) / 4294967296


def forecast_team(team, pools, volume, runs=3000):
    draw = random_stream().__next__
    salary = TEAMS[team]["salary"]
    model = MODEL[{"Production": "prod", "QC": "qc", "Store": "store"}[team]]
    total = Decimal(0)
    for _ in range(runs):
        for pool in pools:
            units = hours = rework = 0
            iqc_escapes = iqc_lots = oqc_escapes = oqc_shipments = 0
            for _ in range(3):
                noise = sqrt(-2 * log(1 - draw())) * cos(2 * pi * draw())
                output = max(40, volume + 17 * noise)
                units += output
                if team == "Store":
                    hours += model["hours"][int(draw() * len(model["hours"]))]
                    continue
                estimate = model["a"] + model["b"] * output + model["res"][int(draw() * 12)]
                if team == "Production":
                    hours += estimate
                    rework += model["rwpu"][int(draw() * 12)] * output
                else:
                    hours += max(200, estimate)
                    incoming, outgoing = int(draw() * 12), int(draw() * 12)
                    iqc_escapes += model["iqcE"][incoming]
                    iqc_lots += model["iqcL"][incoming]
                    oqc_escapes += model["oqcE"][outgoing]
                    oqc_shipments += model["oqcS"][outgoing]
            quality = []
            if team == "Production":
                quality = [rework / units]
            elif team == "QC":
                quality = [iqc_escapes / iqc_lots * 100, oqc_escapes / oqc_shipments * 100]
            total += total_payout(team, salary, pool, hours / units, quality)
    return total / runs


def gauge(tier, hours):
    angle = {0: -67.5, 70: -37.5, 80: -22.5, 90: -7.5, 100: 22.5, 110: 67.5}[tier]
    medal, icon = TIERS[tier]
    return f"""
<div style="text-align:center;color:#172234">
  <div style="position:relative;width:min(100%,270px);aspect-ratio:2;margin:12px auto 0;overflow:hidden">
    <div style="position:absolute;width:100%;aspect-ratio:1;border-radius:50%;
      background:conic-gradient(#13bde9 0deg 44deg,white 44deg 46deg,#ffd025 46deg 90deg,
      transparent 90deg 270deg,#d50057 270deg 314deg,white 314deg 316deg,#ff9418 316deg 359deg,white 359deg);
      mask:radial-gradient(circle closest-side,transparent 0 73%,black 74%);"></div>
    <div style="position:absolute;bottom:0;left:calc(50% - 3px);width:6px;height:82%;background:#134dcc;
      border-radius:6px;transform-origin:bottom center;transform:rotate({angle}deg);"></div>
  </div>
  <div style="font-size:1.6rem;font-weight:750">{hours:.2f} hrs/unit</div>
  <div style="font-weight:650">{icon} {medal} · {tier}% productivity payout</div>
</div>
"""


def pool_picker(label, key):
    return st.selectbox(label, POOLS, index=1, format_func=lambda value: f"{value:.2f} months", key=key)


def payout_metric(label, amount, salary):
    st.metric(label, money(amount))
    st.caption(f"{amount / salary:.2f} months of basic pay")


st.set_page_config(page_title="PHT Incentive Simulator", layout="wide")
st.title("PHT Incentive Simulator")
view = st.radio("View", ["Worker Simulator", "Management View"], horizontal=True,
                label_visibility="collapsed")

if view == "Worker Simulator":
    left, right = st.columns([1, 1.2])
    with left:
        st.subheader("Scenario inputs")
        st.caption("Scenario estimate. Individual eligibility, proration and forfeiture are excluded.")
        team = st.radio("Department", list(TEAMS), horizontal=True,
                        format_func=lambda name: {"Production": "🏭 Production",
                                                  "QC": "📋 QC", "Store": "📦 Store"}[name])
        config = TEAMS[team]
        workers = st.number_input("Number of workers", min_value=1, value=1, step=1,
                                  help="The same inputs apply to every worker entered.")
        salary = st.number_input("Monthly basic pay per worker (RM)", min_value=1,
                                 value=config["salary"], step=10, key=f"salary-{team}")
        if team == "Production":
            st.caption("Aiman’s example uses the RM 2,050 average basic pay across all 63 workers.")
        hours = st.number_input("Total hours per converted unit (including OT and subcontractor hours)", min_value=0.0,
                                value=float(config["limits"][1]), step=0.1,
                                format="%.2f", key=f"hours-{team}")
        quality = []
        if team != "Store" or st.checkbox("Include estimated Store accuracy"):
            for label in config["quality"]:
                quality.append(st.number_input(
                    label, min_value=0.0, max_value=100.0 if team != "Production" else None,
                    value=config["quality_limits"][0], step=0.01, format="%.2f"
                ))
        pool = pool_picker("Incentive pool per quarter", "worker-pool")
        with st.expander("Safety and attendance"):
            safety = st.selectbox("Monthly safety reward (RM)", [50, 40, 30, 20, 0])
            attendance = st.selectbox("Eligible months for attendance reward", [3, 2, 1, 0])
    awards, productivity, quality_awards, tier, _ = payout(
        team, salary, pool, hours, quality, safety, attendance
    )
    quarterly = awards + productivity + sum(quality_awards)
    with right:
        st.subheader("Productivity result")
        st.markdown(gauge(tier, hours), unsafe_allow_html=True)
        st.caption("🔴 Missed 0%　🟠 Bronze 70–90%　🔵 Silver 100%　🟡 Gold 110%")
        if tier < 110:
            next_limit = next(limit for limit in reversed(config["limits"]) if limit < hours)
            st.info(f"Reach {next_limit:g} hours per unit or less for the next productivity tier.")
        else:
            st.success("You’ve reached the highest productivity tier.")
        st.markdown("**Estimated payout per worker**")
        monthly, quarter, annual = st.columns(3)
        with monthly:
            payout_metric("Monthly safety & attendance (average)", awards / 3, salary)
        with quarter:
            payout_metric("Quarterly payout", quarterly, salary)
        with annual:
            payout_metric("Full-year estimate", quarterly * 4, salary)
        st.caption("The full-year estimate repeats this quarter’s inputs four times.")
        st.metric(f"Total quarterly payout · {workers} workers", money(quarterly * workers))
        with st.expander("Quarterly payout breakdown per worker"):
            st.table([
                {"Component": label, "Payout": money(amount)}
                for label, amount in [
                    ("Safety & attendance", awards),
                    ("Productivity", productivity),
                    ("Quality", sum(quality_awards)),
                ]
            ])
        if team == "Store" and not quality:
            st.caption("Store accuracy is excluded from this scenario.")
    with st.expander("FY2026 replay per worker"):
        historical = replay_team(team, (0.35,) * 4)
        st.metric("FY2026 total per worker", money(sum(historical)))
        st.table([{"Quarter": quarter, "Payout": money(amount)}
                  for quarter, amount in zip(QUARTERS, historical)])
        st.caption("Uses historical results and the RM 2,050 average basic pay, with a 0.35-month "
                   "pool each quarter and full safety and attendance. Store accuracy is excluded.")
else:
    st.subheader("Management View")
    st.caption("Scenario estimates use RM 2,050 monthly basic pay per worker.")
    st.caption("Compare the same programme settings across FY2026 historical results and FY2027 simulations.")
    first, last, output = st.columns(3)
    with first:
        regular = pool_picker("Q1–Q3 pool per quarter", "regular-pool")
    with last:
        q4 = pool_picker("Q4 pool", "q4-pool")
        if q4 > 3.5:
            st.caption("Above the proposed Q4 cap of 3.50 months.")
    with output:
        volume = st.number_input("Forecast converted units per month", min_value=1, value=118)
    headcounts = {}
    for team, column in zip(TEAMS, st.columns(3)):
        with column:
            headcounts[team] = st.number_input(f"{team} workers", min_value=0,
                                               value=HEADCOUNTS[team], step=1)
    pools = (regular, regular, regular, q4)
    forecast = st.cache_data(forecast_team)
    replay_cost = forecast_cost = 0
    breakdown = []
    for team, count in headcounts.items():
        historical = sum(replay_team(team, pools))
        projected = forecast(team, pools, volume)
        replay_cost += historical * count
        forecast_cost += projected * count
        breakdown.append({
            "Team": team, "Workers": count, "FY2026 per worker": money(historical),
            "FY2027 per worker": money(projected), "FY2026 team cost": money(historical * count),
            "FY2027 team cost": money(projected * count),
        })
    st.markdown(f"**Total headcount: {sum(headcounts.values())} workers**")
    past, future = st.columns(2)
    past.metric("FY2026 historical replay", money(replay_cost))
    future.metric("FY2027 forecast", money(forecast_cost))
    st.table(breakdown)
    st.caption("The FY2027 forecast averages payouts across 3,000 simulated scenarios. "
               "Each scenario uses the same headcount and average basic pay in all four quarters. "
               "Figures show incentive payouts before employer contributions such as EPF and SOCSO.")
    st.caption("Assumes full safety and attendance rewards. Store accuracy is excluded.")
