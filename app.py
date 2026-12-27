"""Zippto Night Owl: night delivery decision dashboard.
Reads the aggregated tables produced by notebooks/01_cleaning.ipynb.
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl dashboard", layout="wide")

HERE = Path(__file__).parent


def load(name):
    for folder in (HERE / "outputs", HERE):
        path = folder / name
        if path.exists():
            return pd.read_csv(path)
    st.error(f"Missing data file: {name}")
    st.stop()


@st.cache_data
def get_data():
    return {
        "fact": load("dashboard_fact.csv"),
        "repeat": load("repeat_by_city_group.csv"),
        "exp_week": load("experiment_weekly.csv"),
        "exp_lift": load("experiment_lift_by_week.csv"),
        "breakeven": load("breakeven_by_city.csv"),
        "stores": load("breakeven_by_store.csv"),
        "answers": load("answer_table.csv"),
        "cleaning": load("cleaning_log.csv"),
    }


D = get_data()
fact = D["fact"]


def kpis(df):
    """Ratios are always computed from sums, never averaged."""
    orders = df["orders"].sum()
    gmv = df["gmv"].sum()
    return {
        "orders": orders,
        "net_gmv": gmv - df["refunded_gmv"].sum(),
        "aov": gmv / orders if orders else 0,
        "margin": df["margin"].sum() / orders if orders else 0,
        "on_time": df["on_time_orders"].sum() / orders if orders else 0,
        "refund": df["refunded_gmv"].sum() / gmv if gmv else 0,
    }


st.title("Zippto Night Owl: should night delivery continue?")
st.caption("Delivered orders since launch (28 Sep to 22 Nov 2026). Night = 00:00 to 04:00 IST. "
           "Margin is contribution margin per order after the night store cost.")

# ---------- Filters ----------
st.sidebar.header("Filters")
cities = st.sidebar.multiselect("City", sorted(fact["city"].unique()), default=sorted(fact["city"].unique()))
bands = st.sidebar.multiselect("Hour band", sorted(fact["hour_band"].unique()), default=sorted(fact["hour_band"].unique()))
weeks = st.sidebar.multiselect("Week starting", sorted(fact["week_start"].unique()), default=sorted(fact["week_start"].unique()))
groups = st.sidebar.multiselect("Experiment group", sorted(fact["experiment_group"].unique()),
                                default=sorted(fact["experiment_group"].unique()))
f = fact[fact["city"].isin(cities) & fact["hour_band"].isin(bands)
         & fact["week_start"].isin(weeks) & fact["experiment_group"].isin(groups)]
if f.empty:
    st.warning("No data for this filter combination.")
    st.stop()

# Repeat rate is customer level, so it follows city and experiment group only
rp = D["repeat"]
rp = rp[rp["city"].isin(cities) & rp["experiment_group"].isin(groups)]
repeat_rate = rp["night_repeaters"].sum() / rp["night_customers"].sum() if rp["night_customers"].sum() else 0

# ---------- KPI cards ----------
k = kpis(f)
c = st.columns(7)
c[0].metric("Orders", f"{k['orders']:,.0f}")
c[1].metric("Net GMV", f"₹{k['net_gmv']/1e6:,.2f}M")
c[2].metric("AOV", f"₹{k['aov']:,.2f}")
c[3].metric("Margin per order", f"₹{k['margin']:,.2f}")
c[4].metric("On-time %", f"{k['on_time']*100:.2f}%")
c[5].metric("Refund rate", f"{k['refund']*100:.2f}%")
c[6].metric("Night repeat rate", f"{repeat_rate*100:.2f}%")
st.caption("Night repeat rate is customer level (2+ night orders), so it follows the city and "
           "experiment group filters only, not hour band or week.")

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Night vs day", "Break-even", "Experiment", "Drill-down", "Answers and data quality"])

# ---------- Tab 1: night vs day ----------
with tab1:
    by_period = f.groupby("period").sum(numeric_only=True)
    t = pd.DataFrame({
        "Orders": by_period["orders"],
        "AOV": by_period["gmv"] / by_period["orders"],
        "Net revenue / order": by_period["net_revenue"] / by_period["orders"],
        "Rider cost / order": by_period["rider_cost"] / by_period["orders"],
        "Store cost / order": by_period["store_cost"] / by_period["orders"],
        "Margin / order": by_period["margin"] / by_period["orders"],
        "On-time %": by_period["on_time_orders"] / by_period["orders"] * 100,
        "Refund rate %": by_period["refunded_gmv"] / by_period["gmv"] * 100,
    }).round(2)
    st.subheader("Night vs day")
    st.dataframe(t, width="stretch")
    st.caption("Night promises 15 minutes and day promises 10, so on-time % is not like for like.")

    left, right = st.columns(2)
    g = f.groupby(["city", "period"]).sum(numeric_only=True).reset_index()
    g["Margin per order"] = g["margin"] / g["orders"]
    fig = px.bar(g, x="city", y="Margin per order", color="period", barmode="group",
                 title="Margin per order by city", color_discrete_map={"Night": "#3b4cc0", "Day": "#f2a33a"})
    left.plotly_chart(fig, width="stretch")

    h = f.groupby("hour_band").sum(numeric_only=True).reset_index()
    h["Margin per order"] = h["margin"] / h["orders"]
    fig = px.bar(h, x="hour_band", y="Margin per order", title="Margin per order by hour band")
    fig.update_xaxes(type="category")   # stop Plotly reading "00-04" as a date
    right.plotly_chart(fig, width="stretch")

    w = f.groupby(["week_start", "period"]).sum(numeric_only=True).reset_index()
    w["Margin per order"] = w["margin"] / w["orders"]
    fig = px.line(w, x="week_start", y="Margin per order", color="period", markers=True,
                  title="Weekly margin per order", color_discrete_map={"Night": "#3b4cc0", "Day": "#f2a33a"})
    fig.update_xaxes(type="category")   # show the exact week-start dates
    st.plotly_chart(fig, width="stretch")

# ---------- Tab 2: break-even ----------
with tab2:
    st.subheader("How many orders must a night store get to cover its cost?")
    be = D["breakeven"]
    st.dataframe(be, width="stretch")
    bc = be[be["city"] != "All cities"].melt(
        id_vars="city", value_vars=["break_even_orders_per_store_night", "actual_orders_per_store_night"],
        var_name="measure", value_name="orders per store-night")
    bc["measure"] = bc["measure"].map({"break_even_orders_per_store_night": "Break-even",
                                       "actual_orders_per_store_night": "Actual"})
    fig = px.bar(bc, x="city", y="orders per store-night", color="measure", barmode="group",
                 title="Actual vs break-even orders per store-night")
    st.plotly_chart(fig, width="stretch")
    stores = D["stores"]
    st.write(f"Night stores above break-even: **{int(stores['above_break_even'].sum())} of {len(stores)}**")
    fig = px.bar(stores.sort_values("actual_orders_per_store_night"), x="store_id",
                 y="actual_orders_per_store_night", color="city", title="Orders per night by store")
    st.plotly_chart(fig, width="stretch")
    st.caption("Break-even = ₹2,300 store cost per night / margin per night order before store cost.")

# ---------- Tab 3: experiment ----------
with tab3:
    st.subheader("Free delivery vs control (night orders)")
    ew = D["exp_week"]
    users = ew.groupby("experiment_group")["assigned_users"].first()
    night_orders = ew.groupby("experiment_group")["night_orders"].sum()
    per_user = night_orders / users
    lift = (per_user["free_delivery"] / per_user["control"] - 1) * 100

    nf = fact[fact["period"] == "Night"].copy()
    nf["margin_before_store"] = nf["margin"] + nf["store_cost"]
    mg = nf.groupby("experiment_group")["margin_before_store"].sum() / users

    a, b, c2 = st.columns(3)
    a.metric("Night orders per assigned user (control)", f"{per_user['control']:.4f}")
    b.metric("Night orders per assigned user (free delivery)", f"{per_user['free_delivery']:.4f}",
             f"{lift:+.2f}%")
    c2.metric("Margin before store cost per user", f"₹{mg['free_delivery']:.2f} vs ₹{mg['control']:.2f}",
              f"{mg['free_delivery'] - mg['control']:+.2f}", delta_color="inverse")
    st.caption("Overall lift 95% CI: 10.1% to 19.9% (bootstrap, from the notebook). "
               "Conversion did not change significantly. The extra orders came from higher frequency, "
               "and the free delivery fee reduces margin per order.")

    fig = px.line(D["exp_lift"], x="week_no", y="lift_%", markers=True,
                  title="Weekly lift in night orders per user (novelty check)")
    fig.add_hline(y=0, line_dash="dash")
    st.plotly_chart(fig, width="stretch")
    fig = px.line(D["exp_week"], x="week_no", y="night_orders_per_user", color="experiment_group", markers=True,
                  title="Night orders per assigned user by week")
    st.plotly_chart(fig, width="stretch")

# ---------- Tab 4: drill-down ----------
with tab4:
    st.subheader("Drill down: city, then hour band, then week")
    st.caption("Uses the filters on the left. Pick a city to see its hour bands, then pick an hour band to see its weeks.")

    def summarize(df, by):
        s = df.groupby(by).sum(numeric_only=True)
        out = pd.DataFrame({"orders": s["orders"], "AOV": s["gmv"] / s["orders"],
                            "margin per order": s["margin"] / s["orders"],
                            "on-time %": s["on_time_orders"] / s["orders"] * 100,
                            "refund rate %": s["refunded_gmv"] / s["gmv"] * 100}).round(2)
        return out.reset_index()

    st.markdown("**Level 1: by city and period**")
    st.dataframe(summarize(f, ["city", "period"]), width="stretch", hide_index=True)
    pick_city = st.selectbox("Level 2: choose a city", ["(all)"] + sorted(f["city"].unique()))
    f2 = f if pick_city == "(all)" else f[f["city"] == pick_city]
    st.markdown(f"**Level 2: hour bands in {pick_city}**")
    st.dataframe(summarize(f2, ["hour_band"]), width="stretch", hide_index=True)
    pick_band = st.selectbox("Level 3: choose an hour band", ["(all)"] + sorted(f2["hour_band"].unique()))
    f3 = f2 if pick_band == "(all)" else f2[f2["hour_band"] == pick_band]
    st.markdown(f"**Level 3: weeks for {pick_city}, {pick_band}**")
    st.dataframe(summarize(f3, ["week_start"]), width="stretch", hide_index=True)

# ---------- Tab 5: answers and data quality ----------
with tab5:
    st.subheader("Answers to the 12 questions")
    st.dataframe(D["answers"].sort_values("Q"), width="stretch", hide_index=True)
    st.subheader("Data cleaning log")
    st.dataframe(D["cleaning"], width="stretch", hide_index=True)