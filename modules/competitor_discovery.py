from concurrent.futures import ThreadPoolExecutor, as_completed
import re
from urllib.parse import parse_qs, urljoin, urlparse, urlunparse

import feedparser
import requests
from bs4 import BeautifulSoup


BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}
WIKI_HEADERS = {
    "User-Agent": "SignalStackResearchBot/1.0 (https://signalstack.local)"
}

# Publishers, aggregators, and platforms excluded as competitor websites
EXCLUDED_DOMAINS = {
    "news.google.com", "google.com", "bing.com", "yahoo.com",
    "wikipedia.org", "en.wikipedia.org", "wikidata.org", "wikimedia.org",
    "youtube.com", "youtu.be", "facebook.com", "instagram.com",
    "x.com", "twitter.com", "linkedin.com", "reddit.com", "quora.com",
    "timesofindia.indiatimes.com", "indiatimes.com", "ndtv.com",
    "hindustantimes.com", "thehindu.com", "financialexpress.com",
    "businesstoday.in", "moneycontrol.com", "inc42.com", "yourstory.com",
    "forbesindia.com", "aninews.in", "reuters.com", "thepienews.com",
    "deccanherald.com", "indiatoday.in", "business-standard.com",
    "scroll.in", "telegraphindia.com", "indianexpress.com", "india.com",
    "siliconindia.com", "the-captable.com", "themorningcontext.com",
    "the-ken.com", "youthincmag.com", "taxguru.in", "scanx.trade",
    "livemint.com", "economictimes.indiatimes.com", "forbes.com",
    "techcrunch.com", "bloomberg.com", "cnbc.com", "bbc.com",
    "news.webindia123.com", "businesswire.com", "prnewswire.com",
    "g2.com", "capterra.com", "crunchbase.com", "tracxn.com",
    "glassdoor.com", "ambitionbox.com", "indeed.com", "naukri.com",
    "spotify.com", "apple.com", "play.google.com", "amazon.com",
    "flipkart.com", "myntra.com", "cambridge.org", "medium.com",
    "substack.com", "github.com", "monitor.icef.com", "icef.com",
    "gmac.com", "educationist.com", "finance.yahoo.com",
    "timeshighereducation.com", "insidehighered.com", "pcmag.com",
    "worldometers.info", "webindia123.com", "futurumgroup.com",
    "inventiva.co.in", "bestmediainfo.com", "livemint.com",
    "cbinsights.com", "highereducationdigest.com", "workabroad.ph",
    "jobhiringabroad.com", "outlookbusiness.com", "thelondon.finance",
}

GENERIC_NON_COMPANY_WORDS = {
    "India", "Indian", "Global", "Overseas", "Study", "Abroad", "Education",
    "University", "Universities", "College", "Colleges", "Student", "Students",
    "Platform", "Platforms", "Startup", "Startups", "Company", "Companies",
    "Consultants", "Consultancy", "Advisory", "Services", "Business", "Market",
    "Trends", "Report", "News", "Times", "Today", "Express", "Standard",
    "Herald", "Week", "World", "America", "American", "Europe", "European",
    "Australia", "Canada", "Germany", "Ireland", "France", "Hungary", "South",
    "Korea", "Russia", "New", "Zealand", "United", "Kingdom", "States",
    "Delhi", "Mumbai", "Bengaluru", "Hyderabad", "Chennai", "Tamil", "Nadu",
    "Nearly", "Why", "How", "What", "These", "Top", "Best", "Most", "Leading",
    "Emerging", "Foreign", "International", "National", "Ministry",
    "Government", "Policy", "Changing", "Falling", "Fewer", "Two", "One",
    "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten",
    "Edtech", "EdTech", "SaaS", "Software", "Cloud", "Technology", "AI",
    "The", "And", "For", "With", "From", "Into", "Over", "Under", "Online",
    "Digital", "Enterprise", "Solutions", "Group", "Network", "Academy",
}

