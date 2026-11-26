
import streamlit as st
import re

from database.db import Base, engine, SessionLocal
from database.models import Company, InterviewAnswer
from modules.company_research import research_company
from modules.ai_interview import generate_interview_questions
from database.models import Company, InterviewAnswer, Source, Signal
from modules.web_crawler import crawl_website
from datetime import datetime
from modules.signal_stack import analyze_signal
from database.models import Report
from modules.brief_generator import generate_monday_brief



# -----------------------------------
# DATABASE SETUP
# -----------------------------------

Base.metadata.create_all(bind=engine)

st.set_page_config(
    page_title="Signal Stack",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Signal Stack")
st.subheader("Company Intelligence & Executive Briefing Engine")

st.divider()

db = SessionLocal()


# -----------------------------------
# SIDEBAR NAVIGATION
# -----------------------------------

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Select Module",
    [
        "Company Registration",
        "Company Research",
        "Adaptive AI Interview",
        "Source Management",
        "Web Crawler",
        "Signal Analysis",
        "Monday Morning Brief" 
    ]
)


# -----------------------------------
# PAGE 1: COMPANY REGISTRATION
# -----------------------------------

if page == "Company Registration":

    st.header("Register a Company")

    company_name = st.text_input("Company Name")
    website = st.text_input("Company Website")
    description = st.text_area("Company Description")
    industry = st.text_input("Industry")

    if st.button("Register Company"):

        if not company_name.strip() or not website.strip():
            st.warning("Please enter company name and website.")

        else:
            existing = db.query(Company).filter_by(
                website=website.strip()
            ).first()

            if existing:
                st.warning("Company already registered.")

            else:
                new_company = Company(
                    name=company_name.strip(),
                    website=website.strip(),
                    description=description,
                    industry=industry
                )

                db.add(new_company)
                db.commit()

                st.success("Company registered successfully!")

    st.divider()

    st.subheader("Registered Companies")

    companies = db.query(Company).all()

    for company in companies:
        st.write(
            f"**{company.name}** | "
            f"{company.website} | {company.industry}"
        )


# -----------------------------------
# PAGE 2: COMPANY RESEARCH
# -----------------------------------

elif page == "Company Research":

    st.header("Company Research Engine")

    website = st.text_input(
        "Enter Company Website",
        placeholder="https://example.com"
    )

    if st.button("Research Company"):

        if not website.strip():
            st.warning("Please enter a website.")

        else:
            try:
                with st.spinner("Researching company..."):

                    result = research_company(website)

                if "error" in result:
                    st.error(result["error"])

                else:
                    st.success("Research completed!")

                    st.write("### Company Information")

                    st.write("**Name:**", result["title"])
                    st.write("**Website:**", result["website"])
                    st.write("**Description:**", result["description"])
                    st.write("**Industry:**", result["industry"])

                    st.write("### Website Headings")

                    for heading in result["headings"]:
                        st.write("- ", heading)

                    existing = db.query(Company).filter_by(
                        website=result["website"]
                    ).first()

                    if existing:
                        existing.name = result["title"]
                        existing.description = result["description"]
                        existing.industry = result["industry"]

                    else:
                        new_company = Company(
                            name=result["title"],
                            website=result["website"],
                            description=result["description"],
                            industry=result["industry"]
                        )

                        db.add(new_company)

                    db.commit()

                    st.success("Company information saved!")

            except Exception as e:
                st.error(f"Research failed: {e}")


# -----------------------------------
# PAGE 3: ADAPTIVE AI INTERVIEW
# -----------------------------------

