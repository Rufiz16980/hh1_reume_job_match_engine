#  HH.ru Resume Job Match Engine

A full-stack **AI-powered job matching platform** that analyzes resumes, searches job listings from HH.ru, ranks them using NLP-based similarity scoring, and presents them in an interactive dashboard built with **FastAPI + Streamlit + Kafka + Redis**.

---

##  Overview

This project implements an end-to-end resume-to-job matching engine.  
It includes:

- **Backend (FastAPI)** for data ingestion, matching logic, and persistence  
- **Frontend (Streamlit)** for user interaction and visualization  
- **Search & Match Pipelines** that run NLP-based similarity ranking  
- **Kafka + Redis** integration for event logging and caching  
- **Local storage** for saved jobs and parsed resumes

---

##  Tech Stack

| Layer | Technology |
|-------|-------------|
| **Frontend** | Streamlit |
| **Backend API** | FastAPI |
| **Data Pipelines** | Python, Pandas, PySpark |
| **Matching Engine** | NLP (spaCy, Transformers, scikit-learn) |
| **Event Messaging** | Apache Kafka |
| **Caching / Queue** | Redis |
| **Logging** | Kafka + JSON structured logs |
| **Database Layer** | SQLAlchemy + Alembic | (not operational for now, relies on fallback mechanism to use local directories)
---

##  Local Setup Instructions

### 1. Clone Repository

```bash
git clone https://github.com/Rufiz16980/hh1_resume_job_match_engine.git
cd hh1_resume_job_match_engine
````

### 2\. Create and Activate Virtual Environment

```bash
python -m venv venv
venv\Scripts\activate    # on Windows
```

### 3\. Install Requirements

```bash
pip install -r requirements.txt
```

> Note: `spacy` will install automatically.  
> To use the English model, you may need to run:
> 
> ```bash
> python -m spacy download en_core_web_md
> ```

* * *

▶️ Running the Application Locally
----------------------------------

Make sure you start **all four services**:

### 1\. FastAPI Backend

```bash
uvicorn app.main:app --reload
```

### 2\. Streamlit Frontend

```bash
streamlit run app/app.py
```

### 3\. Redis Server

```bash
redis-server
```

### 4\. Kafka Server

```bash
cd /d F:\kafka\kafka_2.13-4.1.1  (in my case)
bin\windows\kafka-server-start.bat config\broker.properties
```

Then open the **Streamlit web app** in your browser (default: http://localhost:8501).

* * *

Features
-----------

**Resume Parsing:** Upload and extract skills, education, and experience
**Job Search:** Automatically query HH.ru job listings
**Matching Engine:** NLP-based similarity scoring and ranking
**Saved Jobs:** Save and manage preferred job listings
**Kafka Event Logging:** All user actions are logged for analytics
**Real-Time Dashboard:** Dynamic Streamlit interface with full CRUD support

* * *

Development Notes
--------------------

*   The app currently runs **manually** via local commands.
*   Docker and Docker Compose configurations are **not yet finalized**.
*   CI/CD pipeline (GitHub Actions or Jenkins) is **planned but pending**.
*   Redis and Kafka must be running manually before launching the app.
*   Kafka events are stored locally or in the configured topic for analytics.

* * *

Directory Structure
----------------------

```
resume_matcher/
│
├── app/
│   ├── main.py                 # FastAPI entry point
│   ├── routes/                 # API endpoints
│   ├── pages/                  # Streamlit frontend pages
│   ├── services/               # Job, match, and search services
│   ├── utils/                  # Helpers and config
│   └── db/                     # SQLAlchemy ORM and migrations
│
├── data_pipeline/
│   ├── matcher/                # Matching logic and feature extraction
│   ├── searcher/               # Job search and normalization
│   └── data/                   # Parsed resumes, cached search results
│
├── requirements.txt
├── .gitignore
└── README.md
```

* * *

Planned Improvements
-----------------------
* **Docker Compose** setup for FastAPI, Streamlit, Redis, and Kafka
* CI/CD with GitHub Actions


* * *

License
----------
This project currently has **no license** assigned for now,.  
* * *