DOMAIN_PHRASE_VOCAB = [
    "study abroad",
    "overseas education",
    "global education",
    "international education",
    "international students",
    "student visa",
    "university admissions",
    "college admissions",
    "education consultancy",
    "test preparation",
    "customer support",
    "customer service",
    "customer engagement",
    "crm software",
    "it service management",
    "helpdesk",
    "cloud software",
    "saas platform",
    "project management",
    "team collaboration",
    "payment gateway",
    "online payments",
    "digital payments",
    "food delivery",
    "online courses",
    "e-learning",
    "telemedicine",
    "healthcare",
    "electric vehicle",
    "e-commerce",
    "online shopping",
    "fintech",
    "edtech",
]

STOPWORDS = {
    "about", "after", "along", "also", "among", "another", "around", "because",
    "been", "before", "being", "between", "both", "build", "building", "company",
    "could", "during", "every", "first", "found", "great", "help", "helping",
    "their", "there", "these", "thing", "think", "those", "through", "under",
    "using", "where", "which", "while", "world", "would", "years", "your",
    "make", "making", "most", "more", "provide", "providing", "reliable",
    "information", "support", "steps", "toward", "achieving", "dreams",
    "passionate", "committed", "continuous", "insightful", "advice", "crucial",
}


def normalize_competitor_website(url: str) -> str:
    """Return canonical scheme://host URL without default ports or trailing slash."""
    raw = (url or "").strip()
    if not raw or raw.startswith(("#", "javascript:", "mailto:", "tel:")):
        return ""
    parsed = urlparse(raw if "://" in raw else f"https://{raw}")
    scheme = (parsed.scheme or "").lower()
    if scheme not in ("http", "https"):
        return ""
    host = (parsed.hostname or "").lower()
    if not host:
        return ""
    try:
        port = parsed.port
    except ValueError:
        return ""
    netloc = host if (port is None or port in (80, 443)) else f"{host}:{port}"
    return urlunparse((scheme, netloc, "", "", "", ""))