elif page == "Adaptive AI Interview":

    st.header("🤖 Adaptive AI Interview")

    companies = db.query(Company).all()

    if not companies:

        st.warning(
            "Please register or research a company first."
        )

    else:

        company_options = {
            f"{company.name} ({company.website})": company
            for company in companies
        }

        selected_name = st.selectbox(
            "Select Company",
            list(company_options.keys())
        )

        selected_company = company_options[selected_name]

        st.write("### Selected Company")

        st.write("**Name:**", selected_company.name)
        st.write("**Website:**", selected_company.website)
        st.write("**Industry:**", selected_company.industry)

        # Generate questions

        if st.button("Generate Interview Questions"):

            try:
                with st.spinner(
                    "AI is generating interview questions..."
                ):

                    questions = generate_interview_questions(
                        company_name=selected_company.name,
                        website=selected_company.website,
                        description=selected_company.description or "",
                        industry=selected_company.industry or ""
                    )

                st.session_state["interview_questions"] = questions

                st.session_state["interview_company_id"] = (
                    selected_company.id
                )

                st.success("Questions generated successfully!")

            except Exception as e:
                st.error(f"Question generation failed: {e}")

        # Display questions and answer form

        if (
            "interview_questions" in st.session_state
            and st.session_state.get("interview_company_id")
            == selected_company.id
        ):

            st.divider()

            st.subheader("AI Generated Interview Questions")

            raw_questions = st.session_state["interview_questions"]

            st.markdown(raw_questions)

            # Extract numbered questions

            question_lines = []

            for line in raw_questions.splitlines():

                match = re.match(
                    r"^\s*(?:[-*]\s*)?(\d{1,2})[.)]\s*(.+)$",
                    line
                )

                if match:
                    question_lines.append(
                        match.group(2).strip().replace("**", "")
                    )

            st.divider()

            st.subheader("Submit Your Answers")

            with st.form("interview_form"):

                answers = []

                for i in range(1, 11):

                    answer = st.text_area(
                        f"Answer {i}",
                        key=f"answer_{selected_company.id}_{i}"
                    )

                    answers.append(answer)

                submitted = st.form_submit_button(
                    "Submit Interview Answers"
                )

            # Save answers to database

            if submitted:

                if not any(answer.strip() for answer in answers):

                    st.warning(
                        "Please answer at least one question."
                    )

                else:

                    try:
                        saved_count = 0

                        for i, answer in enumerate(answers):

                            if answer.strip():

                                question_text = (
                                    question_lines[i]
                                    if i < len(question_lines)
                                    else f"Question {i + 1}"
                                )

                                record = InterviewAnswer(
                                    company_id=selected_company.id,
                                    question_number=i + 1,
                                    question=question_text,
                                    answer=answer.strip()
                                )

                                db.add(record)
                                saved_count += 1

                        db.commit()

                        st.success(
                            f"{saved_count} interview answers "
                            "saved successfully!"
                        )

                    except Exception as e:

                        db.rollback()

                        st.error(
                            f"Could not save answers: {e}"
                        )


# -----------------------------------
# DATABASE SESSION CLOSE
# -----------------------------------



