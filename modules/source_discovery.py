
from urllib.parse import urlparse


def discover_sources(company_name, website, industry):

    domain = urlparse(website).netloc

    sources = [
        {
            "name": f"{company_name} Official Website",
            "url": website,
            "category": "Company Information",
            "reason": "Official company information, products and services."
        },
        {
            "name": "Company Blog",
            "url": f"https://{domain}/blog",
            "category": "Business Updates",
            "reason": "Company announcements and latest updates."
        },
        {
            "name": "Company News",
            "url": f"https://{domain}/news",
            "category": "News",
            "reason": "News and important company developments."
        },
        {
            "name": "LinkedIn",
            "url": f"https://www.linkedin.com/company/{company_name.lower().replace(' ', '-')}/",
            "category": "Social Media",
            "reason": "Company activities, hiring and professional updates."
        }
    ]

    return sources


if __name__ == "__main__":

    result = discover_sources(
        company_name="MeetUniversity",
        website="https://www.meetuniversity.com",
        industry="Education"
    )

    for source in result:
        print("\nSource:", source["name"])
        print("URL:", source["url"])
        print("Category:", source["category"])
        print("Reason:", source["reason"])



import requests


def verify_source(url):
    try:
        response = requests.get(
            url,
            timeout=10,
            headers={"User-Agent": "Mozilla/5.0"},
            allow_redirects=True
        )

        return {
            "url": url,
            "status": "Verified" if response.status_code == 200 else "Not Verified",
            "status_code": response.status_code
        }

    except requests.RequestException as e:
        return {
            "url": url,
            "status": "Not Verified",
            "error": str(e)
        }


print("\n--- SOURCE VERIFICATION ---")

test_url = "https://www.meetuniversity.com"

result = verify_source(test_url)

print("URL:", result["url"])
print("Status:", result["status"])

if "status_code" in result:
    print("HTTP Code:", result["status_code"])

if "error" in result:
    print("Error:", result["error"])
