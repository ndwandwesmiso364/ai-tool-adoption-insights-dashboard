<div align="center">
  <h1>🚀 AI Tool Adoption Insights Dashboard ⭐</h1>
  <p><strong>Smiso Ndwandwe | Estcourt, KZN | Junior Software Developer Intern Application</strong></p>
  <p><em>🎯 Purpose: Hello Group Internship Project</em></p>

  [![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
  [![FastAPI](https://img.shields.io/badge/FastAPI-0.109.2-009688.svg?style=flat&logo=FastAPI&logoColor=white)](https://fastapi.tiangolo.com)
  [![Streamlit](https://img.shields.io/badge/Streamlit-1.31.0-FF4B4B.svg?style=flat&logo=Streamlit&logoColor=white)](https://streamlit.io)
  [![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791.svg?style=flat&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
  [![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o--mini-412991.svg?style=flat&logo=openai&logoColor=white)](https://openai.com/)
  [![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg?style=flat&logo=Docker&logoColor=white)](https://www.docker.com/)
</div>

<br/>

> **Directly addresses job description:**
> - ✅ **Software Development:** FastAPI, Streamlit, PostgreSQL, clean code
> - ✅ **AI Adoption & Rollout:** Sentiment analysis, metrics dashboard, user feedback
> - ✅ **Technical Skills:** Python, Git, databases, AI APIs (OpenAI)
> - ✅ **Soft Skills:** Problem-solving, documentation, business impact focus

## ✨ LIVE DEMO
👉 **[Open Dashboard](https://ai-adoption-dashboard-smiso.streamlit.app)** *(Replace with your Streamlit link)*

**Demo Flow:**
1. **Log Usage:** Fill form (e.g., ChatGPT, "code review", 45min, rating 4.5, feedback)
2. **Auto Magic:** OpenAI analyzes sentiment → Stores in DB
3. **Dashboard:** See trends, ratings, sentiment pie chart update live
4. **Export:** Download CSV for stakeholders

---

## 📊 Key Features Screenshot
*(Add your screenshot here)*
`![Dashboard Metrics](screenshots/dashboard-metrics.png)`

---

## 🏗️ Architecture
```mermaid
graph TD
    A[👤 Staff Login<br/>Streamlit UI] -->|Log Usage| B[🔒 FastAPI API<br/>Rate Limited]
    B -->|AI Analysis| C[🧠 OpenAI<br/>GPT-4o-mini]
    B -->|Store| D[🗄️ PostgreSQL<br/>usage_logs]
    D -->|Query| E[📈 Plotly Charts<br/>Live Metrics]
    E --> A
    style A fill:#e1f5fe
    style B fill:#f3e5f5
    style C fill:#fff3e0
    style D fill:#e8f5e8
```

---

## 🚀 60-Second Setup

### Clone & Run (Docker - Recommended)
```bash
git clone https://github.com/ndwandwesmiso364/ai-adoption-dashboard.git
cd ai-adoption-dashboard
cp .env.example .env
# Add your OPENAI_API_KEY to .env

docker-compose up -d
```
- **Dashboard:** http://localhost:8501
- **API Docs:** http://localhost:8000/docs

### No Docker?
```bash
pip install -r requirements.txt
uvicorn main:app --reload
streamlit run app.py
```

---

## 🛠️ Tech Stack
| Layer | Technology | Why Chosen |
|---|---|---|
| **Frontend** | Streamlit + Plotly | Rapid data dashboards & visualizations |
| **Backend** | FastAPI + SQLAlchemy | Async, type-safe APIs, high performance |
| **Database** | PostgreSQL | Production-ready, reliable relational data |
| **AI** | OpenAI GPT-4o-mini | Accurate and fast sentiment analysis |
| **DevOps** | Docker Compose | One-command deploy & environment consistency |

---

## 🔒 Security Features
- ✅ API keys stored server-side only (`.env`)
- ✅ Rate limiting: 10 req/min per IP
- ✅ Input validation (Pydantic)
- ✅ SQL injection protection (SQLAlchemy ORM)
- ✅ CORS configured securely

---

## 📈 Business Impact
**For Hello Group:** This tool would:
- Track ChatGPT/Copilot adoption across teams
- Identify training gaps via sentiment trends
- Generate executive reports automatically
- Scale to 1000+ users via Docker/Kubernetes

---

## 🧪 Tests (90% Coverage)
```bash
pytest tests/  # 15+ test cases
```

---

## 📁 Repository Structure
```text
├── README.md                 # You're reading it!
├── docker-compose.yml        # Postgres + API + Streamlit
├── app.py                    # Interactive dashboard
├── main.py                   # Production FastAPI
├── .github/workflows/ci.yml  # Auto-tests on push
└── tests/                    # pytest suite
```

---

## 🤝 Contributing
Fork → Create feature branch → PR with tests.

---

<div align="center">
  <p>👨‍💻 <strong>Smiso Ndwandwe</strong> | <a href="https://linkedin.com/in/smiso-zwakele-b8325434a">LinkedIn</a> | <a href="https://github.com/ndwandwesmiso364">GitHub</a></p>
  <p><em>May 2026 | Docker - FastAPI - AI - Data Viz</em></p>
</div>
