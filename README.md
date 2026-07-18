# PharmaGuard AI

PharmaGuard AI is a drug-interaction risk intelligence platform that combines deterministic medication safety rules with real-world FAERS pharmacovigilance signal detection. It is designed for clinical decision support—not diagnosis or a replacement for a pharmacist or prescriber.

## Architecture

- `backend/`: FastAPI, PostgreSQL/SQLAlchemy, FAERS client, signal analytics, OCR and MCP server.
- `frontend/`: Next.js App Router dashboard with Tailwind, Framer Motion, dark mode and accessible data visualizations.
- `docker-compose.yml`: local PostgreSQL, Redis, API, web and MCP services.

## Quick start

```bash
cp .env.example .env
docker compose up --build
```

Open `http://localhost:3000`; the API documentation is at `http://localhost:8000/docs`.

## Clinical safety

Scores are statistical signals from spontaneous reports and may be biased by under-reporting, duplicate reports, confounding and reporting trends. Every screen labels results as decision support and asks the user to verify high-risk findings with a clinician/pharmacist.

## Deployment

The included `nitrostack.yaml`, Dockerfiles, health checks and GitHub Actions workflow are ready to adapt to a NitroStack AI project. Set secrets in the deployment platform rather than committing `.env`.
