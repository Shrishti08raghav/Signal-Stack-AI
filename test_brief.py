
from database.db import SessionLocal
from database.models import Company, Signal
from modules.brief_generator import generate_monday_brief

db = SessionLocal()

try:
    company = db.query(Company).filter_by(
        name="MeetUniversity"
    ).first()

    if not company:
        print("Company not found!")
    else:
        signals = db.query(Signal).filter_by(
            company_id=company.id
        ).all()

        if not signals:
            print("No intelligence records found!")
        else:
            print("Generating Monday Morning Brief...")

            report = generate_monday_brief(
                company_name=company.name,
                website=company.website,
                signals=signals
            )

            print("\n========== MONDAY MORNING BRIEF ==========\n")
            print(report)

finally:
    db.close()
