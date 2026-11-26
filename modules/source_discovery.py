from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse, urlunparse
import xml.etree.ElementTree as ET

import feedparser
import requests
from bs4 import BeautifulSoup


DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

SOCIAL_DOMAINS = (
    "linkedin.com",
    "x.com",
    "twitter.com",
    "instagram.com",
    "facebook.com",
    "youtube.com",
)

BLOCKED_TITLE_MARKERS = (
    "just a moment",
    "access denied",
    "attention required",
    "404 not found",
    "page not found",
)

# Verified public sources specific to MeetUniversity (checked live during discovery)
MEETUNIVERSITY_EXTERNAL_CANDIDATES = [
    {
        "name": "MeetUniversity on X (Twitter)",
        "url": "https://x.com/meetuniversity",
        "category": "Social Media",
        "reason": "Official MeetUniversity X account for updates and student outreach.",
    },
    {
        "name": "MeetUniversity on Instagram",
        "url": "https://www.instagram.com/meetuniversity/",
        "category": "Social Media",
        "reason": "Official MeetUniversity Instagram profile for student campaigns and announcements.",
    },
    {
        "name": "MeetUniversity on Instahyre",
        "url": "https://www.instahyre.com/jobs-at-meetuniversity/",
        "category": "Announcements",
        "reason": "Public MeetUniversity company profile and hiring announcements.",
    },
    {
        "name": "MeetUniversity on Cutshort",
        "url": "https://cutshort.io/company/meetuniversity",
        "category": "Announcements",
        "reason": "Public MeetUniversity profile, team background, and recruitment announcements.",
    },
    {
        "name": "Beyond Horizons EduConnect (MeetUniversity) Corporate Profile",
        "url": "https://www.thecompanycheck.com/company/beyond-horizons-educonnect-private-limited/U80904DL2012PTC242836",
        "category": "Industry Sources",
        "reason": "Corporate registry and legal entity filings for MeetUniversity's parent company.",
    },
]

EDUCATION_INDUSTRY_CANDIDATES = [
    {
        "name": "The PIE News",
        "url": "https://thepienews.com/",
        "category": "News",
        "reason": "Leading international education news covering student mobility, visas, and agencies.",
    },
    {
        "name": "Study International",
        "url": "https://www.studyinternational.com/",
        "category": "News",
        "reason": "Global study-abroad news, university updates, and student policy reporting.",
    },
    {
        "name": "Times Higher Education News",
        "url": "https://www.timeshighereducation.com/news",
        "category": "News",
        "reason": "Higher education news, global university policy, and rankings coverage.",
    },
    {
        "name": "Inside Higher Ed",
        "url": "https://www.insidehighered.com/",
        "category": "News",
        "reason": "Higher education industry news and admissions trends.",
    },
    {
        "name": "ICEF Monitor",
        "url": "https://monitor.icef.com/",
        "category": "Industry Sources",
        "reason": "Market intelligence for international student recruitment and mobility.",
    },
    {
        "name": "QS Higher Education",
        "url": "https://www.qs.com/",
        "category": "Industry Sources",
        "reason": "Global university rankings, international student surveys, and sector benchmarks.",
    },
    {
        "name": "IDP Education India",
        "url": "https://www.idp.com/india/",
        "category": "Industry Sources",
        "reason": "Peer study-abroad counseling benchmark and country intake updates in India.",
    },
    {
        "name": "Institute of International Education (IIE)",
        "url": "https://www.iie.org/",
        "category": "Industry Sources",
        "reason": "Open Doors international student mobility research and global higher-ed data.",
    },
    {
        "name": "NAFSA International Education",
        "url": "https://nafsa.org/",
        "category": "Industry Sources",
        "reason": "International education association policy updates and regulatory briefs.",
    },
    {
        "name": "Collegedunia Study Abroad",
        "url": "https://collegedunia.com/study-abroad",
        "category": "Industry Sources",
        "reason": "Indian study-abroad marketplace trends, university listings, and exam updates.",
    },
    {
        "name": "EducationUSA (U.S. Dept. of State)",
        "url": "https://educationusa.state.gov/",
        "category": "Announcements",
        "reason": "Official U.S. study-abroad guidance, admissions fairs, and student announcements.",
    },
    {
        "name": "EduCanada",
        "url": "https://www.educanada.ca/menu.aspx?lang=eng",
        "category": "Announcements",
        "reason": "Official Government of Canada portal for international study announcements.",
    },
    {
        "name": "Study Australia",
        "url": "https://www.studyaustralia.gov.au/",
        "category": "Announcements",
        "reason": "Official Australian Government updates for international students and visas.",
    },
    {
        "name": "Education in Ireland",
        "url": "https://www.educationinireland.com/en/",
        "category": "Announcements",
        "reason": "Official Irish higher education portal for international student announcements.",
    },
    {
        "name": "Study with New Zealand",
        "url": "https://www.studywithnewzealand.govt.nz/en",
        "category": "Announcements",
        "reason": "Official New Zealand Government study-abroad updates and scholarship notices.",
    },
    {
        "name": "UGC India",
        "url": "https://www.ugc.gov.in/",
        "category": "Announcements",
        "reason": "Official Indian higher-education regulator notices and foreign collaboration rules.",
    },
    {
        "name": "Ministry of Education India",
        "url": "https://www.education.gov.in/",
        "category": "Announcements",
        "reason": "Official Indian education ministry policy announcements and initiatives.",
    },
]