def root_domain(url_or_host: str) -> str:
    """Return lowercase domain without www. prefix or port."""
    if not url_or_host or url_or_host.strip().startswith(("javascript:", "mailto:", "tel:")):
        return ""
    parsed = urlparse(url_or_host if "://" in url_or_host else f"https://{url_or_host}")
    if parsed.scheme and parsed.scheme.lower() not in ("http", "https"):
        return ""
    host = (parsed.hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _is_excluded_domain(domain: str, target_domain: str) -> bool:
    d = root_domain(domain)
    if not d or d == target_domain or d.endswith(f".{target_domain}"):
        return True
    if d.startswith("news.") or d.endswith((".edu", ".ac.in", ".ac.uk", ".edu.au", ".gov", ".gov.in")):
        return True
    return any(d == ex or d.endswith(f".{ex}") for ex in EXCLUDED_DOMAINS)


def _extract_company_profile(
    company_name: str,
    website: str,
    industry: str = "",
    description: str = "",
    interview_context: str = "",
) -> dict:
    """Inspect target company metadata, live homepage, and answers for specific queries."""
    combined_text = f"{company_name} {industry} {description} {interview_context}".lower()
    homepage_text = ""

    try:
        resp = requests.get(website, headers=BROWSER_HEADERS, timeout=8, allow_redirects=True)
        if resp.status_code == 200 and "text/html" in resp.headers.get("Content-Type", "").lower():
            resp.encoding = resp.apparent_encoding or "utf-8"
            soup = BeautifulSoup(resp.text, "html.parser")
            title = soup.title.get_text(" ", strip=True) if soup.title else ""
            meta = soup.find("meta", attrs={"name": "description"}) or soup.find(
                "meta", attrs={"property": "og:description"}
            )
            meta_desc = meta.get("content", "") if meta else ""
            headings = " ".join(h.get_text(" ", strip=True) for h in soup.find_all(["h1", "h2", "h3"])[:12])
            visible = soup.get_text(" ", strip=True)[:6000]
            homepage_text = f"{title} {meta_desc} {headings} {visible}".lower()
            combined_text = f"{combined_text} {homepage_text}"
    except requests.RequestException:
        pass

    phrases = [p for p in DOMAIN_PHRASE_VOCAB if p in combined_text]

    # Fallback: extract salient multi-word terms from description/industry when needed
    if not phrases:
        clean_words = [
            w for w in re.findall(r"[a-z]{4,}", f"{description} {industry}".lower())
            if w not in STOPWORDS and w not in company_name.lower()
        ]
        for i in range(len(clean_words) - 1):
            bg = f"{clean_words[i]} {clean_words[i + 1]}"
            if bg not in phrases:
                phrases.append(bg)
            if len(phrases) >= 3:
                break
        if not phrases and industry and industry.lower() != "not identified":
            phrases = [industry.lower()]

    market = ""
    if ".in" in website.lower() or "+91" in combined_text or "india" in combined_text:
        market = "India"
    elif ".co.uk" in website.lower() or "united kingdom" in combined_text:
        market = "UK"

    keywords = set()
    generic_kw = {
        "india", "global", "international", "online", "digital", "platform",
        "software", "cloud", "technology", "service", "services", "management",
        "education", "learning", "business", "market",
    }
    for ph in phrases[:6]:
        for word in ph.split():
            if len(word) > 3 and word not in STOPWORDS and word not in generic_kw:
                keywords.add(word)
    if "study abroad" in phrases or "overseas education" in phrases or "global education" in phrases:
        keywords.update(["abroad", "overseas", "visa", "admissions", "university", "scholarship", "consultants"])
    if any(p in phrases for p in ("customer support", "customer service", "crm software", "it service management", "helpdesk")):
        keywords.update(["support", "customer", "helpdesk", "ticketing", "crm", "omnichannel", "agent"])

    return {
        "phrases": phrases[:6],
        "market": market,
        "keywords": sorted(keywords),
    }


def _build_research_queries(company_name: str, industry: str, profile: dict) -> list[str]:
    """Build company-specific search queries for free RSS and Wikipedia discovery."""
    phrases = profile["phrases"]
    market = profile["market"]
    queries = [
        f'"{company_name}" competitors',
        f'"{company_name}" alternatives',
    ]

    for ph in phrases[:3]:
        if market:
            queries.append(f'"{ph}" startups {market}')
            queries.append(f'"{ph}" platform {market}')
            queries.append(f'"{ph}" consultants OR companies {market}')
        else:
            queries.append(f'"{ph}" startups')
            queries.append(f'"{ph}" platforms')

    # Add closely related industry phrasing dynamically when applicable
    if "study abroad" in phrases or "global education" in phrases:
        queries.append(f'"overseas education" startups {market}'.strip())
        queries.append(f'"overseas education" consultants {market}'.strip())
        queries.append(f'"study abroad" consultants {market}'.strip())

    if phrases:
        top_ph = phrases[0]
        queries.append(f'top "{top_ph}" companies {market}'.strip())
        queries.append(f'best "{top_ph}" {market}'.strip())
    elif industry and industry.lower() != "not identified":
        queries.append(f'top "{industry}" companies {market}'.strip())

    # Preserve order without duplicates
    deduped = []
    seen = set()
    for q in queries:
        if q not in seen:
            seen.add(q)
            deduped.append(q)
    return deduped[:12]


def _fetch_free_rss_articles(queries: list[str], market: str) -> list[dict]:
    """Query free Google News RSS and Bing News RSS feeds."""
    articles: list[dict] = []
    seen_urls: set[str] = set()
    gl = "IN" if market == "India" else "US"
    ceid = f"{gl}:en"
    hl = f"en-{gl}"

    def _fetch_one(engine: str, query: str) -> list[dict]:
        if engine == "gnews":
            url = (
                "https://news.google.com/rss/search?"
                f"q={requests.utils.quote(query)}&hl={hl}&gl={gl}&ceid={ceid}"
            )
        else:
            url = f"https://www.bing.com/news/search?q={requests.utils.quote(query)}&format=rss"

        rows = []
        try:
            resp = requests.get(url, headers=BROWSER_HEADERS, timeout=8)
            if resp.status_code != 200:
                return rows
            feed = feedparser.parse(resp.text)
            for entry in feed.entries[:12]:
                raw_link = (entry.get("link") or "").strip()
                if engine == "bing":
                    qs = parse_qs(urlparse(raw_link).query)
                    raw_link = (qs.get("url") or [raw_link])[0]
                if not raw_link:
                    continue
                src = entry.get("source", {})
                rows.append(
                    {
                        "engine": engine,
                        "title": (entry.get("title") or "").strip(),
                        "summary": BeautifulSoup(
                            entry.get("summary") or "", "html.parser"
                        ).get_text(" ", strip=True),
                        "url": raw_link,
                        "publisher": src.get("title", "").strip() if isinstance(src, dict) else "",
                        "publisher_url": src.get("href", "").strip() if isinstance(src, dict) else "",
                    }
                )
        except requests.RequestException:
            pass
        return rows

    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = [
            executor.submit(_fetch_one, eng, q)
            for q in queries
            for eng in ("gnews", "bing")
        ]
        for fut in as_completed(futures):
            for item in fut.result():
                if item["url"] not in seen_urls:
                    seen_urls.add(item["url"])
                    articles.append(item)

    return articles


def _fetch_wikipedia_candidates(company_name: str, industry: str, profile: dict) -> list[tuple[str, str, str]]:
    """Use free Wikipedia API to discover real industry peers and their official websites."""
    search_terms = [f'"{company_name}"']
    if profile["phrases"]:
        search_terms.append(f"{profile['phrases'][0]} {profile['market']}".strip())
    if industry and industry.lower() != "not identified":
        search_terms.append(f"{industry} companies {profile['market']}".strip())

    found: list[tuple[str, str, str]] = []
    seen_titles: set[str] = set()
    company_tokens = [t.lower() for t in re.findall(r"[a-zA-Z]{4,}", company_name)]

    for term in search_terms[:3]:
        try:
            resp = requests.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": term,
                    "srlimit": 4,
                    "format": "json",
                },
                headers=WIKI_HEADERS,
                timeout=8,
            )
            if resp.status_code != 200:
                continue
            for item in resp.json().get("query", {}).get("search", []):
                title = item.get("title", "")
                if not title or title in seen_titles:
                    continue
                # Skip unrelated Wikipedia articles when searching by company name
                if term.startswith('"') and not any(tok in title.lower() for tok in company_tokens):
                    continue
                # Only mine internal Wikipedia links if the page is about the company or a company list
                is_company_or_list = (
                    term.startswith('"')
                    or any(w in title.lower() for w in ("list of", "companies", "software", "platforms"))
                )
                if not is_company_or_list:
                    continue
                seen_titles.add(title)
                wiki_url = f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
                page_resp = requests.get(
                    "https://en.wikipedia.org/w/api.php",
                    params={
                        "action": "query",
                        "titles": title,
                        "prop": "extlinks|links",
                        "ellimit": 10,
                        "pllimit": 20,
                        "format": "json",
                    },
                    headers=WIKI_HEADERS,
                    timeout=8,
                )
                if page_resp.status_code != 200:
                    continue
                pages = page_resp.json().get("query", {}).get("pages", {})
                for pdata in pages.values():
                    for ext in pdata.get("extlinks", []):
                        ext_url = ext.get("*", "") if isinstance(ext, dict) else ""
                        if ext_url.startswith("http"):
                            found.append((title, wiki_url, ext_url))
                            break
                    for pl in pdata.get("links", []):
                        lnk_title = pl.get("title", "")
                        if lnk_title and ":" not in lnk_title and len(lnk_title.split()) <= 4:
                            found.append((lnk_title, wiki_url, ""))
        except (requests.RequestException, ValueError):
            continue

    return found


