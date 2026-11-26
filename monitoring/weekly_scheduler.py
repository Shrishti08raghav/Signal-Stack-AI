
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
import re

from database.db import SessionLocal
from database.models import Company, Source, Signal
from modules.web_crawler import crawl_website
from modules.signal_stack import analyze_signal


def extract_field(text, field):

    match = re.search(
        rf"{field}\s*:\s*(.+)",
        text,
        re.IGNORECASE
    )

    return match.group(1).strip() if match else "Not Available"


def weekly_intelligence_job():

    print("\n========== WEEKLY INTELLIGENCE JOB ==========")
    print("Started at:", datetime.now())

    db = SessionLocal()

    try:

        companies = db.query(Company).all()

        if not companies:
            print("No companies registered.")
            return

        for company in companies:

            print(f"\nProcessing company: {company.name}")

            sources = db.query(Source).filter_by(
                company_id=company.id,
                status="approved"
            ).all()

            if not sources:
                print("No approved sources found.")
                continue

            for source in sources:

                print("\nCrawling:", source.url)

                result = crawl_website(source.url)

                if "error" in result:
                    print("Crawl failed:", result["error"])
                    continue

                existing = db.query(Signal).filter_by(
                    company_id=company.id,
                    evidence_url=result["evidence_url"],
                    title=result["title"]
                ).first()

                source.last_checked = datetime.utcnow()

                if existing:
                    print("Duplicate record skipped.")
                    db.commit()
                    continue

                signal = Signal(
                    company_id=company.id,
                    source_id=source.id,
                    title=result["title"],
                    content=result["content"],
                    category=source.category,
                    evidence_url=result["evidence_url"]
                )

                db.add(signal)
                db.flush()

                print("New intelligence collected.")

                with_analysis = analyze_signal(
                    title=result["title"],
                    content=result["content"],
                    evidence_url=result["evidence_url"]
                )

                analysis = with_analysis["analysis"]

                signal.category = extract_field(
                    analysis, "Category"
                )

                signal.impact = extract_field(
                    analysis, "Impact"
                )

                signal.urgency = extract_field(
                    analysis, "Urgency"
                )

                signal.priority = extract_field(
                    analysis, "Priority"
                )

                db.commit()

                print("AI analysis saved successfully!")
                print("Category:", signal.category)
                print("Impact:", signal.impact)
                print("Urgency:", signal.urgency)
                print("Priority:", signal.priority)

        print("\nWeekly intelligence job completed!")

    except Exception as e:

        db.rollback()
        print("Scheduler error:", e)

    finally:
        db.close()


def start_scheduler():

    scheduler = BackgroundScheduler()

    scheduler.add_job(
        weekly_intelligence_job,
        trigger="cron",
        day_of_week="mon",
        hour=9,
        minute=0,
        id="weekly_intelligence_job",
        replace_existing=True
    )

    scheduler.start()

    print("\nWeekly Scheduler Started!")
    print("Automatic run: Every Monday at 9:00 AM")

    return scheduler


if __name__ == "__main__":

    print("1. Run weekly job manually")
    print("2. Start automatic Monday scheduler")

    choice = input("\nEnter your choice (1/2): ")

    if choice == "1":

        weekly_intelligence_job()

    elif choice == "2":

        scheduler = start_scheduler()

        try:
            import time

            while True:
                time.sleep(60)

        except KeyboardInterrupt:
            scheduler.shutdown()
            print("Scheduler stopped.")

    else:
        print("Invalid choice.")