elif page == "Source Management":

    st.header("🔎 Source Management")

    companies = db.query(Company).all()

    if not companies:
        st.warning("Please register a company first.")

    else:

        company_options = {
            f"{company.name} ({company.website})": company
            for company in companies
        }

        selected_name = st.selectbox(
            "Select Company",
            list(company_options.keys())
        )

        selected_company = company_options[selected_name]

        from modules.source_discovery import (
            discover_sources,
            verify_source
        )

        # DISCOVER SOURCES
        st.subheader("1. Discover Sources")

        if st.button("🔍 Discover Sources"):

            with st.spinner("Discovering sources..."):

                sources = discover_sources(
                    selected_company.name,
                    selected_company.website,
                    selected_company.industry or ""
                )

                st.session_state["discovered_sources"] = sources
                st.session_state["source_company_id"] = selected_company.id

        if (
            "discovered_sources" in st.session_state
            and st.session_state.get("source_company_id") == selected_company.id
        ):

            for i, source in enumerate(
                st.session_state["discovered_sources"]
            ):

                st.divider()

                st.subheader(source["name"])
                st.write("URL:", source["url"])
                st.write("Category:", source["category"])
                st.write("Reason:", source["reason"])

                if st.button("Verify Source", key=f"verify_{i}"):

                    with st.spinner("Checking URL..."):
                        result = verify_source(source["url"])

                    st.write("Verification:", result["status"])

                    if result["status"] == "Verified":
                        st.success("Website is reachable.")
                    else:
                        st.warning("Website could not be verified.")

                col1, col2 = st.columns(2)

                with col1:

                    if st.button("Approve", key=f"approve_{i}"):

                        existing = db.query(Source).filter_by(
                            company_id=selected_company.id,
                            url=source["url"]
                        ).first()

                        if existing:
                            st.warning("Source already exists.")

                        else:

                            new_source = Source(
                                company_id=selected_company.id,
                                name=source["name"],
                                url=source["url"],
                                category=source["category"],
                                reason=source["reason"],
                                status="approved"
                            )

                            db.add(new_source)
                            db.commit()

                            st.success("Source approved and saved!")

                with col2:

                    if st.button("Reject", key=f"reject_{i}"):
                        st.info("Source rejected. It was not saved.")

        # MANUAL SOURCE ADDITION
        st.divider()
        st.subheader("2. Add Source Manually")

        with st.form("manual_source_form"):

            source_name = st.text_input("Source Name")
            source_url = st.text_input("Source URL")

            source_category = st.selectbox(
                "Category",
                [
                    "Company Information",
                    "Business Updates",
                    "News",
                    "Social Media",
                    "Competitor Information",
                    "Other"
                ]
            )

            source_reason = st.text_area("Reason for adding this source")

            submitted = st.form_submit_button("Add Source")

            if submitted:

                if not source_name.strip() or not source_url.strip():
                    st.error("Source name and URL are required.")

                elif not source_url.startswith(("https://", "http://")):
                    st.error("Please enter a valid HTTP or HTTPS URL.")

                else:

                    existing = db.query(Source).filter_by(
                        company_id=selected_company.id,
                        url=source_url.strip()
                    ).first()

                    if existing:
                        st.warning("This source already exists.")

                    else:

                        new_source = Source(
                            company_id=selected_company.id,
                            name=source_name.strip(),
                            url=source_url.strip(),
                            category=source_category,
                            reason=source_reason.strip(),
                            status="pending"
                        )

                        db.add(new_source)
                        db.commit()

                        st.success(
                            "Source added with Pending status. Verify it before approving."
                        )

        # SOURCE HEALTH AND MANAGEMENT
        st.divider()
        st.subheader("3. Manage Existing Sources")

        all_sources = db.query(Source).filter_by(
            company_id=selected_company.id
        ).all()

        if not all_sources:
            st.info("No sources available.")

        else:

            for source in all_sources:

                with st.expander(source.name):

                    st.write("**URL:**", source.url)
                    st.write("**Category:**", source.category)
                    st.write("**Reason:**", source.reason)
                    st.write("**Status:**", source.status)
                    st.write("**Last Checked:**", source.last_checked or "Never checked")

                    if source.status == "approved":
                        st.success("Approved")
                    elif source.status == "unhealthy":
                        st.error("Unhealthy")
                    else:
                        st.warning("Pending / Not Approved")

                    col1, col2 = st.columns(2)

                    with col1:

                        if source.status != "approved":

                            if st.button(
                                "Approve Source",
                                key=f"manual_approve_{source.id}"
                            ):

                                from modules.source_discovery import verify_source

                                result = verify_source(source.url)

                                if result["status"] == "Verified":

                                    source.status = "approved"
                                    db.commit()

                                    st.success("Source approved!")

                                else:
                                    st.error(
                                        "Source could not be verified. Not approved."
                                    )

                    with col2:

                        if st.button(
                            "Remove Source",
                            key=f"remove_{source.id}"
                        ):

                            db.delete(source)
                            db.commit()

                            st.success("Source removed!")
                            st.rerun()