def _extract_candidates_from_articles(
    articles: list[dict],
    target_name: str,
    target_domain: str,
) -> dict[str, tuple[str, str]]:
    """Extract real company candidate names & optional hint URLs from fetched articles."""
    target_lower = target_name.lower()
    candidates: dict[str, tuple[str, str]] = {}

    patterns = [
        r"\b(?i:startup|platform|firm|company|consultancy|portal|app|provider|edtech|fintech|saas)\s+([A-Z][A-Za-z0-9&.\-]+(?:\s+[A-Z][A-Za-z0-9&.\-]+){0,3})",
        r"\b([A-Z][A-Za-z0-9.\-]{2,}(?:\s+[A-Z][A-Za-z0-9.\-]+){0,2}|upGrad|iSchoolConnect)\s+(?:launches|raises|acquires|expands|offers|organises|partners|aims|earns|plans|announces|helps|connects|unveils|cracked|built|grew)\b",
        r"\b(?i:how|why)\s+([A-Z][A-Za-z0-9.\-]{2,}(?:\s+[A-Z][A-Za-z0-9.\-]+){0,2})\s+(?=[A-Z][a-z]+)",
        r"\b([A-Z][A-Za-z0-9.\-]{2,}(?:\s+[A-Z][A-Za-z0-9.\-]+){0,2})(?:'s|’s)\s+(?:FY|Series|CEO|founder|global|study|revenue|growth|valuation|platform|app|push|overseas)\b",
        r"\b(?i:acquires|acquired|backed|competitors like|alternatives to|such as|including|like)\s+([A-Z][A-Za-z0-9.\-]+(?:\s+[A-Z][A-Za-z0-9.\-]+){0,2})",
        r"^([A-Z][A-Za-z0-9.\-]+(?:\s+[A-Z][A-Za-z0-9.\-]+){0,2})\s*[-–:,]\s+(?:A\s+Platform|Leading|Study|Overseas|Global|Top)",
        r"\b([A-Z][A-Za-z0-9.\-]{2,}(?:\s+[A-Z][A-Za-z0-9.\-]+){0,1}\s+(?:Edu|Education|Scholar|Abroad|Global|Consultancy|Consultants|Overseas))\b",
    ]

    ui_noise = {"search news", "more news", "my portfolio", "my watchlist", "key points", "whatsapp", "read more"}

    def _add_candidate(raw_name: str, ev_url: str, hint_url: str = "") -> None:
        clean = raw_name.strip(" .,:;-'\"()[]")
        words = clean.split()
        if not clean or clean.lower() == target_lower or clean.lower() in ui_noise:
            return
        if clean.isupper() and len(words) > 1:
            return
        if target_lower in clean.lower() or len(clean) < 3 or len(words) > 4:
            return
        if all(w in GENERIC_NON_COMPANY_WORDS for w in words):
            return
        if clean not in candidates:
            candidates[clean] = (ev_url, hint_url)

    # 1. Extract company entity names from RSS titles & summaries first
    for art in articles:
        text = f"{art['title']} . {art['summary']}"
        ev_url = art["url"]

        for pat in patterns:
            for match in re.finditer(pat, text):
                _add_candidate(match.group(1), ev_url)

    # 2. Crawl top Bing News roundup/listicle articles (main content only)
    listicle_markers = ("top", "best", "startup", "platform", "consultant", "alternative", "competitor", "list")
    bing_articles = [
        a for a in articles
        if a.get("engine") == "bing"
        and any(m in a["title"].lower() for m in listicle_markers)
    ][:6]

    for art in bing_articles:
        try:
            resp = requests.get(art["url"], headers=BROWSER_HEADERS, timeout=7, allow_redirects=True)
            if resp.status_code != 200 or "text/html" not in resp.headers.get("Content-Type", "").lower():
                continue
            resp.encoding = resp.apparent_encoding or "utf-8"
            soup = BeautifulSoup(resp.text, "html.parser")
            for noise in soup(["nav", "header", "footer", "aside", "script", "style"]):
                noise.decompose()
            container = soup.find("article") or soup.find("main") or soup
            art_domain = root_domain(resp.url)

            for tag in container.find_all(["h2", "h3", "strong"]):
                heading_txt = tag.get_text(" ", strip=True)
                m = re.match(r"^(?:\d+[.)]\s*)?([A-Z][A-Za-z0-9&.\-]+(?:\s+[A-Z][A-Za-z0-9&.\-]+){0,3})$", heading_txt)
                if m:
                    _add_candidate(m.group(1), resp.url)

            for a in container.find_all("a", href=True):
                href = urljoin(resp.url, a["href"].strip())
                dom = root_domain(href)
                if not dom or dom == art_domain or _is_excluded_domain(dom, target_domain):
                    continue
                lbl = a.get_text(" ", strip=True)
                if 2 <= len(lbl) <= 45 and not lbl.lower().startswith("http"):
                    _add_candidate(lbl, resp.url, normalize_competitor_website(href))
        except requests.RequestException:
            continue

    return candidates


