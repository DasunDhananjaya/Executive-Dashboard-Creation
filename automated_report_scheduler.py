"""
Automated Reporting Schedule
-----------------------------
Deliverable 2: Automated Reporting Schedule

What this does:
    Runs in the background and automatically generates an Excel
    executive report at a fixed time every day/week, without anyone
    manually opening the dashboard or copying data.

How to run it:
    python automated_report_scheduler.py
    (keep this running on a server / PC that stays on, e.g. via
    Windows Task Scheduler, a Linux cron job, or a cloud VM)

In a real company setup, replace generate_sample_data() with a
real database query / Google Sheet / API call - everything else
stays the same.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import schedule
import time
import os

REPORT_FOLDER = "reports"
os.makedirs(REPORT_FOLDER, exist_ok=True)


def generate_sample_data(num_records=150):
    """Same data generator used in the dashboard, so numbers match."""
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


def build_executive_report():
    """Creates the KPI summary + raw data as a multi-sheet Excel file."""
    df = generate_sample_data()

    total_candidates = len(df)
    total_hired = len(df[df["stage"] == "Hired"])
    active_pipeline = len(df[~df["stage"].isin(["Hired", "Rejected"])])
    avg_time_to_hire = df["time_to_hire_days"].mean()
    offered_count = len(df[df["stage"].isin(["Offered", "Hired"])])
    acceptance_rate = (total_hired / offered_count * 100) if offered_count > 0 else 0
    avg_cost_per_hire = df["cost_per_hire_lkr"].mean()

    summary = pd.DataFrame({
        "KPI": ["Total Candidates", "Active Pipeline", "Total Hired",
                "Avg Time-to-Hire (days)", "Offer Acceptance Rate (%)",
                "Avg Cost per Hire (LKR)"],
        "Value": [total_candidates, active_pipeline, total_hired,
                  round(avg_time_to_hire, 1) if pd.notna(avg_time_to_hire) else "N/A",
                  round(acceptance_rate, 1),
                  round(avg_cost_per_hire, 0) if pd.notna(avg_cost_per_hire) else "N/A"]
    })

    by_source = df.groupby("source").size().reset_index(name="candidate_count")
    by_client = df.groupby("client").size().reset_index(name="candidate_count")

    filename = f"{REPORT_FOLDER}/executive_report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
    with pd.ExcelWriter(filename, engine="openpyxl") as writer:
        summary.to_excel(writer, index=False, sheet_name="Executive Summary")
        by_source.to_excel(writer, index=False, sheet_name="By Source")
        by_client.to_excel(writer, index=False, sheet_name="By Client")
        df.to_excel(writer, index=False, sheet_name="Raw Data")

    print(f"[{datetime.now()}] Report generated: {filename}")
    # OPTIONAL: send this file by email here using smtplib,
    # or upload to Google Drive / Slack - add that step if needed.


# =========================================================
# SCHEDULE: runs automatically every day at 8:00 AM.
# Change to schedule.every().monday.at("08:00") for weekly.
# =========================================================
schedule.every().day.at("08:00").do(build_executive_report)

if __name__ == "__main__":
    print("Automated reporting scheduler started. Waiting for scheduled time...")
    build_executive_report()  # generate one report immediately on start
    while True:
        schedule.run_pending()
        time.sleep(60)
