
import streamlit as st
import re

from database.db import Base, engine, SessionLocal
from database.models import Company, InterviewAnswer
from modules.company_research import research_company
from modules.ai_interview import generate_interview_questions
from database.models import Company, InterviewAnswer, Source, Signal, Competitor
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
        "Competitor Discovery",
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
            verify_source,
            normalize_url,
        )

        def _get_existing_url_map(company_id):
            rows = db.query(Source).filter_by(company_id=company_id).all()
            return {normalize_url(r.url): r for r in rows}

        def _format_dt(dt):
            return dt.strftime("%Y-%m-%d %H:%M UTC") if dt else "Never checked"

        def _verification_label(src):
            if src.status == "approved":
                return "Verified" if src.last_checked else "Approved (Unchecked)"
            if src.status == "unhealthy":
                return "Not Verified (Unhealthy)"
            if src.status == "rejected":
                return "Rejected"
            return "Verified (Pending)" if src.last_checked else "Not Checked"

        # DISCOVER SOURCES
        st.subheader("1. Discover Sources")

        if st.button("🔍 Discover Sources"):

            with st.spinner("Discovering and verifying HTTP availability for public sources..."):

                sources = discover_sources(
                    selected_company.name,
                    selected_company.website,
                    selected_company.industry or ""
                )

                st.session_state["discovered_sources"] = sources
                st.session_state["source_company_id"] = selected_company.id
                st.session_state["rejected_source_urls"] = set()

        if (
            "discovered_sources" in st.session_state
            and st.session_state.get("source_company_id") == selected_company.id
        ):

            discovered_list = st.session_state["discovered_sources"]
            rejected_urls = st.session_state.get("rejected_source_urls", set())
            existing_map = _get_existing_url_map(selected_company.id)

            visible_sources = [
                s for s in discovered_list
                if normalize_url(s["url"]) not in rejected_urls
            ]

            st.info(
                f"Discovered **{len(discovered_list)}** HTTP-verified public sources "
                f"({len(visible_sources)} shown)."
            )

            categories = ["All"] + sorted({s["category"] for s in visible_sources})
            selected_cat = st.selectbox(
                "Filter discovered sources by category",
                categories,
                key="discover_cat_filter"
            )

            if st.button("✅ Approve All Verified New Sources", key="approve_all_discovered"):
                added_count = 0
                skipped_count = 0
                existing_map = _get_existing_url_map(selected_company.id)

                for src in visible_sources:
                    norm_u = normalize_url(src["url"])
                    norm_final = normalize_url(src.get("final_url", ""))
                    if norm_u in existing_map or (norm_final and norm_final in existing_map):
                        skipped_count += 1
                        continue
                    if src.get("verification_status") != "Verified":
                        skipped_count += 1
                        continue

                    new_source = Source(
                        company_id=selected_company.id,
                        name=src["name"],
                        url=norm_u,
                        category=src["category"],
                        reason=src["reason"],
                        status="approved",
                        last_checked=src.get("last_checked") or datetime.utcnow(),
                    )
                    db.add(new_source)
                    existing_map[norm_u] = new_source
                    added_count += 1

                db.commit()
                st.success(
                    f"Approved and saved {added_count} new verified sources "
                    f"({skipped_count} duplicates/skipped)."
                )
                st.rerun()

            for i, source in enumerate(discovered_list):
                norm_u = normalize_url(source["url"])
                if norm_u in rejected_urls:
                    continue
                if selected_cat != "All" and source["category"] != selected_cat:
                    continue

                st.divider()

                st.subheader(source["name"])
                st.write("**URL:**", source["url"])
                st.write("**Category:**", source["category"])
                st.write("**Reason:**", source["reason"])
                ver_status = source.get("verification_status", "Not Checked")
                http_code = source.get("status_code")
                ver_display = f"{ver_status} (HTTP {http_code})" if http_code else ver_status
                st.write("**Verification Status:**", ver_display)
                st.write("**Last Checked:**", _format_dt(source.get("last_checked")))

                norm_final = normalize_url(source.get("final_url", ""))
                already_saved = norm_u in existing_map or (norm_final and norm_final in existing_map)
                if already_saved:
                    st.caption("Already saved in database.")

                col1, col2, col3 = st.columns(3)

                with col1:

                    if st.button("Verify Source", key=f"verify_{i}"):

                        with st.spinner("Checking URL..."):
                            result = verify_source(source["url"])

                        source["verification_status"] = result["status"]
                        source["status_code"] = result.get("status_code")
                        source["last_checked"] = result.get("last_checked")
                        source["final_url"] = result.get("final_url", "")

                        if result["status"] == "Verified":
                            st.success(f"Website is reachable (HTTP {result.get('status_code')}).")
                        else:
                            st.warning("Website could not be verified.")

                with col2:

                    if st.button("Approve", key=f"approve_{i}"):

                        existing_map = _get_existing_url_map(selected_company.id)
                        if norm_u in existing_map or (norm_final and norm_final in existing_map):
                            st.warning("Duplicate URL: this source already exists.")

                        else:
                            check_res = verify_source(norm_u)
                            if check_res["status"] != "Verified":
                                st.error("Source failed live HTTP verification and was not approved.")
                            else:
                                new_source = Source(
                                    company_id=selected_company.id,
                                    name=source["name"],
                                    url=norm_u,
                                    category=source["category"],
                                    reason=source["reason"],
                                    status="approved",
                                    last_checked=check_res.get("last_checked") or datetime.utcnow(),
                                )

                                db.add(new_source)
                                db.commit()

                                st.success("Source approved and saved!")
                                st.rerun()

                with col3:

                    if st.button("Reject", key=f"reject_{i}"):
                        rejected = set(st.session_state.get("rejected_source_urls", set()))
                        rejected.add(norm_u)
                        st.session_state["rejected_source_urls"] = rejected
                        st.info("Source rejected. It was not saved.")
                        st.rerun()

        # MANUAL SOURCE ADDITION
        st.divider()
        st.subheader("2. Add Source Manually")

        with st.form("manual_source_form"):

            source_name = st.text_input("Source Name")
            source_url = st.text_input("Source URL")

            source_category = st.selectbox(
                "Category",
                [
                    "Official Website",
                    "Blog",
                    "News",
                    "Announcements",
                    "Social Media",
                    "Industry Sources",
                    "Company Information",
                    "Business Updates",
                    "Competitor Information",
                    "Other"
                ]
            )

            source_reason = st.text_area("Reason for adding this source")
            verify_on_add = st.checkbox("Verify HTTP availability on add", value=True)

            submitted = st.form_submit_button("Add Source")

            if submitted:

                clean_name = source_name.strip()
                raw_url = source_url.strip()

                if not clean_name or not raw_url:
                    st.error("Source name and URL are required.")

                elif not raw_url.startswith(("https://", "http://")):
                    st.error("Please enter a valid HTTP or HTTPS URL.")

                else:
                    norm_url = normalize_url(raw_url)
                    existing_map = _get_existing_url_map(selected_company.id)

                    if norm_url in existing_map:
                        st.warning("Duplicate URL: this source already exists.")

                    else:
                        checked_at = None
                        initial_status = "pending"

                        if verify_on_add:
                            with st.spinner("Verifying URL availability..."):
                                check_res = verify_source(norm_url)
                            checked_at = check_res.get("last_checked") or datetime.utcnow()
                            final_norm = normalize_url(check_res.get("final_url", ""))
                            if final_norm and final_norm in existing_map:
                                st.warning("Duplicate URL: redirected URL already exists.")
                                st.stop()
                            if check_res["status"] != "Verified":
                                st.warning(
                                    "URL could not be verified as reachable (saved with Pending status)."
                                )

                        new_source = Source(
                            company_id=selected_company.id,
                            name=clean_name,
                            url=norm_url,
                            category=source_category,
                            reason=source_reason.strip(),
                            status=initial_status,
                            last_checked=checked_at,
                        )

                        db.add(new_source)
                        db.commit()

                        st.success(
                            "Source added with Pending status. Verify and approve it below."
                        )
                        st.rerun()

        # SOURCE HEALTH AND MANAGEMENT
        st.divider()
        st.subheader("3. Manage Existing Sources")

        all_sources = db.query(Source).filter_by(
            company_id=selected_company.id
        ).all()

        if not all_sources:
            st.info("No sources available.")

        else:

            if st.button("🔄 Re-verify All Saved Sources", key="reverify_all_saved"):
                with st.spinner("Re-verifying saved sources..."):
                    for src in all_sources:
                        res = verify_source(src.url)
                        src.last_checked = res.get("last_checked") or datetime.utcnow()
                        if src.status == "approved" and res["status"] != "Verified":
                            src.status = "unhealthy"
                        elif src.status == "unhealthy" and res["status"] == "Verified":
                            src.status = "approved"
                    db.commit()
                st.success("All saved sources re-verified.")
                st.rerun()

            summary_rows = [
                {
                    "Source Name": s.name,
                    "URL": s.url,
                    "Category": s.category or "-",
                    "Status": s.status,
                    "Verification Status": _verification_label(s),
                    "Last Checked": _format_dt(s.last_checked),
                }
                for s in all_sources
            ]
            st.dataframe(summary_rows, use_container_width=True, hide_index=True)

            for source in all_sources:

                with st.expander(f"{source.name} [{source.category or 'Other'} — {source.status}]"):

                    st.write("**URL:**", source.url)
                    st.write("**Category:**", source.category)
                    st.write("**Reason:**", source.reason)
                    st.write("**Status:**", source.status)
                    st.write("**Verification Status:**", _verification_label(source))
                    st.write("**Last Checked:**", _format_dt(source.last_checked))

                    if source.status == "approved":
                        st.success("Approved")
                    elif source.status == "rejected":
                        st.info("Rejected")
                    elif source.status == "unhealthy":
                        st.error("Unhealthy")
                    else:
                        st.warning("Pending / Not Approved")

                    col1, col2, col3 = st.columns(3)

                    with col1:

                        if source.status != "approved":

                            if st.button(
                                "Approve Source",
                                key=f"manual_approve_{source.id}"
                            ):

                                result = verify_source(source.url)
                                source.last_checked = result.get("last_checked") or datetime.utcnow()

                                if result["status"] == "Verified":

                                    source.status = "approved"
                                    db.commit()

                                    st.success("Source verified and approved!")
                                    st.rerun()

                                else:
                                    source.status = "unhealthy"
                                    db.commit()
                                    st.error(
                                        "Source could not be verified. Marked unhealthy and not approved."
                                    )

                    with col2:

                        if source.status != "rejected":

                            if st.button(
                                "Reject Source",
                                key=f"manual_reject_{source.id}"
                            ):
                                source.status = "rejected"
                                db.commit()
                                st.info("Source marked as rejected.")
                                st.rerun()

                    with col3:

                        if st.button(
                            "Remove Source",
                            key=f"remove_{source.id}"
                        ):

                            db.delete(source)
                            db.commit()

                            st.success("Source removed!")
                            st.rerun()