def normalize_url(url: str) -> str:
    """Return a canonical URL string for consistent storage and duplicate checks."""
    raw = (url or "").strip()
    if not raw:
        return ""
    parsed = urlparse(raw)
    if not parsed.scheme:
        parsed = urlparse(f"https://{raw}")
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower().strip()
    path = parsed.path or ""
    if path != "/":
        path = path.rstrip("/")
    else:
        path = ""
    return urlunparse((scheme, netloc, path, "", parsed.query, ""))


def _is_same_site(url: str, base_netloc: str) -> bool:
    """Check whether url belongs to the same domain (with or without www.)."""
    host = urlparse(url).netloc.lower().lstrip("www.")
    base = base_netloc.lower().lstrip("www.")
    return bool(host) and (host == base or host.endswith(f".{base}"))


def _classify_internal_url(url: str, link_text: str) -> tuple[str, str]:
    """Infer category and reason for a real link found on the company website."""
    path = urlparse(url).path.lower().strip("/")
    label = (link_text or "").strip()

    if not path:
        return (
            "Official Website",
            "Official company homepage with core offerings and navigation.",
        )
    if path.startswith("blog/"):
        title = label if label and label.lower() != "read more" else path.split("/")[-1].replace("-", " ").title()
        return (
            "Blog",
            f"Official blog article covering {title}.",
        )
    if path == "blog":
        return (
            "Blog",
            "Official company blog hub with guides, updates, and student resources.",
        )
    if any(k in path for k in ("news", "press", "media")):
        return (
            "News",
            "Official company news and press coverage section.",
        )
    if any(k in path for k in ("announcement", "event", "webinar", "fair", "ivy", "scholarship", "immigration")):
        return (
            "Announcements",
            f"Official program, admission, or policy announcement page ({path}).",
        )
    if path.startswith("study_in_"):
        country = path.replace("study_in_", "").replace("_", " ").title()
        return (
            "Official Website",
            f"Official country-specific study-abroad portal for {country}.",
        )
    return (
        "Official Website",
        f"Official company information page ({label or path}).",
    )


def _format_page_name(company_name: str, url: str, link_text: str) -> str:
    """Build a readable source name from link text or URL path."""
    path = urlparse(url).path.strip("/")
    query = urlparse(url).query
    clean_label = " ".join((link_text or "").split())

    if not path and not query:
        return f"{company_name} Official Website"
    if path == "blog" and "page=" in query:
        return f"{company_name} Blog ({query.replace('=', ' ').title()})"
    if clean_label and clean_label.lower() not in {"read more", "learn more", "click here", "home"}:
        if path.startswith("blog/"):
            return f"Blog: {clean_label[:120]}"
        return f"{company_name} - {clean_label[:120]}"
    slug = path.split("/")[-1].replace("_", " ").replace("-", " ").title()
    return f"{company_name} - {slug}" if slug else f"{company_name} Official Website"