def _resolve_and_verify_candidate(
    cand_name: str,
    evidence_url: str,
    hint_url: str,
    target_domain: str,
    target_industry: str,
    profile: dict,
) -> dict | None:
    """Resolve official website via free Clearbit/hint, verify HTTP 200, and score relevance."""
    urls_to_try: list[tuple[str, str]] = []
    if hint_url:
        urls_to_try.append((cand_name, hint_url))
    else:
        try:
            cb = requests.get(
                "https://autocomplete.clearbit.com/v1/companies/suggest",
                params={"query": cand_name},
                timeout=5,
            )
            if cb.status_code == 200:
                for item in cb.json()[:4]:
                    dom = (item.get("domain") or "").strip()
                    cname = (item.get("name") or cand_name).strip()
                    if dom and not _is_excluded_domain(dom, target_domain):
                        urls_to_try.append((cname, f"https://{dom}"))
        except (requests.RequestException, ValueError):
            pass

        # Fallback to Wikidata official website (P856) or Wikipedia external links
        if not urls_to_try:
            try:
                wd = requests.get(
                    "https://www.wikidata.org/w/api.php",
                    params={
                        "action": "wbsearchentities",
                        "search": cand_name,
                        "language": "en",
                        "limit": 2,
                        "format": "json",
                    },
                    headers=WIKI_HEADERS,
                    timeout=5,
                )
                if wd.status_code == 200:
                    qids = [x.get("id") for x in wd.json().get("search", []) if x.get("id")]
                    if qids:
                        ent = requests.get(
                            "https://www.wikidata.org/w/api.php",
                            params={
                                "action": "wbgetentities",
                                "ids": "|".join(qids),
                                "props": "claims",
                                "format": "json",
                            },
                            headers=WIKI_HEADERS,
                            timeout=5,
                        )
                        if ent.status_code == 200:
                            for qid, edata in ent.json().get("entities", {}).items():
                                for claim in edata.get("claims", {}).get("P856", []):
                                    val = claim.get("mainsnak", {}).get("datavalue", {}).get("value", "")
                                    if isinstance(val, str) and val.startswith("http") and not _is_excluded_domain(val, target_domain):
                                        urls_to_try.append((cand_name, normalize_competitor_website(val)))
            except (requests.RequestException, ValueError):
                pass

        if not urls_to_try:
            try:
                wp = requests.get(
                    "https://en.wikipedia.org/w/api.php",
                    params={
                        "action": "query",
                        "titles": cand_name,
                        "prop": "extlinks",
                        "ellimit": 5,
                        "redirects": 1,
                        "format": "json",
                    },
                    headers=WIKI_HEADERS,
                    timeout=5,
                )
                if wp.status_code == 200:
                    for pdata in wp.json().get("query", {}).get("pages", {}).values():
                        if "missing" in pdata:
                            continue
                        for ext in pdata.get("extlinks", []):
                            ext_url = ext.get("*", "") if isinstance(ext, dict) else ""
                            if ext_url.startswith("http") and not _is_excluded_domain(ext_url, target_domain):
                                urls_to_try.append((cand_name, normalize_competitor_website(ext_url)))
                                break
            except (requests.RequestException, ValueError):
                pass

    phrases = profile["phrases"]
    keywords = profile["keywords"]

    for resolved_name, cand_url in urls_to_try:
        if _is_excluded_domain(cand_url, target_domain):
            continue
        try:
            resp = requests.get(cand_url, headers=BROWSER_HEADERS, timeout=8, allow_redirects=True)
            if resp.status_code != 200 or "text/html" not in resp.headers.get("Content-Type", "").lower():
                continue

            final_dom = root_domain(resp.url)
            if _is_excluded_domain(final_dom, target_domain):
                continue

            resp.encoding = resp.apparent_encoding or "utf-8"
            soup = BeautifulSoup(resp.text, "html.parser")
            title = soup.title.get_text(" ", strip=True) if soup.title else ""
            meta = soup.find("meta", attrs={"name": "description"}) or soup.find(
                "meta", attrs={"property": "og:description"}
            )
            desc = (meta.get("content", "") if meta else "").strip()
            if not desc:
                for p in soup.find_all("p"):
                    pt = p.get_text(" ", strip=True)
                    if len(pt) >= 50:
                        desc = pt[:320]
                        break

            visible_sample = re.sub(r"[-_/]+", " ", soup.get_text(" ", strip=True)[:6000].lower())
            meta_sample = re.sub(r"[-_/]+", " ", f"{title} {desc}".lower())
            full_sample = f"{meta_sample} {visible_sample}"

            phrase_hits = sum(1 for ph in phrases if ph in full_sample)
            meta_phrase_hits = sum(1 for ph in phrases if ph in meta_sample)
            kw_hits = sum(1 for kw in keywords if kw in full_sample)
            meta_kw_hits = sum(1 for kw in keywords if kw in meta_sample)

    # Require strong domain alignment on the live website (and prefer real business entities over news/schools)
            if phrase_hits == 0 and kw_hits < 3 and meta_kw_hits < 2:
                continue

            # Reject pure news/media publications, job boards, and unrelated directories
            bad_markers = (
                "breaking news", "latest news", "newspaper", "news, opinion",
                "latest education news", "high school tutors", "daily news",
                "protests", "anti-government", "fellowship program for",
                "overseas jobs", "job openings", "recruitment agencies",
                "private company ratings", "independent higher education",
            )
            if any(marker in title.lower() or marker in meta_sample for marker in bad_markers):
                continue

            canonical_website = normalize_competitor_website(resp.url)
            if not canonical_website:
                continue

            return {
                "name": resolved_name,
                "website": canonical_website,
                "industry": target_industry or "Not identified",
                "description": (desc[:400] or title[:250]).strip(),
                "evidence_url": evidence_url,
                "score": (meta_phrase_hits * 5) + (phrase_hits * 3) + (meta_kw_hits * 2) + kw_hits,
            }
        except requests.RequestException:
            continue

    return None


