
from apscheduler.schedulers.blocking import BlockingScheduler
from datetime import datetime, timezone

from monitoring.monthly_audit import run_monthly_audit


def start_monthly_scheduler():

    scheduler = BlockingScheduler(
        timezone="Asia/Kolkata"
    )

    scheduler.add_job(
        run_monthly_audit,
        trigger="cron",
        day=1,
        hour=9,
        minute=0,
        id="monthly_source_audit",
        replace_existing=True
    )

    print("\nMonthly Source Audit Scheduler Started!")
    print("Automatic audit: Every month on the 1st at 9:00 AM")
    print("Timezone: Asia/Kolkata")
    print("Started at:", datetime.now(timezone.utc))

    try:
        scheduler.start()

    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        print("Monthly scheduler stopped.")


if __name__ == "__main__":

    start_monthly_scheduler()