def _extract_website_candidates(company_name: str, website: str) -> list[dict]:
    """Crawl the company's live website (and blog/sitemap if present) for real links."""
    candidates: list[dict] = []
    base_url = normalize_url(website)
    if not base_url:
        return candidates

    base_netloc = urlparse(base_url).netloc
    candidates.append(
        {
            "name": f"{company_name} Official Website",
            "url": base_url,
            "category": "Official Website",
            "reason": "Official company website homepage and primary entry point.",
        }
    )

    visited_hubs = set()
    hubs_to_scan = [base_url]

    # Check robots.txt for any declared sitemaps without assuming URLs exist
    try:
        robots_url = f"{urlparse(base_url).scheme}://{base_netloc}/robots.txt"
        rob = requests.get(robots_url, headers=DEFAULT_HEADERS, timeout=6)
        if rob.status_code == 200 and "sitemap:" in rob.text.lower():
            for line in rob.text.splitlines():
                if line.lower().startswith("sitemap:"):
                    sm_url = line.split(":", 1)[1].strip()
                    sm_resp = requests.get(sm_url, headers=DEFAULT_HEADERS, timeout=8)
                    if sm_resp.status_code == 200 and "<urlset" in sm_resp.text:
                        root = ET.fromstring(sm_resp.text)
                        for loc in root.iter():
                            if loc.tag.endswith("loc") and loc.text:
                                norm_loc = normalize_url(loc.text)
                                cat, reason = _classify_internal_url(norm_loc, "")
                                candidates.append(
                                    {
                                        "name": _format_page_name(company_name, norm_loc, ""),
                                        "url": norm_loc,
                                        "category": cat,
                                        "reason": reason,
                                    }
                                )
    except (requests.RequestException, ET.ParseError):
        pass

    # Scan homepage first, then discovered blog/news hubs (up to 4 pages)
    while hubs_to_scan and len(visited_hubs) < 4:
        hub = hubs_to_scan.pop(0)
        if hub in visited_hubs:
            continue
        visited_hubs.add(hub)

        try:
            resp = requests.get(hub, headers=DEFAULT_HEADERS, timeout=10, allow_redirects=True)
            if resp.status_code != 200 or "text/html" not in resp.headers.get("Content-Type", "").lower():
                continue
        except requests.RequestException:
            continue

        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup.find_all("a", href=True):
            href = (tag.get("href") or "").strip()
            if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue

            abs_url = normalize_url(urljoin(resp.url, href))
            parsed = urlparse(abs_url)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                continue

            link_text = tag.get_text(" ", strip=True)
            host_lower = parsed.netloc.lower()

            if _is_same_site(abs_url, base_netloc):
                if parsed.path.lower().rstrip("/") == "/blog" and "page=" in parsed.query:
                    continue
                cat, reason = _classify_internal_url(abs_url, link_text)
                candidates.append(
                    {
                        "name": _format_page_name(company_name, abs_url, link_text),
                        "url": abs_url,
                        "category": cat,
                        "reason": reason,
                        "_has_label": bool(link_text and link_text.lower() not in {"read more", "learn more", "click here", "home"}),
                    }
                )
                # Queue blog/news listing pages linked from the site itself
                if parsed.path.lower().rstrip("/") in ("/blog", "/news", "/announcements") and abs_url not in visited_hubs:
                    hubs_to_scan.append(abs_url)
            elif any(soc in host_lower for soc in SOCIAL_DOMAINS):
                platform = next(s.split(".")[0].title() for s in SOCIAL_DOMAINS if s in host_lower)
                candidates.append(
                    {
                        "name": f"{company_name} on {platform}",
                        "url": abs_url,
                        "category": "Social Media",
                        "reason": f"Official {platform} profile linked directly from {company_name}'s website.",
                    }
                )

    return candidates


def _fetch_free_news_candidates(company_name: str, industry: str) -> list[dict]:
    """Query free Google News RSS for relevant company/industry news articles."""
    candidates: list[dict] = []
    queries = [f'"{company_name}"']
    if industry:
        queries.append(f'"{company_name}" {industry}')
    if "meetuniversity" in company_name.lower() or "education" in industry.lower():
        queries.append("study abroad India admissions")

    for query in queries[:2]:
        rss_url = (
            "https://news.google.com/rss/search?"
            f"q={requests.utils.quote(query)}&hl=en-IN&gl=IN&ceid=IN:en"
        )
        try:
            resp = requests.get(rss_url, headers=DEFAULT_HEADERS, timeout=8)
            if resp.status_code != 200:
                continue
            feed = feedparser.parse(resp.text)
            for entry in feed.entries[:5]:
                title = (entry.get("title") or "").strip()
                link = normalize_url(entry.get("link") or "")
                source_meta = entry.get("source", {})
                source_href = normalize_url(source_meta.get("href") or "") if isinstance(source_meta, dict) else ""
                source_title = source_meta.get("title") if isinstance(source_meta, dict) else ""
                # Prefer the publisher's root site when Google News RSS gives an opaque redirect link
                target_url = source_href or link
                if not target_url:
                    continue
                candidates.append(
                    {
                        "name": source_title or title[:100],
                        "url": target_url,
                        "category": "News",
                        "reason": f"News publication covering topics related to {company_name} ({title[:90]}).",
                    }
                )
        except requests.RequestException:
            continue

    return candidates


