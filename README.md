# 📊 Signal Stack
### Company Intelligence & Executive Briefing Engine

Signal Stack is an AI-powered company intelligence platform designed to collect, analyze, and organize business information from approved public sources. It transforms raw company information into structured intelligence signals and generates executive-ready Monday Morning Briefs.

The platform combines web crawling, AI-based analysis, source management, competitor research, and automated reporting in one place.

## 🚀 Key Features

- **Company Registration:** Register companies with their website, industry, and description.
- **Company Research:** Extract company information directly from official websites.
- **Adaptive AI Interview:** Generate 10 company-specific questions to understand business models, products, competitors, and strategic goals.
- **Source Discovery & Management:** Discover, verify, approve, reject, and manually add public information sources.
- **Web Crawler:** Collect actual information from approved websites and store evidence links.
- **Competitor Discovery:** Identify and manage relevant competitors.
- **Signal Stack Analysis:** Classify intelligence into four categories:
  - Business Model
  - Products & Services
  - Competitors & Market Position
  - Strategic Goals & Challenges
- **Monday Morning Brief:** Generate structured company intelligence reports.
- **Weekly Scheduler:** Automate weekly intelligence collection.
- **Monthly Source Health Audit:** Monitor the availability of approved sources.
- **Historical Records:** Store collected intelligence and generated reports in a database.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend development |
| Streamlit | User interface |
| Hugging Face Transformers | Local AI model |
| Qwen2.5-0.5B-Instruct | AI-powered analysis |
| Requests | HTTP requests |
| BeautifulSoup | Web content extraction |
| SQLite | Database |
| SQLAlchemy | Database management |
| APScheduler | Task automation |
| Pandas | Data processing |

## 🏗️ Project Architecture

```text
Signal-Stack/
│
├── app.py
├── requirements.txt
├── README.md
│
├── modules/
│   ├── company_research.py
│   ├── ai_interview.py
│   ├── hf_model.py
│   ├── source_discovery.py
│   ├── web_crawler.py
│   ├── signal_stack.py
│   ├── intelligence_analysis.py
│   ├── signal_ranking.py
│   └── brief_generator.py
│
├── database/
│   ├── db.py
│   └── models.py
│
├── monitoring/
│   ├── weekly_scheduler.py
│   ├── monthly_audit.py
│   └── audit_scheduler.py
│
├── uploads/
└── reports/
```

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Signal-Stack
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

### 3. Activate the Environment

**Windows:**

```powershell
venv\Scripts\activate
```

### 4. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Run the Application

```bash
streamlit run app.py
```

The application will open at:

```text
http://localhost:8501
```

## 🤖 AI Model

Signal Stack uses the locally executed **Qwen2.5-0.5B-Instruct** model through Hugging Face Transformers.

The model supports:
- Company-specific interview question generation
- Intelligence classification
- Business information summarization
- Executive briefing assistance

The model runs locally and does not require a paid AI API.

## 📅 Automation

Signal Stack includes scheduled background tasks:

- Weekly Intelligence Collection: Every Monday at 9:00 AM.
- Monthly Source Health Audit: Every month on the 1st at 9:00 AM.

Schedulers must remain running for automatic execution.

## 💾 Database

The application uses SQLite with SQLAlchemy ORM.

It stores:
- Company information
- Approved sources
- Intelligence signals
- Interview answers
- Generated reports

## 🔒 Cost & Privacy

- Uses free and open-source technologies.
- Uses a locally executed AI model.
- Does not require paid AI APIs.
- Stores application data in a local SQLite database.

## 🎯 Project Objective

The main objective of Signal Stack is to reduce manual company research by automating information collection, intelligence classification, competitor research, and executive reporting.

It helps users understand a company's business activities, market position, products, and strategic developments through structured, evidence-linked intelligence.

## 👩‍💻 Author

**Shrishti Raghav**

B.Tech – Artificial Intelligence & Data Science

[LinkedIn](https://www.linkedin.com/in/shrishti-raghav-679526369)

---

*Signal Stack – Turning Public Information into Business Intelligence.*