elif page == "Web Crawler":
    st.header("🌐 Web Crawler")
    st.write("Collect information from approved company sources.")

    companies = db.query(Company).all()

    if not companies:
        st.warning("Please register a company first.")

    else:
        company_options = {
            f"{company.name} ({company.website})": company
            for company in companies
        }

        selected_name = st.selectbox(
            "Select Company",
            list(company_options.keys())
        )

        selected_company = company_options[selected_name]

        approved_sources = db.query(Source).filter_by(
            company_id=selected_company.id,
            status="approved"
        ).all()

        st.write("Approved Sources:", len(approved_sources))

        if not approved_sources:
            st.warning("Please approve sources in Source Management first.")

        else:
            for source in approved_sources:
                st.divider()
                st.write("**Source:**", source.name)
                st.write("**URL:**", source.url)

            if st.button("🚀 Crawl All Approved Sources"):
                saved_count = 0

                for source in approved_sources:
                    with st.spinner(f"Crawling {source.name}..."):

                        result = crawl_website(source.url)

                        if "error" in result:
                            st.warning(
                                f"{source.name}: {result['error']}"
                            )
                            continue

                        existing = db.query(Signal).filter_by(
                            company_id=selected_company.id,
                            evidence_url=result["evidence_url"],
                            title=result["title"]
                        ).first()

                        if existing:
                            st.info(f"Already collected: {source.name}")
                            continue

                        signal = Signal(
                            company_id=selected_company.id,
                            source_id=source.id,
                            title=result["title"],
                            content=result["content"],
                            category=source.category,
                            evidence_url=result["evidence_url"]
                        )

                        db.add(signal)

                        source.last_checked = datetime.utcnow()

                        saved_count += 1

                try:
                    db.commit()
                    st.success(
                        f"{saved_count} new records saved successfully!"
                    )

                except Exception as e:
                    db.rollback()
                    st.error(f"Database save failed: {e}")

            st.divider()
            st.subheader("Collected Intelligence Records")

            signals = db.query(Signal).filter_by(
                company_id=selected_company.id
            ).all()

            for signal in signals:
                with st.expander(signal.title):
                    st.write("**Category:**", signal.category)
                    st.write("**Content:**", signal.content[:1000])
                    st.write("**Evidence:**", signal.evidence_url)
                    st.write("**Collected At:**", signal.collected_at)


elif page == "Signal Analysis":
    st.header("🧠 Signal Stack Analysis")
    st.write("Analyze collected company intelligence using AI.")

    companies = db.query(Company).all()

    if not companies:
        st.warning("Please register a company first.")

    else:
        company_options = {
            f"{company.name} ({company.website})": company
            for company in companies
        }

        selected_name = st.selectbox(
            "Select Company",
            list(company_options.keys())
        )

        selected_company = company_options[selected_name]

        signals = db.query(Signal).filter_by(
            company_id=selected_company.id
        ).all()

        st.write("Collected Records:", len(signals))

        if not signals:
            st.warning("Please crawl approved sources first.")

        else:
            if st.button("🚀 Analyze All Signals"):
                analyzed_count = 0

                for signal in signals:

                    if (
                        signal.impact
                        and signal.urgency
                        and signal.priority
                    ):
                        continue

                    with st.spinner(f"Analyzing: {signal.title}"):

                        result = analyze_signal(
                            title=signal.title,
                            content=signal.content,
                            evidence_url=signal.evidence_url
                        )

                        analysis = result["analysis"]

                        import re

                        def extract_field(text, field):
                            match = re.search(
                                rf"\*\*{field}:\*\*\s*(.+)",
                                text,
                                re.IGNORECASE
                            )

                            if not match:
                                match = re.search(
                                    rf"{field}:\s*(.+)",
                                    text,
                                    re.IGNORECASE
                                )

                            return match.group(1).strip() if match else "Not Available"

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

                        analyzed_count += 1

                try:
                    db.commit()
                    st.success(
                        f"{analyzed_count} signals analyzed successfully!"
                    )

                except Exception as e:
                    db.rollback()
                    st.error(f"Database error: {e}")

            st.divider()
            st.subheader("Analyzed Intelligence")

            for signal in signals:
                with st.expander(signal.title):

                    st.write("**Category:**", signal.category)
                    st.write("**Impact:**", signal.impact or "Pending")
                    st.write("**Urgency:**", signal.urgency or "Pending")
                    st.write("**Priority:**", signal.priority or "Pending")

                    st.write("**Original Content:**")
                    st.write(signal.content[:1000])

                    st.write("**Evidence URL:**")
                    st.write(signal.evidence_url)


db.close()
