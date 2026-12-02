# BuildSense AI

AI-powered construction project and material procurement intelligence system for CA-4.

## Stack

- Frontend: React + Vite
- Backend: Python + FastAPI
- Database: MongoDB
- AI gateway: OpenAI, Google Gemini, and Groq/Llama adapters
- Validation: Pydantic
- Deployment: ByteXL Nimbus (required); Render can be used as an additional mirror

## Local setup

1. Create `backend/.env` from `backend/.env.example` and provide MongoDB and provider credentials.
2. Install backend dependencies: `pip install -r backend/requirements.txt`.
3. Run the API: `uvicorn app.main:app --reload --app-dir backend`.
4. Install frontend dependencies: `npm install --prefix frontend`.
5. Run the UI: `npm run dev --prefix frontend`.

The API intentionally keeps provider credentials server-side. MongoDB is required for persistent records and audit evidence in deployed environments. Set `DEMO_MODE=true` only for local UI development without external services; demo mode is visibly labeled and never reports a failed persistence operation as successful.

## CA-4 evidence

The evaluation scenario definitions are in `backend/app/evaluation_cases.py`. Each workflow run stores the input, expected behavior, stage results, model/provider decisions, validation attempts, business-rule decision, cost estimate, and audit events. Use the API's `/api/evaluations/cases` and `/api/runs/{run_id}` endpoints to collect evidence for the final report.
