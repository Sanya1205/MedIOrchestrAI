# MediOrchestrAI

**A Trustworthy Multi-Agent AI Framework for Real-Time Hospital-Wide Decision Making**  
*Dataset-Agnostic Hospital AI Experimentation Platform*

[![Vercel Deployment](https://img.shields.io/badge/Deployed%20on-Vercel-black?style=for-the-badge&logo=vercel)](https://med-i-orchestr-ai-baoz.vercel.app)
[![Live Demo](https://img.shields.io/badge/Live%20Platform-Online-success?style=for-the-badge)](https://med-i-orchestr-ai-baoz.vercel.app)

> 🌐 **Live URL**: [https://med-i-orchestr-ai-baoz.vercel.app](https://med-i-orchestr-ai-baoz.vercel.app)

> **Research Simulation Prototype — Not for Clinical Use.** Every scoring rule, agent, safety check, and RL environment in this repository is transparent, deterministic (or explicitly-documented-synthetic) code written for this project. None of it is a validated clinical tool, and nothing displays a fabricated number.

MediOrchestrAI is a dataset-agnostic, research-grade hospital decision-support experimentation platform built on **Django REST Framework, PostgreSQL, and React**.

---

## Key Features

- **Dataset-Agnostic Engine**: Supports CSV, XLS, XLSX, and JSON files from synthetic, public (e.g. MIMIC-IV), de-identified real hospital, research, or custom healthcare datasets.
- **10-Step Dataset Research Workflow**: Upload -> Profile -> Privacy Scan -> Schema Detection -> Column Mapping -> Quality Report -> Agent Capability Matrix -> Experiment Setup -> Execution -> Baseline Comparison & Export Report.
- **Intelligent Schema Detection & Automatic Mapping**: Leverages synonym dictionaries, exact matching, fuzzy Levenshtein ratio, and value-pattern analysis with confidence scoring and manual review UI.
- **Privacy Scanner**: Automatically detects potential PII (names, emails, phone numbers, SSNs, MRNs, addresses, DOBs) and provides de-identification recommendations.
- **Agent Capability Engine**: Dynamically inspects mapped dataset fields and classifies platform capabilities (**FULLY SUPPORTED**, **PARTIALLY SUPPORTED**, **UNAVAILABLE**) without rejecting non-standard schemas.
- **5-Agent Multi-Agent System**: Dataset-aware Triage, Bed Allocation, Doctor Scheduling, Resource Management, and Multi-Agent Coordinator.
- **Deterministic Safety Engine**: Enforces rules SR-001 (Double Allocation), SR-002 (Critical Priority Escalation), SR-009 (Vitals Threshold Bypass), and SR-021 (Patient Privacy Masking).
- **Reinforcement Learning Engine**: Tabular Q-learning simulation environment over dataset-derived distributions (`w-c-i-d-r` state encoding) with advisory action recommendations.
- **Explainable AI (XAI)**: Feature-contribution breakdowns for triage decisions and prose decision rationale across all agents.
- **Baseline Comparison & Reproducibility**: Compares Proposed Multi-Agent System against Baseline 1 (Rule-Based) and Baseline 2 (Independent Agents) under fixed random seeds stored in PostgreSQL.

---

## Architecture

```
mediorchestrai/
├── backend/                  Django 5.x + Django REST Framework + PostgreSQL
│   ├── manage.py
│   ├── config/               Django settings, URLs, WSGI, ASGI
│   ├── apps/
│   │   ├── authentication/   JWT & cookie auth, hospital tenant isolation
│   │   ├── datasets/         Upload, profiler, privacy scanner, mapping, capabilities
│   │   ├── hospital/         Patients, Doctors, Nurses, Beds, Resources, Pharmacy
│   │   ├── agents/           Triage, Bed, Doctor, Resource, Coordinator
│   │   ├── simulation/       Scenario runners (Surge, Shortages, Crisis)
│   │   ├── reinforcement_learning/ Tabular Q-learning simulation
│   │   ├── safety/           Deterministic Safety Rules & decision logging
│   │   ├── explainability/   Mode A feature importance & summaries
│   │   ├── experiments/      Scenarios, Experiments, Results, Baselines
│   │   └── metrics/          Dynamic hospital performance metric calculators
│   ├── seed_data.py          Seed data generator for demo hospitals
│   └── tests/                Pytest / Django test suite & 10 test datasets
└── frontend/                 React 19 + Vite + TypeScript + Tailwind
    └── src/
        ├── api/              DRF API clients (datasets, experiments, auth, etc.)
        ├── pages/            DataIntegration (Dataset Center), Dashboard, Patients...
        └── stores/           Zustand auth store
```

---

## Environment Variables (.env)

```env
SECRET_KEY=django-insecure-dev-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=mediorchestrai
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432

CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

JWT_SECRET_KEY=dev-jwt-secret-change-me
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=7
```

---

## Quickstart Setup

### Backend (Python 3.11+)

```bash
cd backend
python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python seed_data.py
python manage.py runserver
```

Backend will run at http://localhost:8000 (Admin panel at `/admin`).

### Demo Credentials

```
Hospital A (CityCare Research Hospital):
  Login: admin@citycare.com
  Password: DemoPass123!

Hospital B (Metro General Simulation Center):
  Login: admin@metrogeneral.com
  Password: DemoPass123!
```

### Frontend (Node 20+)

```bash
cd frontend
npm install
npm run dev
```

Frontend will run at http://localhost:5173.

---

## Running Test Suite

```bash
cd backend
python manage.py test
```

Tests verify dataset uploads (CSV, XLSX, JSON), column mappings, privacy scanner PII detection, quality scoring, capability matrix reports across 10 sample datasets (`tests/test_datasets/`), multi-agent execution, safety rule enforcement, RL Q-learning, and experiment baseline comparisons.
