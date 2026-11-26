
from modules.hf_model import ask_ai


def analyze_signal(title, content, evidence_url):

    prompt = f"""
You are an expert company intelligence analyst.

Analyze the following collected company information.

TITLE:
{title}

CONTENT:
{content[:3000]}

EVIDENCE URL:
{evidence_url}

Classify this information into exactly ONE category:

1. Business Model
2. Products & Services
3. Competitors & Market Position
4. Strategic Goals & Challenges

Also evaluate:

Impact: High, Medium, or Low
Urgency: High, Medium, or Low
Priority: High, Medium, or Low

IMPORTANT RULES:
- Use only facts supported by the provided content.
- Do not invent company information.
- Do not assume competitors or financial details.
- If information is insufficient, clearly mention it.
- Keep the analysis concise.

OUTPUT FORMAT:

Category: 
Summary:
Impact:
Urgency:
Priority:
Evidence:
"""

    result = ask_ai(prompt)

    return {
        "title": title,
        "analysis": result,
        "evidence_url": evidence_url
    }


if __name__ == "__main__":

    test_result = analyze_signal(
        title="MeetUniversity Services",
        content="MeetUniversity helps students with university selection, applications, visa assistance and scholarships.",
        evidence_url="https://www.meetuniversity.com"
    )

    print("\n===== SIGNAL STACK ANALYSIS =====")
    print("Title:", test_result["title"])
    print(test_result["analysis"])
    print("Evidence:", test_result["evidence_url"])

