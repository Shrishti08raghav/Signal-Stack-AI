
import requests
import socket
import ipaddress
from urllib.parse import urlparse
from bs4 import BeautifulSoup


def validate_website(url):
    """Allow only publicly accessible HTTP/HTTPS websites."""

    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Enter a valid HTTP or HTTPS website URL.")

    if parsed.username or parsed.password:
        raise ValueError("Website URLs containing credentials are not allowed.")

    try:
        addresses = socket.getaddrinfo(
            parsed.hostname, None, type=socket.SOCK_STREAM
        )
        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])
            if not ip.is_global:
                raise ValueError("Private or local websites are not allowed.")
    except socket.gaierror:
        raise ValueError("Website domain could not be resolved.")

    return url


def identify_industry(text):
    """Basic keyword-based industry estimation."""

    text = text.lower()

    industries = {
        "Education": ["education", "university", "student", "learning", "school"],
        "E-commerce": ["shopping", "ecommerce", "products", "online store"],
        "Healthcare": ["healthcare", "hospital", "medical", "doctor"],
        "Technology": ["software", "technology", "artificial intelligence", "AI"],
        "Automobile": ["automobile", "electric vehicle", "cars", "automotive"],
        "Finance": ["banking", "finance", "investment", "financial"]
    }

    for industry, keywords in industries.items():
        if any(keyword in text for keyword in keywords):
            return industry

    return "Not identified"


def research_company(website):

    website = validate_website(website)

    headers = {
        "User-Agent": "SignalStackResearch/1.0"
    }

    response = requests.get(
        website,
        headers=headers,
        timeout=15,
        allow_redirects=False
    )

    if response.status_code in (301, 302, 303, 307, 308):
        raise ValueError(
            "Website redirected. Use its final official HTTPS URL."
        )

    response.raise_for_status()

    if "text/html" not in response.headers.get("Content-Type", ""):
        raise ValueError("The provided URL does not contain an HTML page.")

    if len(response.content) > 3_000_000:
        raise ValueError("Website page is too large to process.")

    soup = BeautifulSoup(response.text, "html.parser")

    # Remove unnecessary elements
    for tag in soup(["script", "style", "nav", "footer", "noscript"]):
        tag.decompose()

    # Extract title
    title = soup.title.get_text(strip=True) if soup.title else ""

    # Extract meta description
    meta = soup.find("meta", attrs={"name": "description"})
    description = meta.get("content", "").strip() if meta else ""

    # Extract headings
    headings = [
        h.get_text(" ", strip=True)
        for h in soup.find_all(["h1", "h2", "h3"])
    ]

    # Extract paragraph content
    paragraphs = [
        p.get_text(" ", strip=True)
        for p in soup.find_all("p")
        if p.get_text(strip=True)
    ]

    # Combine extracted content
    content = " ".join(paragraphs)

    research_text = " ".join([
        title,
        description,
        " ".join(headings),
        content
    ])

    # Estimate industry
    industry = identify_industry(research_text)

    return {
        "title": title,
        "description": description,
        "industry": industry,
        "headings": headings[:20],
        "content": content[:5000],
        "website": website
    }