elif page == "Competitor Discovery":

    st.header("🏢 Competitor Discovery")
    st.write("Discover, review, approve, and manage verified company-specific competitors.")

    companies = db.query(Company).all()

    if not companies:
        st.warning("Please register or research a company first.")

    else:
        company_options = {
            f"{company.name} ({company.website})": company
            for company in companies
        }

        selected_name = st.selectbox(
            "Select Company",
            list(company_options.keys()),
            key="competitor_company_select",
        )

        selected_company = company_options[selected_name]

        from modules.competitor_discovery import (
            discover_competitors,
            normalize_competitor_website,
            root_domain,
        )

        def _existing_competitor_keys(company_id):
            rows = db.query(Competitor).filter_by(company_id=company_id).all()
            domains = {root_domain(r.website) for r in rows if r.website}
            names = {r.name.strip().lower() for r in rows if r.name}
            return domains, names

        st.write(
            f"**Company:** {selected_company.name} | "
            f"**Industry:** {selected_company.industry or 'Not identified'} | "
            f"**Website:** {selected_company.website}"
        )

        st.subheader("1. Discover Competitors")

        if st.button("🔍 Discover Competitors", key="discover_competitors_btn"):
            answers = db.query(InterviewAnswer).filter_by(
                company_id=selected_company.id
            ).all()
            interview_ctx = " ".join(
                f"{a.question} {a.answer}" for a in answers
            )

            with st.spinner(
                f"Researching verified competitors for {selected_company.name}..."
            ):
                discovered = discover_competitors(
                    company_name=selected_company.name,
                    website=selected_company.website,
                    industry=selected_company.industry or "",
                    description=selected_company.description or "",
                    interview_context=interview_ctx,
                )

            st.session_state["discovered_competitors"] = discovered
            st.session_state["competitor_company_id"] = selected_company.id
            st.session_state["dismissed_competitors"] = set()

        if (
            "discovered_competitors" in st.session_state
            and st.session_state.get("competitor_company_id") == selected_company.id
        ):
            discovered_list = st.session_state["discovered_competitors"]
            dismissed = st.session_state.get("dismissed_competitors", set())
            existing_domains, existing_names = _existing_competitor_keys(
                selected_company.id
            )

            visible_competitors = [
                c for c in discovered_list
                if root_domain(c["website"]) not in dismissed
            ]

            if not visible_competitors:
                st.info("No unreviewed competitors remaining in this discovery batch.")
            else:
                st.info(
                    f"Discovered **{len(visible_competitors)}** verified competitors "
                    f"for **{selected_company.name}**."
                )

                if st.button("✅ Approve All New Competitors", key="approve_all_competitors"):
                    added_count = 0
                    skipped_count = 0
                    existing_domains, existing_names = _existing_competitor_keys(
                        selected_company.id
                    )

                    for comp in visible_competitors:
                        comp_dom = root_domain(comp["website"])
                        comp_name_key = comp["name"].strip().lower()
                        if comp_dom in existing_domains or comp_name_key in existing_names:
                            skipped_count += 1
                            continue

                        record = Competitor(
                            company_id=selected_company.id,
                            name=comp["name"].strip(),
                            website=normalize_competitor_website(comp["website"]),
                            industry=comp.get("industry") or selected_company.industry,
                            description=comp.get("description") or "",
                            evidence_url=comp["evidence_url"],
                            status="approved",
                        )
                        db.add(record)
                        existing_domains.add(comp_dom)
                        existing_names.add(comp_name_key)
                        added_count += 1

                    db.commit()
                    st.success(
                        f"Approved and saved {added_count} competitors "
                        f"({skipped_count} duplicates skipped)."
                    )
                    st.rerun()

                for idx, comp in enumerate(discovered_list):
                    comp_dom = root_domain(comp["website"])
                    if comp_dom in dismissed:
                        continue

                    comp_name_key = comp["name"].strip().lower()
                    is_duplicate = (
                        comp_dom in existing_domains
                        or comp_name_key in existing_names
                    )

                    st.divider()
                    st.subheader(comp["name"])
                    st.write("**Website:**", comp["website"])
                    st.write("**Industry:**", comp.get("industry") or "Not identified")
                    st.write("**Description:**", comp.get("description") or "No description available.")
                    st.markdown(f"**Evidence URL:** [{comp['evidence_url']}]({comp['evidence_url']})")

                    if is_duplicate:
                        st.caption("Already saved for this company.")

                    col1, col2 = st.columns(2)

                    with col1:
                        if st.button("Approve Competitor", key=f"approve_comp_{idx}"):
                            existing_domains, existing_names = _existing_competitor_keys(
                                selected_company.id
                            )
                            if comp_dom in existing_domains or comp_name_key in existing_names:
                                st.warning("Duplicate competitor: already stored in database.")
                            else:
                                record = Competitor(
                                    company_id=selected_company.id,
                                    name=comp["name"].strip(),
                                    website=normalize_competitor_website(comp["website"]),
                                    industry=comp.get("industry") or selected_company.industry,
                                    description=comp.get("description") or "",
                                    evidence_url=comp["evidence_url"],
                                    status="approved",
                                )
                                db.add(record)
                                db.commit()
                                st.success(f"{comp['name']} approved and saved!")
                                st.rerun()

                    with col2:
                        if st.button("Remove / Dismiss", key=f"dismiss_comp_{idx}"):
                            updated_dismissed = set(
                                st.session_state.get("dismissed_competitors", set())
                            )
                            updated_dismissed.add(comp_dom)
                            st.session_state["dismissed_competitors"] = updated_dismissed
                            st.info("Competitor dismissed.")
                            st.rerun()

        st.divider()
        st.subheader("2. Saved Competitors")

        saved_competitors = db.query(Competitor).filter_by(
            company_id=selected_company.id
        ).all()

        if not saved_competitors:
            st.info("No competitors saved for this company yet.")
        else:
            comp_rows = [
                {
                    "Competitor Name": c.name,
                    "Website": c.website,
                    "Industry": c.industry or "-",
                    "Description": (c.description or "")[:140],
                    "Evidence URL": c.evidence_url,
                    "Status": c.status,
                }
                for c in saved_competitors
            ]
            st.dataframe(comp_rows, use_container_width=True, hide_index=True)

            for comp in saved_competitors:
                with st.expander(f"{comp.name} ({comp.status})"):
                    st.write("**Website:**", comp.website)
                    st.write("**Industry:**", comp.industry or "Not identified")
                    st.write("**Description:**", comp.description or "No description available.")
                    st.markdown(f"**Evidence URL:** [{comp.evidence_url}]({comp.evidence_url})")
                    st.write("**Status:**", comp.status)

                    col1, col2 = st.columns(2)

                    with col1:
                        if comp.status != "approved":
                            if st.button("Approve", key=f"saved_approve_comp_{comp.id}"):
                                comp.status = "approved"
                                db.commit()
                                st.success("Competitor approved!")
                                st.rerun()
                        else:
                            if st.button("Mark Pending", key=f"saved_pending_comp_{comp.id}"):
                                comp.status = "pending"
                                db.commit()
                                st.info("Competitor marked pending.")
                                st.rerun()

                    with col2:
                        if st.button("Remove Competitor", key=f"remove_comp_{comp.id}"):
                            db.delete(comp)
                            db.commit()
                            st.success("Competitor removed!")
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