def _utc_now_naive() -> datetime:
    """Return current naive UTC timestamp compatible with SQLAlchemy DateTime columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def verify_source(url: str, timeout: int = 10) -> dict:
    """Verify live HTTP availability of a URL using free HTTP GET requests."""
    checked_at = _utc_now_naive()
    clean_url = normalize_url(url)
    parsed = urlparse(clean_url)

    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return {
            "url": clean_url or url,
            "final_url": "",
            "status": "Not Verified",
            "status_code": None,
            "content_type": "",
            "last_checked": checked_at,
            "error": "Invalid HTTP/HTTPS URL",
        }

    try:
        response = requests.get(
            clean_url,
            timeout=timeout,
            headers=DEFAULT_HEADERS,
            allow_redirects=True,
            stream=True,
        )
        content_type = response.headers.get("Content-Type", "")
        snippet = ""
        if "text/html" in content_type.lower():
            try:
                chunk = next(response.iter_content(chunk_size=16384), b"")
                snippet = chunk.decode("utf-8", errors="ignore").lower()
            except Exception:
                snippet = ""
        response.close()

        is_soft_blocked = any(
            f"<title>{marker}" in snippet or f"<title>\n{marker}" in snippet
            for marker in BLOCKED_TITLE_MARKERS
        )
        is_verified = response.status_code == 200 and not is_soft_blocked

        return {
            "url": clean_url,
            "final_url": normalize_url(response.url),
            "status": "Verified" if is_verified else "Not Verified",
            "status_code": response.status_code,
            "content_type": content_type.split(";")[0].strip(),
            "last_checked": checked_at,
        }

    except requests.RequestException as exc:
        return {
            "url": clean_url,
            "final_url": "",
            "status": "Not Verified",
            "status_code": None,
            "content_type": "",
            "last_checked": checked_at,
            "error": str(exc),
        }


def discover_sources(
    company_name: str,
    website: str,
    industry: str = "",
    verify: bool = True,
    max_workers: int = 8,
) -> list[dict]:
    """Discover genuine public sources for a company and verify HTTP availability."""
    raw_candidates: list[dict] = []
    raw_candidates.extend(_extract_website_candidates(company_name, website))

    company_key = company_name.lower().replace(" ", "")
    website_lower = (website or "").lower()
    is_meetuniversity = "meetuniversity" in company_key or "meetuniversity.com" in website_lower

    if is_meetuniversity:
        raw_candidates.extend(MEETUNIVERSITY_EXTERNAL_CANDIDATES)
        raw_candidates.extend(EDUCATION_INDUSTRY_CANDIDATES)
    elif any(kw in (industry or "").lower() for kw in ("edu", "university", "study", "edtech")):
        raw_candidates.extend(EDUCATION_INDUSTRY_CANDIDATES)

    raw_candidates.extend(_fetch_free_news_candidates(company_name, industry or ""))

    # Deduplicate candidates by normalized URL while preferring descriptive link labels
    deduped_map: dict[str, dict] = {}
    for item in raw_candidates:
        norm = normalize_url(item.get("url", ""))
        if not norm:
            continue
        cleaned = {
            "name": item["name"].strip(),
            "url": norm,
            "category": item["category"],
            "reason": item["reason"],
            "_has_label": item.get("_has_label", True),
        }
        existing = deduped_map.get(norm)
        if existing is None or (not existing["_has_label"] and cleaned["_has_label"]):
            deduped_map[norm] = cleaned

    deduped: list[dict] = [
        {
            "name": v["name"],
            "url": v["url"],
            "category": v["category"],
            "reason": v["reason"],
        }
        for v in deduped_map.values()
    ]

    if not verify:
        return deduped

    # Verify HTTP availability concurrently and recommend only reachable sources
    verified_results: list[dict] = []
    seen_final_urls: set[str] = set()

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_map = {
            executor.submit(verify_source, item["url"]): idx
            for idx, item in enumerate(deduped)
        }
        check_results: dict[int, dict] = {}
        for future in as_completed(future_map):
            idx = future_map[future]
            try:
                check_results[idx] = future.result()
            except Exception as exc:
                check_results[idx] = {
                    "url": deduped[idx]["url"],
                    "final_url": "",
                    "status": "Not Verified",
                    "status_code": None,
                    "content_type": "",
                    "last_checked": _utc_now_naive(),
                    "error": str(exc),
                }

    for idx, item in enumerate(deduped):
        check = check_results[idx]
        if check["status"] != "Verified":
            continue
        canonical = check["final_url"] or item["url"]
        if canonical in seen_final_urls:
            continue
        seen_final_urls.add(canonical)

        verified_results.append(
            {
                "name": item["name"],
                "url": item["url"],
                "final_url": canonical,
                "category": item["category"],
                "reason": item["reason"],
                "verification_status": check["status"],
                "status_code": check["status_code"],
                "content_type": check["content_type"],
                "last_checked": check["last_checked"],
            }
        )

    return verified_results


if __name__ == "__main__":
    discovered = discover_sources(
        company_name="MeetUniversity",
        website="https://www.meetuniversity.com",
        industry="Education",
    )
    print(f"Total verified sources discovered: {len(discovered)}")
    for src in discovered:
        print(
            f"[{src['category']}] {src['name']} | {src['url']} | "
            f"{src['verification_status']} ({src['status_code']}) | {src['last_checked']}"
        )
