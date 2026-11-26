
from modules.hf_model import ask_ai


def generate_interview_questions(
    company_name,
    website,
    description,
    industry
):
    """
    Generate 10 company-specific adaptive interview questions
    using the local Hugging Face language model.
    """

    prompt = f"""
You are a professional company intelligence researcher.

COMPANY DETAILS:

Company Name: {company_name}
Website: {website}
Description: {description}
Industry: {industry}

TASK:
Generate exactly 10 unique interview questions to understand
this company deeply.

COVER THESE FOUR SIGNAL STACK CATEGORIES:

1. Business Model
2. Products and Services
3. Competitors and Market Position
4. Strategic Goals and Challenges

IMPORTANT RULES:

- Generate exactly 10 questions.
- Generate ONLY questions.
- Do not provide answers or explanations.
- Questions must be specific to the company.
- Avoid repetitive and generic questions.
- Do not assume facts that are not provided.
- Ask about missing information wherever necessary.
- Number questions from 1 to 10.
- Use simple professional English.

OUTPUT FORMAT:

1. Question
2. Question
3. Question
4. Question
5. Question
6. Question
7. Question
8. Question
9. Question
10. Question
"""

    response = ask_ai(prompt)

    return response


# Test the module independently
if __name__ == "__main__":

    questions = generate_interview_questions(
        company_name="MeetUniversity",
        website="https://www.meetuniversity.com",
        description=(
            "An education platform helping students "
            "explore higher education opportunities."
        ),
        industry="Education"
    )

    print("\n" + "=" * 50)
    print("ADAPTIVE AI INTERVIEW")
    print("=" * 50)

    print(questions)

    print("\n" + "=" * 50)
