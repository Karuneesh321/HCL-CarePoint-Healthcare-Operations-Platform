from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import text

from src.database.connection import engine, test_connection

st.set_page_config(
    page_title="CarePoint | Healthcare Operations Intelligence",
    page_icon="🏥",
    layout="wide",
)

st.title("🏥 CarePoint")
st.subheader("Healthcare Operations & Patient Journey Intelligence")
st.caption("Unified operational insights across patient flow, departments, laboratory, pharmacy and billing.")

st.markdown("""
<style>
[data-testid="stMetric"] {
    background-color: #f1f5f9;
    border: 1px solid #dbe3ed;
    padding: 18px;
    border-radius: 12px;
}

[data-testid="stMetricLabel"] {
    color: #475569 !important;
    font-weight: 600 !important;
}

[data-testid="stMetricValue"] {
    color: #0f172a !important;
    font-weight: 700 !important;
}

[data-testid="stMetricDelta"] {
    color: #334155 !important;
}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}
</style>
""", unsafe_allow_html=True)

@st.cache_data(ttl=60, show_spinner=False)
def query_df(sql: str) -> pd.DataFrame:
    return pd.read_sql_query(text(sql), engine)


def scalar(sql: str, column: str):
    df = query_df(sql)
    if df.empty or pd.isna(df.iloc[0][column]):
        return 0
    return df.iloc[0][column]


def money(value):
    return f"₹{float(value or 0):,.2f}"


# Database connection
try:
    info = test_connection()
    st.sidebar.success(f"MySQL connected · {info['mysql_version']}")
    st.sidebar.caption(f"Database: {info['database']}")
except Exception as exc:
    st.error("Cannot connect to MySQL. Check that MySQL is running and your local .env settings are correct.")
    with st.expander("Connection details"):
        st.exception(exc)
    st.stop()

st.sidebar.header("Controls")
if st.sidebar.button("↻ Refresh dashboard", use_container_width=True):
    st.cache_data.clear()
    st.rerun()
st.sidebar.caption("Data cache: 60 seconds")


# Executive KPIs
try:
    patients = scalar("SELECT COUNT(*) AS value FROM patient", "value")
    appointments = scalar("SELECT COUNT(*) AS value FROM appointment", "value")
    visits = scalar("SELECT COUNT(*) AS value FROM visit WHERE visit_status='COMPLETED'", "value")
    pending_labs = scalar(
        "SELECT COUNT(*) AS value FROM lab_order WHERE result_ready_at IS NULL OR lab_status='PENDING'",
        "value",
    )
    revenue = scalar(
        "SELECT COALESCE(SUM(amount),0) AS value FROM payment WHERE payment_status='SUCCESS'",
        "value",
    )
    outstanding = query_df("""
        SELECT COUNT(*) AS bill_count, COALESCE(SUM(balance),0) AS amount
        FROM (
            SELECT b.bill_key,
                   GREATEST(b.net_amount - COALESCE(SUM(
                       CASE WHEN p.payment_status='SUCCESS' THEN p.amount ELSE 0 END
                   ),0),0) AS balance
            FROM bill b LEFT JOIN payment p ON p.bill_key=b.bill_key
            GROUP BY b.bill_key,b.net_amount
        ) x WHERE balance > 0
    """).iloc[0]
except Exception as exc:
    st.error("Unable to load the executive metrics.")
    with st.expander("Query details"):
        st.exception(exc)
    st.stop()

st.markdown("### Executive overview")
cols = st.columns(3)
cols[0].metric("Registered patients", f"{int(patients):,}")
cols[1].metric("Appointments", f"{int(appointments):,}")
cols[2].metric("Completed visits", f"{int(visits):,}")
cols = st.columns(3)
cols[0].metric("Pending laboratory results", f"{int(pending_labs):,}")
cols[1].metric("Outstanding bills", f"{int(outstanding['bill_count']):,}")
cols[2].metric("Successful payment value", money(revenue))


# Patient flow and department performance
st.markdown("### Patient flow and department performance")
left, right = st.columns(2)

with left:
    st.markdown("#### Appointment status distribution")
    df = query_df("""
        SELECT status AS appointment_status, COUNT(*) AS total_appointments
        FROM appointment GROUP BY status ORDER BY total_appointments DESC
    """)
    if not df.empty:
        fig = px.pie(df, names="appointment_status", values="total_appointments", hole=0.48)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No appointment data available.")

with right:
    st.markdown("#### Department appointment volume")
    df = query_df("""
        SELECT d.department_name,
               COUNT(a.appointment_key) AS total_appointments,
               SUM(CASE WHEN a.status='COMPLETED' THEN 1 ELSE 0 END) AS completed,
               SUM(CASE WHEN a.status='CANCELLED' THEN 1 ELSE 0 END) AS cancelled
        FROM department d LEFT JOIN appointment a ON a.department_key=d.department_key
        GROUP BY d.department_key,d.department_name
        ORDER BY total_appointments DESC
    """)
    if not df.empty:
        fig = px.bar(
            df, x="department_name", y=["completed", "cancelled"],
            barmode="group", labels={"department_name":"Department","value":"Appointments","variable":"Status"}
        )
        fig.update_xaxes(tickangle=-25)
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No department data available.")


# Trends and lab operations
st.markdown("### Trends and service operations")
left, right = st.columns(2)

