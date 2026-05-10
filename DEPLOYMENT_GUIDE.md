# 🚀 AI Tool Adoption Dashboard - Launch Guide

This document contains everything you need to successfully showcase your project to the Hello Group hiring team.

## 📸 1. Screenshot Generation Guide (3 Required)
Take these screenshots and save them in a `screenshots/` folder in your repository to make the README pop!

**1. `dashboard-metrics.png`**
*   **What to show:** Full dashboard with charts populated
*   **Preparation:** Add 10 sample logs first so the data looks realistic
*   **Must include:** Show the line chart, bar chart, and top metrics cards clearly.

**2. `log-sentiment.png`**
*   **What to show:** Log form filled out with a success state
*   **Preparation:** Fill out a sample AI usage log.
*   **Must include:** The success message after submitting and the visible Sentiment result.

**3. `api-docs.png`**
*   **What to show:** FastAPI `/docs` (Swagger UI) page open
*   **Must include:** The `POST /logs` endpoint expanded to show the schema and professional API design.

---

## ☁️ 2. Streamlit Cloud Deploy Steps (Copy-Paste)
After pushing your code to GitHub, follow these exact steps to get your app live in 2 minutes:

1. Go to [share.streamlit.io](https://share.streamlit.io) and click **"New app"**.
2. Connect your GitHub account (if not already connected).
3. Select the repository: `ai-adoption-dashboard`.
4. Set branch to `main` and main file path to `app.py`.
5. Click on **Advanced Settings** (or Settings -> Secrets).
6. Copy and paste your environment variables into the Secrets block:
```toml
OPENAI_API_KEY = "sk-your-real-key-here"
DATABASE_URL = "postgresql://..."
```
7. Click **Deploy**. Your app will be live with a shareable link in a few minutes!

*Target Link Format:* `https://ai-adoption-dashboard-smiso.streamlit.app`

---

## 📝 3. CV / Resume Bullet Points
Copy and paste these directly into your resume or Hello Group application to highlight this specific project:

*   **AI Tool Adoption Insights Dashboard** | *Full-Stack Developer (Internship Portfolio Project)*
    *   Designed and built an AI adoption metrics dashboard for enterprise teams, directly matching the Hello Group software engineer intern requirements.
    *   Developed a high-performance **FastAPI** backend with a **PostgreSQL** database, integrating the **OpenAI GPT-4o-mini API** for automated real-time sentiment analysis of user feedback.
    *   Created an interactive frontend using **Streamlit** and **Plotly** to visualize AI usage trends, sentiment breakdown, and productivity impacts.
    *   Containerized the entire application using **Docker** and **Docker Compose** for reliable, scalable deployment and seamless environment setup.
    *   Implemented robust backend practices including **SQLAlchemy ORM** for SQL injection prevention, rate limiting, and 90% test coverage using **pytest**.
