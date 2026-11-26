
import requests
from datetime import datetime

from database.db import SessionLocal
from database.models import Company, Source


def check_source_health(url):

    try:

        response = requests.get(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 SignalStackBot/1.0"
            },
            timeout=15,
            allow_redirects=True
        )

        if response.status_code == 200:
            return "Healthy"

        elif response.status_code in [403, 429]:
            return "Restricted"

        else:
            return "Unhealthy"

    except requests.Timeout:
        return "Timeout"

    except requests.RequestException:
        return "Unreachable"


def run_monthly_audit():

    print("\n========== MONTHLY SOURCE HEALTH AUDIT ==========")
    print("Started at:", datetime.now())

    db = SessionLocal()

    try:

        companies = db.query(Company).all()

        if not companies:
            print("No companies registered.")
            return

        for company in companies:

            print(f"\nCompany: {company.name}")

            sources = db.query(Source).filter_by(
                company_id=company.id,
                status="approved"
            ).all()

            if not sources:
                print("No approved sources found.")
                continue

            for source in sources:

                print("\nChecking:", source.url)

                health = check_source_health(source.url)

                source.status = (
                    "approved" if health == "Healthy"
                    else "unhealthy"
                )

                source.last_checked = datetime.utcnow()

                print("Health Status:", health)

            db.commit()

        print("\nMonthly Source Audit Completed!")

    except Exception as e:

        db.rollback()
        print("Audit error:", e)

    finally:
        db.close()


if __name__ == "__main__":

    run_monthly_audit()
