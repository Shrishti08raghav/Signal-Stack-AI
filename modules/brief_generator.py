
from modules.hf_model import ask_ai


def generate_monday_brief(company_name, website, signals):

    # Only use collected intelligence records
    verified_records = []

    for signal in signals:

        if not signal.content or not signal.evidence_url:
            continue

        verified_records.append({
            "title": signal.title,
            "category": signal.category or "Unclassified",
            "content": signal.content[:1500],
            "evidence": signal.evidence_url,
            "impact": signal.impact or "Not assessed",
            "urgency": signal.urgency or "Not assessed",
            "priority": signal.priority or "Not assessed"
        })

    if not verified_records:
        return "No evidence-backed intelligence records available."

    # Prepare report sections using actual database records
    report = f"""
# Monday Morning Intelligence Brief

Company: {company_name}
Website: {website}

## 1. Executive Summary

This report is based on {len(verified_records)} collected
intelligence records. Findings are limited to the available
evidence.

"""

    categories = [
        "Business Model",
        "Products & Services",
        "Competitors & Market Position",
        "Strategic Goals & Challenges"
    ]

    for category in categories:

        matching_records = [
            record for record in verified_records
            if record["category"].lower() == category.lower()
        ]

        report += f"\n## {category}\n\n"

        if not matching_records:
            report += "Insufficient evidence in collected records.\n"
            continue

        for record in matching_records:

            prompt = f"""
Summarize ONLY the following source content.

Title: {record['title']}

Content:
{record['content']}

Rules:
- Do not add facts not present in the content.
- Do not invent dates, partnerships, revenue or competitors.
- If information is unclear, say so.
- Write a short factual summary.
"""

            summary = ask_ai(prompt)

            report += f"""
### {record['title']}

{summary}

Impact Assessment: {record['impact']}
Urgency Assessment: {record['urgency']}
Priority Assessment: {record['priority']}

Evidence: {record['evidence']}

"""

    report += """
## 5. Recommended Actions

Recommendations must be based on the collected records.
Review the evidence links before making business decisions.

## 6. Evidence Sources
"""

    for index, record in enumerate(verified_records, start=1):
        report += f"\n{index}. {record['evidence']}"

    return report


if __name__ == "__main__":

    from database.db import SessionLocal
    from database.models import Company, Signal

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

            print("Generating evidence-based Monday Brief...")

            result = generate_monday_brief(
                company_name=company.name,
                website=company.website,
                signals=signals
            )

            print("\n========== MONDAY MORNING BRIEF ==========\n")
            print(result)

    finally:
        db.close()
