
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from urllib.parse import urlparse


def crawl_website(url):

    print("\nStarting Web Crawler...", flush=True)

    try:
        # Step 1: Validate URL
        parsed_url = urlparse(url)

        if parsed_url.scheme not in ["http", "https"] or not parsed_url.hostname:
            return {"error": "Invalid website URL"}

        # Step 2: Send request
        print("Connecting to website...", flush=True)

        response = requests.get(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0"
            },
            timeout=(5, 15),
            allow_redirects=True
        )

        print("HTTP Status:", response.status_code, flush=True)

        if response.status_code != 200:
            return {"error": f"Website returned HTTP {response.status_code}"}

        # Step 3: Check content type
        content_type = response.headers.get("Content-Type", "")

        print("Content Type:", content_type, flush=True)

        if "text/html" not in content_type.lower():
            return {"error": "Website did not return HTML content"}

        # Step 4: Check response size
        if len(response.content) > 2 * 1024 * 1024:
            return {"error": "Website content is too large"}

        print("Response Size:", len(response.content), "bytes", flush=True)

        # Step 5: Decode HTML
        response.encoding = response.apparent_encoding or "utf-8"

        soup = BeautifulSoup(response.text, "html.parser")

        # Step 6: Remove unnecessary HTML elements
        for tag in soup(["script", "style", "nav", "footer", "noscript"]):
            tag.decompose()

        # Step 7: Extract title
        title = (
            soup.title.get_text(strip=True)
            if soup.title
            else "No title found"
        )

        # Step 8: Extract paragraphs
        paragraphs = []

        for paragraph in soup.find_all("p"):
            text = paragraph.get_text(" ", strip=True)

            if text:
                paragraphs.append(text)

        page_content = "\n".join(paragraphs)

        # Step 9: Return collected data
        if not page_content.strip():
            return {
                "error": "No readable paragraph content found. Website may use JavaScript rendering.",
                "title": title,
                "evidence_url": response.url
            }

        print("Content extracted successfully!", flush=True)

        return {
            "title": title,
            "content": page_content,
            "evidence_url": response.url,
            "collected_at": datetime.now(timezone.utc).isoformat(),
            "status": "Success"
        }

    except requests.Timeout:
        return {"error": "Website request timed out"}

    except requests.RequestException as e:
        return {"error": f"Request failed: {str(e)}"}

    except Exception as e:
        return {"error": f"Unexpected error: {str(e)}"}


# Testing
if __name__ == "__main__":

    test_url = "https://www.meetuniversity.com"

    result = crawl_website(test_url)

    print("\n========== CRAWLER RESULT ==========")

    if "error" in result:
        print("Status: Failed")
        print("Error:", result["error"])

        if "title" in result:
            print("Title:", result["title"])

    else:
        print("Status:", result["status"])
        print("Title:", result["title"])
        print("Evidence URL:", result["evidence_url"])
        print("Collected At:", result["collected_at"])

        print("\nExtracted Content:")
        print(result["content"][:2000])

    print("\n========== END ==========")
