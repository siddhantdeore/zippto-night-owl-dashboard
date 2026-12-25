
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    page_icon="🌙",
    layout="wide"
)

st.title("🌙 ZIPTTO | NIGHT OWL ANALYTICS")
st.caption("Business performance dashboard | Since launch")

@st.cache_data
def load_data():
    path = Path(__file__).parent / "dashboard_data.csv"
    df = pd.read_csv(path, parse_dates=["order_date"])

    df["week"] = pd.to_numeric(df["week"], errors="coerce")
    df["hour"] = pd.to_numeric(df["hour"], errors="coerce")
    df["is_night"] = (
        df["is_night"].astype(str).str.lower().isin(["true", "1"])
    )
    return df

df = load_data()

# ---------------- SIDEBAR FILTERS ----------------

st.sidebar.header("Dashboard Filters")

cities = sorted(df["city_clean"].dropna().unique())
selected_cities = st.sidebar.multiselect(
    "Select city",
    cities,
    default=cities
)

weeks = sorted(df["week"].dropna().unique())
selected_weeks = st.sidebar.multiselect(
    "Select week",
    weeks,
    default=weeks
)

hour_bands = sorted(df["hour_band"].dropna().unique())
selected_hours = st.sidebar.multiselect(
    "Select hour band",
    hour_bands,
    default=hour_bands
)

period = st.sidebar.selectbox(
    "Select period",
    ["All", "Night", "Day"]
)

groups = sorted(df["experiment_group"].dropna().unique())
selected_groups = st.sidebar.multiselect(
    "Experiment group",
    groups,
    default=groups
)

# ---------------- APPLY FILTERS ----------------

filtered = df[
    df["city_clean"].isin(selected_cities)
    & df["week"].isin(selected_weeks)
    & df["hour_band"].isin(selected_hours)
    & df["experiment_group"].isin(selected_groups)
].copy()

if period == "Night":
    filtered = filtered[filtered["is_night"]]
elif period == "Day":
    filtered = filtered[~filtered["is_night"]]

if filtered.empty:
    st.warning("No records match the selected filters.")
    st.stop()

# ---------------- KPI CALCULATIONS ----------------

total_orders = filtered["order_id"].nunique()
total_gmv = filtered["net_gmv"].sum()
aov = filtered["gmv"].mean()
night_share = filtered["is_night"].mean() * 100
cm_total = filtered["cm_after_store_allocated_source"].sum()
cm_per_order = cm_total / total_orders if total_orders else 0

c1, c2, c3, c4, c5 = st.columns(5)

c1.metric("Delivered orders", f"{total_orders:,.0f}")
c2.metric("Net GMV", f"₹{total_gmv:,.0f}")
c3.metric("AOV", f"₹{aov:,.2f}")
c4.metric("Night order share", f"{night_share:.2f}%")
c5.metric("CM per order", f"₹{cm_per_order:,.2f}")

st.divider()

# ---------------- NIGHT VS DAY ----------------

st.subheader("Night vs Day Performance")

period_summary = (
    filtered.groupby("day_type")
    .agg(
        orders=("order_id", "nunique"),
        gmv=("net_gmv", "sum"),
        aov=("gmv", "mean"),
        contribution_margin=(
            "cm_after_store_allocated_source", "sum"
        )
    )
    .reset_index()
)

period_summary["cm_per_order"] = (
    period_summary["contribution_margin"]
    / period_summary["orders"]
)

left, right = st.columns(2)

with left:
    fig = px.bar(
        period_summary,
        x="day_type",
        y="orders",
        color="day_type",
        title="Delivered orders: Night vs Day"
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.bar(
        period_summary,
        x="day_type",
        y="cm_per_order",
        color="day_type",
        title="Contribution margin per order"
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------------- WEEKLY TREND ----------------

st.subheader("Weekly Order Trend")

weekly = (
    filtered.groupby("week")
    .agg(
        total_orders=("order_id", "nunique"),
        night_orders=("is_night", "sum")
    )
    .reset_index()
)

fig = px.line(
    weekly,
    x="week",
    y=["total_orders", "night_orders"],
    markers=True,
    title="Weekly delivered and night orders"
)
st.plotly_chart(fig, use_container_width=True)

# ---------------- CITY ECONOMICS ----------------

st.subheader("City-wise Business Performance")

city_summary = (
    filtered.groupby("city_clean")
    .agg(
        orders=("order_id", "nunique"),
        net_gmv=("net_gmv", "sum"),
        contribution_margin=(
            "cm_after_store_allocated_source", "sum"
        )
    )
    .reset_index()
)

city_summary["cm_per_order"] = (
    city_summary["contribution_margin"]
    / city_summary["orders"]
)

left, right = st.columns(2)

with left:
    fig = px.bar(
        city_summary.sort_values("net_gmv", ascending=False),
        x="city_clean",
        y="net_gmv",
        title="Net GMV by city"
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.bar(
        city_summary.sort_values("cm_per_order"),
        x="city_clean",
        y="cm_per_order",
        title="Contribution margin per order by city"
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------------- HOURLY PERFORMANCE ----------------

st.subheader("Hourly Performance")

hourly = (
    filtered.groupby("hour")
    .agg(
        orders=("order_id", "nunique"),
        cm_per_order=(
            "cm_after_store_allocated_source", "mean"
        )
    )
    .reset_index()
)

left, right = st.columns(2)

with left:
    fig = px.bar(
        hourly,
        x="hour",
        y="orders",
        title="Orders by hour"
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.line(
        hourly,
        x="hour",
        y="cm_per_order",
        markers=True,
        title="Contribution margin per order by hour"
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------------- EXPERIMENT COMPARISON ----------------

st.subheader("Free Delivery Experiment")

experiment = (
    filtered[
        filtered["experiment_group"].isin(
            ["free_delivery", "control"]
        )
    ]
    .groupby("experiment_group")
    .agg(
        orders=("order_id", "nunique"),
        night_orders=("is_night", "sum"),
        gmv=("gmv", "sum"),
        cm=("cm_after_store_allocated_source", "sum")
    )
    .reset_index()
)

if not experiment.empty:
    fig = px.bar(
        experiment,
        x="experiment_group",
        y=["orders", "night_orders"],
        barmode="group",
        title="Experiment group order comparison"
    )
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(experiment, use_container_width=True)

# ---------------- DATA TABLE ----------------

st.subheader("Filtered Order Data")
st.caption(f"{len(filtered):,} rows after applying filters.")

st.dataframe(
    filtered,
    use_container_width=True,
    hide_index=True
)

# Download filtered results.
st.download_button(
    "Download filtered data as CSV",
    data=filtered.to_csv(index=False).encode("utf-8"),
    file_name="zippto_filtered_dashboard_data.csv",
    mime="text/csv"
)

st.caption(
    "CM uses the notebook's source-defined contribution-margin "
    "formula after allocated store costs. Net GMV includes linked refunds."
)