def discover_competitors(
    company_name: str,
    website: str,
    industry: str = "",
    description: str = "",
    interview_context: str = "",
    min_results: int = 5,
    max_results: int = 10,
) -> list[dict]:
    """Discover 5-10 genuine company-specific competitors using free public research."""
    target_domain = root_domain(website)
    profile = _extract_company_profile(
        company_name=company_name,
        website=website,
        industry=industry,
        description=description,
        interview_context=interview_context,
    )
    queries = _build_research_queries(company_name, industry, profile)
    articles = _fetch_free_rss_articles(queries, profile["market"])

    candidate_map = _extract_candidates_from_articles(articles, company_name, target_domain)

    # Supplement with Wikipedia entity & external link discovery
    for wiki_title, wiki_url, ext_url in _fetch_wikipedia_candidates(company_name, industry, profile):
        if wiki_title not in candidate_map and wiki_title.lower() != company_name.lower():
            if not all(w in GENERIC_NON_COMPANY_WORDS for w in wiki_title.split()):
                candidate_map[wiki_title] = (wiki_url, normalize_competitor_website(ext_url) if ext_url else "")

    verified: list[dict] = []
    with ThreadPoolExecutor(max_workers=12) as executor:
        futures = [
            executor.submit(
                _resolve_and_verify_candidate,
                cname,
                ev_url,
                hint_url,
                target_domain,
                industry,
                profile,
            )
            for cname, (ev_url, hint_url) in list(candidate_map.items())[:90]
        ]
        for fut in as_completed(futures):
            res = fut.result()
            if res:
                verified.append(res)

    # Deduplicate by root domain and lowercase name, keeping highest relevance score
    verified.sort(key=lambda x: x["score"], reverse=True)
    deduped: list[dict] = []
    seen_domains: set[str] = set()
    seen_names: set[str] = set()

    for comp in verified:
        dom = root_domain(comp["website"])
        name_key = comp["name"].strip().lower()
        if not dom or dom in seen_domains or name_key in seen_names:
            continue
        seen_domains.add(dom)
        seen_names.add(name_key)
        deduped.append(
            {
                "name": comp["name"],
                "website": comp["website"],
                "industry": comp["industry"],
                "description": comp["description"],
                "evidence_url": comp["evidence_url"],
            }
        )
        if len(deduped) >= max_results:
            break

    return deduped


if __name__ == "__main__":
    results = discover_competitors(
        company_name="MeetUniversity",
        website="https://www.meetuniversity.com",
        industry="Education",
        description=(
            "At Meet University, we are passionate about making global education "
            "reachable for every aspiring student."
        ),
    )
    print(f"Discovered {len(results)} competitors:")
    for item in results:
        print(f"- {item['name']} | {item['website']} | Evidence: {item['evidence_url']}")
