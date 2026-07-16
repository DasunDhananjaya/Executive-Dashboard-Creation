"""
Recruitment Executive Dashboard
--------------------------------
Built for: Gamage Recruiters (Pvt) Ltd - Data Science Internship Task
Deliverable 1 of 2: Executive Dashboard

Run with:  streamlit run executive_dashboard.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from datetime import datetime, timedelta
import random
import io

# =========================================================
# 1. PAGE CONFIGURATION (mobile-friendly wide layout)
# =========================================================
st.set_page_config(
    page_title="Recruitment Executive Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========================================================
# 2. SAMPLE DATA GENERATION (cached = auto-refresh friendly)
#    ttl=3600 means data auto-refreshes every 1 hour.
#    Replace this function later with a real database /
#    Google Sheet / API call - rest of the dashboard will
#    keep working without any other changes.
# =========================================================
@st.cache_data(ttl=3600)
def generate_sample_data(num_records=150):
    random.seed(42)
    np.random.seed(42)

    positions = ["Software Engineer", "Data Analyst", "HR Executive",
                 "Sales Manager", "Accountant", "Marketing Executive"]
    sources = ["LinkedIn", "Job Portal", "Referral", "Company Website", "Agency"]
    stages = ["Applied", "Screened", "Interviewed", "Offered", "Hired", "Rejected"]
    clients = ["Client A", "Client B", "Client C", "Client D", "Client E"]

    data = []
    start_date = datetime(2026, 1, 1)

    for i in range(num_records):
        applied_date = start_date + timedelta(days=random.randint(0, 190))
        stage = random.choices(stages, weights=[15, 20, 25, 15, 15, 10])[0]
        time_to_hire = random.randint(15, 60) if stage == "Hired" else None
        cost_per_hire = random.randint(15000, 60000) if stage == "Hired" else None

        data.append({
            "candidate_id": f"CAND{1000 + i}",
            "position": random.choice(positions),
            "client": random.choice(clients),
            "source": random.choice(sources),
            "applied_date": applied_date,
            "stage": stage,
            "time_to_hire_days": time_to_hire,
            "cost_per_hire_lkr": cost_per_hire
        })

    return pd.DataFrame(data)


df_all = generate_sample_data()

# =========================================================
# 3. SIDEBAR FILTERS (drives drill-down across all tabs)
# =========================================================
st.sidebar.header("🔍 Filters")

positions_sel = st.sidebar.multiselect(
    "Position", options=sorted(df_all["position"].unique()), default=None
)
clients_sel = st.sidebar.multiselect(
    "Client", options=sorted(df_all["client"].unique()), default=None
)
date_range = st.sidebar.date_input(
    "Applied Date Range",
    value=(df_all["applied_date"].min(), df_all["applied_date"].max())
)

if st.sidebar.button("🔄 Refresh Data Now"):
    st.cache_data.clear()
    st.rerun()

st.sidebar.caption(f"Last refreshed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Apply filters
df = df_all.copy()
if positions_sel:
    df = df[df["position"].isin(positions_sel)]
if clients_sel:
    df = df[df["client"].isin(clients_sel)]
if len(date_range) == 2:
    start, end = date_range
    df = df[(df["applied_date"] >= pd.to_datetime(start)) &
            (df["applied_date"] <= pd.to_datetime(end))]

# =========================================================
# 4. HEADER + KPI SUMMARY CARDS (high-level, executive view)
# =========================================================
st.title("📊 Recruitment Executive Dashboard")
st.caption("Gamage Recruiters (Pvt) Ltd | Leadership Overview")

total_candidates = len(df)
total_hired = len(df[df["stage"] == "Hired"])
active_pipeline = len(df[~df["stage"].isin(["Hired", "Rejected"])])
avg_time_to_hire = df["time_to_hire_days"].mean()
offered_count = len(df[df["stage"].isin(["Offered", "Hired"])])
acceptance_rate = (total_hired / offered_count * 100) if offered_count > 0 else 0
avg_cost_per_hire = df["cost_per_hire_lkr"].mean()

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Active Pipeline", active_pipeline)
col2.metric("Total Hired", total_hired)
col3.metric("Avg Time-to-Hire", f"{avg_time_to_hire:.0f} days" if pd.notna(avg_time_to_hire) else "N/A")
col4.metric("Offer Acceptance", f"{acceptance_rate:.1f}%")
col5.metric("Avg Cost/Hire", f"Rs.{avg_cost_per_hire:,.0f}" if pd.notna(avg_cost_per_hire) else "N/A")

st.divider()

# =========================================================
# 5. DRILL-DOWN TABS (click to see detailed analysis)
# =========================================================
tab1, tab2, tab3, tab4 = st.tabs(
    ["📈 Pipeline Overview", "🌐 Source Analysis", "⏱️ Time-to-Hire Trend", "🏢 Client Breakdown"]
)

# ---- TAB 1: Pipeline funnel + stage detail table ----
with tab1:
    st.subheader("Candidate Pipeline (Funnel)")
    stage_order = ["Applied", "Screened", "Interviewed", "Offered", "Hired"]
    funnel_df = df[df["stage"].isin(stage_order)]["stage"].value_counts().reindex(stage_order).reset_index()
    funnel_df.columns = ["stage", "count"]

    fig_funnel = px.funnel(funnel_df, x="count", y="stage",
                            title="Candidates by Stage")
    st.plotly_chart(fig_funnel, use_container_width=True)

    with st.expander("🔎 Drill-down: See candidates by stage"):
        selected_stage = st.selectbox("Select a stage", df["stage"].unique())
        st.dataframe(
            df[df["stage"] == selected_stage][
                ["candidate_id", "position", "client", "source", "applied_date"]
            ],
            use_container_width=True
        )

# ---- TAB 2: Source effectiveness ----
with tab2:
    st.subheader("Candidates by Source")
    source_df = df["source"].value_counts().reset_index()
    source_df.columns = ["source", "count"]
    fig_source = px.bar(source_df, x="source", y="count", color="source",
                         title="Candidate Volume by Source")
    st.plotly_chart(fig_source, use_container_width=True)

    st.subheader("Hire Rate by Source")
    hire_by_source = df.groupby("source")["stage"].apply(
        lambda s: (s == "Hired").sum() / len(s) * 100
    ).reset_index(name="hire_rate_%")
    st.dataframe(hire_by_source, use_container_width=True)

# ---- TAB 3: Time-to-hire trend over time ----
with tab3:
    st.subheader("Time-to-Hire Trend")
    hired_df = df[df["stage"] == "Hired"].copy()
    if not hired_df.empty:
        hired_df["month"] = hired_df["applied_date"].dt.to_period("M").astype(str)
        trend = hired_df.groupby("month")["time_to_hire_days"].mean().reset_index()
        fig_trend = px.line(trend, x="month", y="time_to_hire_days", markers=True,
                             title="Average Time-to-Hire by Month")
        st.plotly_chart(fig_trend, use_container_width=True)
    else:
        st.info("No hired candidates in the selected filter range.")

    with st.expander("🔎 Drill-down: Slowest hires (candidates)"):
        st.dataframe(
            hired_df.sort_values("time_to_hire_days", ascending=False)[
                ["candidate_id", "position", "client", "time_to_hire_days"]
            ].head(10),
            use_container_width=True
        )

# ---- TAB 4: Client breakdown ----
with tab4:
    st.subheader("Positions by Client")
    client_df = df.groupby("client").agg(
        total_candidates=("candidate_id", "count"),
        hired=("stage", lambda s: (s == "Hired").sum())
    ).reset_index()
    client_df["fill_rate_%"] = (client_df["hired"] / client_df["total_candidates"] * 100).round(1)

    fig_client = px.bar(client_df, x="client", y="total_candidates",
                         title="Total Candidates per Client")
    st.plotly_chart(fig_client, use_container_width=True)
    st.dataframe(client_df, use_container_width=True)

st.divider()

# =========================================================
# 6. AUTOMATED REPORTING - DOWNLOAD EXCEL SNAPSHOT
#    (Deliverable 2 pairs with automated_report_scheduler.py)
# =========================================================
st.subheader("📤 Export Current View")


def to_excel(dataframe: pd.DataFrame) -> bytes:
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        dataframe.to_excel(writer, index=False, sheet_name="Recruitment Data")
    return output.getvalue()


st.download_button(
    label="⬇️ Download Filtered Data as Excel",
    data=to_excel(df),
    file_name=f"recruitment_report_{datetime.now().strftime('%Y%m%d')}.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

st.caption(
    "Note: This dashboard's data auto-refreshes every hour (cache TTL), "
    "or instantly via the 'Refresh Data Now' button in the sidebar. "
    "For scheduled email/file reports, see automated_report_scheduler.py"
)
