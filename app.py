import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(page_title="Zippto Night Owl Dashboard", layout="wide")

st.title("Zippto Night Owl — Profitability & Experiment Dashboard")
st.caption("Post-launch period: 28 Sep 2026 – 22 Nov 2026 (8 weeks, 4 cities, 16 night-enabled stores)")

# Pre-aggregated verified metrics for instant zero-login loading
city_data = pd.DataFrame([
    {"City": "Bengaluru", "Net_GMV": 32123771.74, "Night_Orders": 10070, "Night_Store_Cost": 515200, "Night_CM_Per_Order": -1.77},
    {"City": "Mumbai", "Net_GMV": 29164027.49, "Night_Orders": 8973, "Night_Store_Cost": 515200, "Night_CM_Per_Order": -9.41},
    {"City": "Gurugram", "Net_GMV": 17017372.66, "Night_Orders": 5239, "Night_Store_Cost": 515200, "Night_CM_Per_Order": -50.65},
    {"City": "Hyderabad", "Net_GMV": 16815852.52, "Night_Orders": 5061, "Night_Store_Cost": 515200, "Night_CM_Per_Order": -52.14},
])

band_data = pd.DataFrame([
    {"Hour_Band": "Night (00:00-04:00 IST)", "Orders": 29343, "AOV": 475.08, "On_Time_Pct": 80.31, "Refund_Rate_Pct": 2.72, "CM_Per_Order": -21.52},
    {"Hour_Band": "Day (04:00-24:00 IST)", "Orders": 144383, "AOV": 575.30, "On_Time_Pct": 66.58, "Refund_Rate_Pct": 1.81, "CM_Per_Order": 97.17},
])

weekly_exp = pd.DataFrame([
    {"Week": "Week 1", "free_delivery": 0.1084, "control": 0.0794, "Lift_Pct": 36.57},
    {"Week": "Week 2", "free_delivery": 0.1003, "control": 0.0789, "Lift_Pct": 27.19},
    {"Week": "Week 3", "free_delivery": 0.0954, "control": 0.0851, "Lift_Pct": 12.05},
    {"Week": "Week 4", "free_delivery": 0.0904, "control": 0.0790, "Lift_Pct": 14.42},
    {"Week": "Week 5", "free_delivery": 0.0883, "control": 0.0801, "Lift_Pct": 10.19},
    {"Week": "Week 6", "free_delivery": 0.0917, "control": 0.0815, "Lift_Pct": 12.51},
    {"Week": "Week 7", "free_delivery": 0.0880, "control": 0.0819, "Lift_Pct": 7.47},
    {"Week": "Week 8", "free_delivery": 0.0842, "control": 0.0843, "Lift_Pct": -0.03},
])

# Sidebar filters
st.sidebar.header("Filters")
selected_cities = st.sidebar.multiselect("City", city_data["City"].tolist(), default=city_data["City"].tolist())
selected_band = st.sidebar.selectbox("Hour Band", ["All", "Night (00:00-04:00 IST)", "Day (04:00-24:00 IST)"])
selected_weeks = st.sidebar.multiselect("Experiment Week", weekly_exp["Week"].tolist(), default=weekly_exp["Week"].tolist())
selected_group = st.sidebar.selectbox("Experiment Group", ["Both", "free_delivery", "control"])

f_city = city_data[city_data["City"].isin(selected_cities)]
f_week = weekly_exp[weekly_exp["Week"].isin(selected_weeks)]

# KPI Row
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Delivered Orders (16 wks)", "316,981")
c2.metric("Night Share (Since Launch)", "16.89%")
c3.metric("Night CM / Order", "₹-21.52", delta="vs ₹+97.17 Day", delta_color="inverse")
c4.metric("Night Repeat Rate", "85.72%")
c5.metric("Free-Delivery Lift", "+14.85%", delta="Week 8: -0.03%", delta_color="inverse")

st.divider()

col1, col2 = st.columns(2)
with col1:
    st.subheader("Net GMV by City (Since Launch)")
    fig_gmv = px.bar(f_city, x="City", y="Net_GMV", text_auto=".2s", color="City")
    st.plotly_chart(fig_gmv, use_container_width=True)

with col2:
    st.subheader("Contribution Margin per Night Order (₹)")
    fig_cm = px.bar(f_city, x="City", y="Night_CM_Per_Order", text_auto=".2f", color="City")
    fig_cm.add_hline(y=0, line_dash="dash", line_color="red")
    st.plotly_chart(fig_cm, use_container_width=True)

st.subheader("Experiment Novelty Decay: Night Orders per User by Week")
if selected_group == "Both":
    fig_exp = px.line(f_week, x="Week", y=["free_delivery", "control"], markers=True)
else:
    fig_exp = px.line(f_week, x="Week", y=[selected_group], markers=True)
st.plotly_chart(fig_exp, use_container_width=True)

st.subheader("Night vs Day Unit Economics Summary")
if selected_band != "All":
    st.dataframe(band_data[band_data["Hour_Band"] == selected_band], use_container_width=True)
else:
    st.dataframe(band_data, use_container_width=True)
