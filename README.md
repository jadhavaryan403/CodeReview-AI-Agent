# CodeReview AI

## You need
Python 3.12, Node.js 20+, a Groq API key, and optionally a GitHub token.

## 1. Backend (terminal 1)

    cd backend
    python -m venv .venv
    source .venv/bin/activate          # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env               # Windows: copy .env.example .env
    python -c "import secrets; print(secrets.token_hex(32))"

Edit `.env`: SECRET_KEY (the value just printed), LLM_API_KEY, LLM_MODEL
(a Groq model with tool calling), GITHUB_TOKEN (needed only to publish or to
raise rate limits). Then:

    uvicorn app.main:app --reload

API docs: http://localhost:8000/docs

## 2. Frontend (terminal 2)

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173, click "Create owner account", then "New review".
Only one account can be created.

## 3. Tests

    cd backend
    pytest

## Demo
Put `backend/samples/buggy.py` into a test repository through a pull request
and review that PR.

## Notes
- Redacted code and review findings go to Groq. Redaction can miss secrets.
- The score (100 minus 25/15/7/3 per validated issue) is an estimate.
- Keep it on your own machine: there is no rate limiting.

## Not implemented yet
Agent selection and review settings, incremental review, dependency context
retrieval, token tracking, rate limiting, full live progress stages, category,
file and status filters, the review_issues table, per-user accounts, the full
test list and deployment instructions.