with left:
    st.markdown("#### Monthly completed visits")
    df = query_df("""
        SELECT DATE_FORMAT(checkin_time,'%Y-%m') AS visit_month, COUNT(*) AS completed_visits
        FROM visit
        WHERE visit_status='COMPLETED' AND checkin_time IS NOT NULL
        GROUP BY DATE_FORMAT(checkin_time,'%Y-%m')
        ORDER BY visit_month
    """)
    if not df.empty:
        fig = px.line(df, x="visit_month", y="completed_visits", markers=True)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No monthly visit data available.")

with right:
    st.markdown("#### Laboratory turnaround and status")
    df = query_df("""
        SELECT lab_status, COUNT(*) AS total_lab_orders,
               ROUND(AVG(CASE
                   WHEN result_ready_at IS NOT NULL AND ordered_at IS NOT NULL
                    AND result_ready_at >= ordered_at
                   THEN TIMESTAMPDIFF(MINUTE,ordered_at,result_ready_at)
               END)/60,2) AS average_turnaround_hours,
               SUM(CASE WHEN result_ready_at IS NULL THEN 1 ELSE 0 END) AS pending_results
        FROM lab_order GROUP BY lab_status ORDER BY total_lab_orders DESC
    """)
    if not df.empty:
        fig = px.bar(df, x="lab_status", y="total_lab_orders", text="total_lab_orders")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No laboratory data available.")


# Reconciliation
st.markdown("### Reconciliation and financial controls")
pharmacy_tab, billing_tab = st.tabs(["Prescription vs dispensing", "Bill vs payment"])

with pharmacy_tab:
    df = query_df("""
        SELECT reconciliation_status, COUNT(*) AS prescription_count
        FROM (
            SELECT p.prescription_key,
                   CASE
                     WHEN COALESCE(SUM(CASE WHEN pd.dispense_status='DISPENSED'
                                           THEN pd.dispensed_quantity ELSE 0 END),0)
                          = p.prescribed_quantity THEN 'MATCHED'
                     WHEN COALESCE(SUM(CASE WHEN pd.dispense_status='DISPENSED'
                                           THEN pd.dispensed_quantity ELSE 0 END),0)
                          < p.prescribed_quantity THEN 'UNDER_DISPENSED'
                     ELSE 'OVER_DISPENSED'
                   END AS reconciliation_status
            FROM prescription p
            LEFT JOIN pharmacy_dispensing pd ON pd.prescription_key=p.prescription_key
            GROUP BY p.prescription_key,p.prescribed_quantity
        ) r GROUP BY reconciliation_status ORDER BY prescription_count DESC
    """)
    if not df.empty:
        st.dataframe(df, use_container_width=True, hide_index=True)
        fig = px.bar(df, x="reconciliation_status", y="prescription_count", text="prescription_count")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No pharmacy reconciliation data available.")

with billing_tab:
    df = query_df("""
        SELECT payment_status_summary, COUNT(*) AS bill_count,
               ROUND(SUM(outstanding_amount),2) AS outstanding_amount
        FROM (
            SELECT b.bill_key,
                   GREATEST(b.net_amount-COALESCE(SUM(
                       CASE WHEN p.payment_status='SUCCESS' THEN p.amount ELSE 0 END
                   ),0),0) AS outstanding_amount,
                   CASE
                     WHEN COALESCE(SUM(CASE WHEN p.payment_status='SUCCESS'
                                            THEN p.amount ELSE 0 END),0)=b.net_amount THEN 'FULLY_PAID'
                     WHEN COALESCE(SUM(CASE WHEN p.payment_status='SUCCESS'
                                            THEN p.amount ELSE 0 END),0)=0 THEN 'UNPAID'
                     WHEN COALESCE(SUM(CASE WHEN p.payment_status='SUCCESS'
                                            THEN p.amount ELSE 0 END),0)<b.net_amount THEN 'PARTIALLY_PAID'
                     ELSE 'OVERPAID'
                   END AS payment_status_summary
            FROM bill b LEFT JOIN payment p ON p.bill_key=b.bill_key
            GROUP BY b.bill_key,b.net_amount
        ) x GROUP BY payment_status_summary ORDER BY bill_count DESC
    """)
    if not df.empty:
        st.dataframe(df, use_container_width=True, hide_index=True)
        fig = px.bar(df, x="payment_status_summary", y="bill_count", text="bill_count")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No billing reconciliation data available.")


# ETL freshness
st.markdown("### Data pipeline health")
try:
    latest = query_df("""
        SELECT source_name, execution_status, start_time, end_time,
               rows_read, inserted_records, updated_records, rejected_records
        FROM etl_run_control
        ORDER BY COALESCE(end_time,start_time) DESC, run_id DESC
        LIMIT 1
    """)
    if latest.empty:
        st.info("No ETL run-control records are available.")
    else:
        row = latest.iloc[0]
        if str(row["execution_status"]).upper() in {"SUCCESS", "COMPLETED"}:
            st.success(f"Latest ETL status: {row['execution_status']}")
        else:
            st.warning(f"Latest ETL status: {row['execution_status']}")
        st.dataframe(latest, use_container_width=True, hide_index=True)
except Exception as exc:
    st.warning("Operational dashboard data loaded, but ETL freshness is unavailable.")
    with st.expander("ETL status query details"):
        st.exception(exc)

st.divider()
st.caption(
    "CarePoint uses synthetic data for healthcare operations analytics. "
    "It is not a clinical diagnosis or decision-support system."
)
