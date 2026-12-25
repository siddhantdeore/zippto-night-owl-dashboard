
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    page_icon="🌙",
    layout="wide"
)

st.title("🌙 ZIPTTO | NIGHT OWL ANALYTICS")
st.caption("Business Performance Dashboard | Since Launch")

# LOAD DATA
@st.cache_data
def load_data():
    df = pd.read_csv("dashboard_data.csv")

    df["order_date"] = pd.to_datetime(df["order_date"])
    df["is_night"] = (
        df["is_night"].astype(str).str.lower()
        .isin(["true", "1"])
    )

    return df

df = load_data()

# SIDEBAR FILTERS
st.sidebar.header("Dashboard Filters")

cities = sorted(df["city_clean"].dropna().unique())
selected_cities = st.sidebar.multiselect(
    "Select City", cities, default=cities
)

weeks = sorted(df["week"].dropna().unique())
selected_weeks = st.sidebar.multiselect(
    "Select Week", weeks, default=weeks
)

hours = sorted(df["hour_band"].dropna().unique())
selected_hours = st.sidebar.multiselect(
    "Select Hour Band", hours, default=hours
)

period = st.sidebar.selectbox(
    "Select Period", ["All", "Night", "Day"]
)

groups = sorted(df["experiment_group"].dropna().unique())
selected_groups = st.sidebar.multiselect(
    "Experiment Group", groups, default=groups
)

# APPLY FILTERS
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

# KPI CALCULATIONS
total_orders = filtered["order_count"].sum()
total_gmv = filtered["net_gmv_sum"].sum()
gross_gmv = filtered["gmv_sum"].sum()
total_cm = filtered["cm_sum"].sum()

aov = gross_gmv / total_orders if total_orders else 0
cm_per_order = total_cm / total_orders if total_orders else 0

night_orders = filtered.loc[
    filtered["is_night"], "order_count"
].sum()

night_share = (
    night_orders / total_orders * 100
    if total_orders else 0
)

# DISPLAY KPI CARDS
st.subheader("Business Overview")

c1, c2, c3, c4, c5 = st.columns(5)

c1.metric("Delivered Orders", f"{total_orders:,.0f}")
c2.metric("Net GMV", f"₹{total_gmv:,.0f}")
c3.metric("Average Order Value", f"₹{aov:,.2f}")
c4.metric("Night Order Share", f"{night_share:.2f}%")
c5.metric("CM per Order", f"₹{cm_per_order:,.2f}")

st.divider()

# NIGHT VS DAY
st.subheader("Night vs Day Performance")

period_summary = (
    filtered.groupby("day_type")
    .agg(
        orders=("order_count", "sum"),
        gmv=("net_gmv_sum", "sum"),
        gross_gmv=("gmv_sum", "sum"),
        cm=("cm_sum", "sum")
    )
    .reset_index()
)

period_summary["cm_per_order"] = (
    period_summary["cm"] / period_summary["orders"]
)

left, right = st.columns(2)

with left:
    fig = px.bar(
        period_summary,
        x="day_type",
        y="orders",
        color="day_type",
        title="Delivered Orders: Night vs Day"
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.bar(
        period_summary,
        x="day_type",
        y="cm_per_order",
        color="day_type",
        title="Contribution Margin per Order"
    )
    st.plotly_chart(fig, use_container_width=True)

# WEEKLY TREND
st.subheader("Weekly Order Trend")

filtered["night_order_count"] = (
    filtered["order_count"].where(filtered["is_night"], 0)
)

weekly = (
    filtered.groupby("week")
    .agg(
        total_orders=("order_count", "sum"),
        night_orders=("night_order_count", "sum")
    )
    .reset_index()
)

fig = px.line(
    weekly,
    x="week",
    y=["total_orders", "night_orders"],
    markers=True,
    title="Weekly Order Trend"
)

st.plotly_chart(fig, use_container_width=True)

# CITY PERFORMANCE
st.subheader("City-wise Business Performance")

city_summary = (
    filtered.groupby("city_clean")
    .agg(
        orders=("order_count", "sum"),
        net_gmv=("net_gmv_sum", "sum"),
        cm=("cm_sum", "sum")
    )
    .reset_index()
)

city_summary["cm_per_order"] = (
    city_summary["cm"] / city_summary["orders"]
)

left, right = st.columns(2)

with left:
    fig = px.bar(
        city_summary.sort_values(
            "net_gmv", ascending=False
        ),
        x="city_clean",
        y="net_gmv",
        title="Net GMV by City"
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.bar(
        city_summary.sort_values("cm_per_order"),
        x="city_clean",
        y="cm_per_order",
        title="Contribution Margin per Order by City"
    )
    st.plotly_chart(fig, use_container_width=True)

# HOURLY PERFORMANCE
st.subheader("Hourly Performance")

hourly = (
    filtered.groupby("hour")
    .agg(
        orders=("order_count", "sum"),
        cm=("cm_sum", "sum")
    )
    .reset_index()
)

hourly["cm_per_order"] = (
    hourly["cm"] / hourly["orders"]
)

left, right = st.columns(2)

with left:
    fig = px.bar(
        hourly,
        x="hour",
        y="orders",
        title="Orders by Hour"
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.line(
        hourly,
        x="hour",
        y="cm_per_order",
        markers=True,
        title="Contribution Margin by Hour"
    )
    st.plotly_chart(fig, use_container_width=True)

# EXPERIMENT COMPARISON
st.subheader("Free Delivery Experiment")

experiment = (
    filtered[
        filtered["experiment_group"].isin(
            ["free_delivery", "control"]
        )
    ]
    .groupby("experiment_group")
    .agg(
        orders=("order_count", "sum"),
        gmv=("gmv_sum", "sum"),
        cm=("cm_sum", "sum")
    )
    .reset_index()
)

if not experiment.empty:

    fig = px.bar(
        experiment,
        x="experiment_group",
        y=["orders", "gmv"],
        barmode="group",
        title="Free Delivery vs Control"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        experiment,
        use_container_width=True,
        hide_index=True
    )

# DATA TABLE
st.subheader("Filtered Dashboard Data")

st.dataframe(
    filtered,
    use_container_width=True,
    hide_index=True
)

# DOWNLOAD
st.download_button(
    "Download Filtered Data",
    data=filtered.to_csv(index=False),
    file_name="zippto_dashboard_data.csv",
    mime="text/csv"
)

st.caption(
    "Contribution margin includes allocated night-store costs. "
    "Net GMV includes linked refunds."
)
