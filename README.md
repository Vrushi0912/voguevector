# 🌌 VogueVector

> **VogueVector** is a high-performance, AI-driven E-Commerce Price Intelligence, Stealth Scraper, and Comparison Engine. Built with a premium, dark-mode first, neo-glassmorphic aesthetic, it helps users combat choice paralysis, track price drops across 5 major e-commerce platforms in real-time, and run automated background price-alert workflows.

---

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![Next.js 15](https://img.shields.io/badge/Next.js%2015-000000?style=for-the-badge&logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![MongoDB](https://img.shields.io/badge/MongoDB-47A248?style=for-the-badge&logo=mongodb&logoColor=white)](https://www.mongodb.com/)
[![Redis](https://img.shields.io/badge/Redis-DC382D?style=for-the-badge&logo=redis&logoColor=white)](https://redis.io/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

---

## ✨ Features

- **🛒 5-Platform Price Parity**: Stealth scraper engine with bot-bypass capability for **Amazon**, **Flipkart**, **Myntra**, **Meesho**, and **Ajio**.
- **📈 90-Day Price Intelligence**: Interactive charts mapping historical price fluctuations using Recharts.
- **🔔 Automated Price Drop Alerts**: Scheduled scans with Celery background workers and Redis cache layers, delivering real-time alerts.
- **⚖️ Premium Comparison Engine**: Dynamic side-by-side product comparisons with custom scoring (Value-for-Money Index).
- **🎨 Stunning Neo-Glassmorphic UI**: Highly responsive UI built with Framer Motion, deep matte black finishes, vibrant accent glows, and smooth transitions.
- **⚡ Search Suggestion & Caching**: Auto-suggestions and instant search caching to keep retrieval times extremely low.

---

## 🏗️ Architecture

```mermaid
graph TD
    %% Frontend Subsystem
    subgraph Frontend [Next.js Client]
        UI[Next.js App / Tailwind / Framer Motion]
        Recharts[Interactive Price Charts]
        Compare[Dynamic Comparison Board]
    end

    %% API Subsystem
    subgraph Backend [FastAPI Server]
        API[FastAPI Gateway Router]
        Suggest[Auto-Suggestion Engine]
        Intel[Price Analytics Engine]
    end

    %% Storage & Cache
    subgraph Storage [Data & Caching]
        Mongo[(MongoDB: Products & Alerts)]
        Redis[(Redis: Session Cache & Queue)]
    end

    %% Automation Subsystem
    subgraph Worker [Celery Automation]
        Celery[Celery Task Scheduler]
        Playwright[Playwright Stealth Scraper]
        Notify[Email Alerts Engine]
    end

    %% Flow arrows
    UI <-->|JSON REST API| API
    API <-->|Read/Write| Mongo
    API <-->|Fast Cache| Redis
    Celery <-->|Message Broker| Redis
    Celery -->|Triggers Schedule| Playwright
    Playwright -->|Scrapes Web Data| ECom[Flipkart / Amazon / Myntra / Meesho / Ajio]
    Playwright -->|Upsert Raw Data| Mongo
    Celery -->|Alerts Triggered| Notify
```

---

## 🛠️ Technology Stack

| Component | Technology | Description |
| :--- | :--- | :--- |
| **Frontend** | **Next.js 15 (React 19)** | Production-grade App Router configuration. |
| **Styling** | **Tailwind CSS + Framer Motion** | Premium dark-mode design system with micro-animations. |
| **Backend** | **FastAPI (Python 3.11)** | High-throughput async REST API. |
| **Database** | **MongoDB (Motor ODM)** | Flexible document storage for multi-platform products. |
| **Task Queue** | **Celery + Redis** | Background worker system running asynchronous, scheduled re-scraping. |
| **Automation** | **Playwright + Edge/Chromium** | Stealth web crawler utilizing randomized request headers and user-agent emulation. |

---

## 📁 Repository Structure

```
voguevector/
├── backend/                   # FastAPI Backend
│   ├── app/
│   │   ├── api/               # API Router and Endpoints
│   │   ├── core/              # Config, Database and Security setups
│   │   ├── models/            # ODM/Pydantic schemas and database models
│   │   ├── services/          # Scrapers, caching, and business logic
│   │   │   └── scrapers/      # Individual platform crawlers
│   │   └── workers/           # Celery workers and alert dispatchers
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                  # Next.js Frontend
│   ├── src/
│   │   ├── app/               # Page routing & App layout
│   │   ├── components/        # Glassmorphic UI blocks, Price Charts
│   │   └── lib/               # API clients and utilities
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml         # Dev Environment (Mongo & Redis)
├── DESIGN.md                  # Comprehensive Design Guidelines
└── setup_and_run.ps1          # One-Click Setup & Launch Script (PowerShell)
```

---

## 🚀 One-Click Setup & Launch (Recommended)

VogueVector comes with a fully automated setup and launch PowerShell script that validates your environment (checking Python, Node.js, and Docker), spins up MongoDB and Redis in Docker containers, installs all dependencies (virtual environment, playwright browsers, npm packages), creates `.env` configurations, and launches all microservices in dedicated terminal windows.

1. Open **PowerShell** (preferably as **Administrator**).
2. Clone this repository and navigate to the project directory:
   ```powershell
   git clone <your-repo-url>
   cd voguevector
   ```
3. Run the master launcher script:
   ```powershell
   .\setup_and_run.ps1
   ```
4. Relax! The script will perform all steps and automatically open `http://localhost:3000` once the server is ready.

---

## 🔧 Manual Installation & Setup

If you prefer a manual setup, follow these steps:

### 1. Run Core Infrastructure (Docker)
Ensure Docker Desktop is running, then start MongoDB and Redis:
```bash
docker compose up -d mongo redis
```

### 2. Set Up the Backend
1. Navigate to the backend directory and create a virtual environment:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: .\venv\Scripts\Activate.ps1
   ```
2. Install Python dependencies and Playwright Chromium headless driver:
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```
3. Create a `.env` file in the `backend/` folder based on `.env.example`:
   ```env
   PROJECT_NAME="VogueVector"
   MONGODB_URL="mongodb://localhost:27017"
   DATABASE_NAME="voguevector_db"
   REDIS_URL="redis://localhost:6379/0"
   CELERY_BROKER_URL="redis://localhost:6379/0"
   CELERY_RESULT_BACKEND="redis://localhost:6379/0"
   JWT_SECRET_KEY="super_secret_dev_key"
   DEBUG=true
   ```
4. Run the FastAPI development server:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
5. Run the Celery task worker:
   ```bash
   celery -A app.workers.celery_worker worker --loglevel=info --pool=solo
   ```

### 3. Set Up the Frontend
1. Navigate to the frontend directory:
   ```bash
   cd ../frontend
   ```
2. Install package dependencies:
   ```bash
   npm install --legacy-peer-deps
   ```
3. Create a `.env.local` file:
   ```env
   NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
   ```
4. Launch the Next.js dev server:
   ```bash
   npm run dev
   ```

Open your browser and visit:
- **Frontend App**: `http://localhost:3000`
- **Interactive Backend API Docs**: `http://localhost:8000/docs`

---

## 🎨 Styling & Design Aesthetics

VogueVector adopts a **sophisticated dark-mode first design language** specified in [DESIGN.md](file:///DESIGN.md):
- **Background**: Deep Matte Black (`#0F0F13`)
- **Surfaces/Cards**: Elevated Sleek Slate (`#1A1A24`)
- **Primary Highlights**: Vivid Violet (`#8B5CF6`) for actions, and Neon Cyan (`#06B6D4`) for premium indices.
- **Accents**: Rose Pink (`#F43F5E`) for discount metrics and price tracking drops.

Check out the full design spec at [DESIGN.md](file:///DESIGN.md) to understand core animation parameters, cards grid design, and micro-interactions.

---

## 🔒 License & Disclaimer
This project is created for educational and search-intelligence research purposes. When scraping public websites, ensure compliance with their Terms of Service and apply polite crawler etiquette (e.g. rate limiting).
