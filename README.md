# CareerPilot Pro — Personalized Education & Career Advisor

CareerPilot Pro is a student-focused web application built with **FastAPI, SQLite, HTML, CSS and vanilla JavaScript**. It helps learners explore possible careers, understand skill gaps, create a practical learning roadmap and prepare for study and job opportunities.

## What works in this project

- **Login and sign-up:** accounts are stored in SQLite; passwords are salted PBKDF2-HMAC-SHA256 hashes, never plaintext. A signed session cookie keeps the student logged in, and the dashboard redirects to login when not authenticated.
- **Separate student profile:** each account has its own education, interests, career target, skills, goals, language preference and profile photo.
- **Career Explorer:** transparent skill-overlap matching across technology and non-technology pathways. It displays skills matched, skills to develop and project ideas.
- **Learning Roadmap:** generates a four-week plan from the student's chosen career and profile skills, including foundations, practice, a project and preparation steps.
- **Practice Lab:** curated MCQs across multiple topics and levels, with scoring, explanations and per-account quiz history.
- **Study Hub:** links to established/official learning resources. Verify fees, eligibility and deadlines at the provider.
- **Resume Studio:** reads TXT, text-based PDF and DOCX files; identifies known skill keywords and common resume sections and offers improvement suggestions.
- **Mock Interview:** role-related prompts, optional camera/microphone recording in the browser, local recording download and per-account saved notes.
- **Study Assistant:** attempts to use local Ollama (`llama3.2`) when available; if it is unavailable, built-in guidance remains available.
- **Dashboard and progress:** quick links, activity indicators, career matches and quiz history.
- **REST API:** interactive docs at `/docs`; health check at `/api/health`.

## Windows setup

**Recommended:** Python 3.11 or newer.

1. Extract the ZIP and open the `CareerPilot_Pro` folder in VS Code.
2. Double-click `start_windows.bat`, or use the commands below in PowerShell:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

If PowerShell blocks activation, skip activation and use `.venv\Scripts\python.exe -m pip install -r requirements.txt`, then `.venv\Scripts\python.exe -m uvicorn main:app --reload`.

3. Open **http://127.0.0.1:8000/**. The first visit redirects to `/login`.
4. Create an account and then use the dashboard.
5. API documentation: **http://127.0.0.1:8000/docs** (API endpoints other than health/auth require a login session).
6. Stop the server with `Ctrl+C` in the terminal.

The database `careerpilot.db` and uploaded files are created locally at first run. Keep the database and `uploads` private if they contain student or resume data.

## Important project configuration

For a local college demo, the app has a default session signing key. Before any public deployment, set a unique secret key in the environment (for example, `CAREERPILOT_SECRET_KEY`) and configure HTTPS, secure cookies, CSRF protection, rate limiting, backups, privacy/retention controls, logging and deployment-specific settings. Do not use the local demo configuration as-is for a public production service.

Optional local AI assistant:

1. Install Ollama from its official site.
2. Pull the model: `ollama pull llama3.2`
3. Keep Ollama running. If it is not available, the assistant uses built-in guidance rather than failing completely.

Camera and microphone features work on `localhost` or HTTPS and require browser permission. Resume analysis is heuristic and may not extract text from scanned/image-only PDFs.

## How the recommendations work

Career matching is a **transparent rule-based skill-overlap score**, not a trained or validated machine-learning prediction and not a guarantee of admission, salary, placement or job success. The roadmap is generated from the selected target career and skills listed in the profile. Add accurate skills and a realistic target role to improve relevance. For major education/career decisions, consult mentors and official course/licensing requirements.

Resume feedback is a keyword/section checklist, not a real ATS score. The assistant's offline fallback is template guidance, not generative AI. Ollama can provide open-ended local responses when installed and running.

## Suggested demo flow for college/interviews

1. Sign up with a demo account and show the personalized dashboard.
2. Complete My Profile: education, interests, target career and known skills.
3. Open Career Explorer and explain the matched/missing skill list.
4. Open Learning Roadmap and explain the weekly activities and project.
5. Complete a short Practice Lab quiz and show the saved progress.
6. Upload a sample resume with no personal contact details and review the suggestions.
7. Demonstrate Study Hub and role-specific Mock Interview questions.
8. Explain the rule-based algorithm honestly and discuss how real student feedback and validated outcome data could improve future versions.

## Technology stack

- Frontend: HTML5, CSS3, vanilla JavaScript
- Backend: FastAPI, Uvicorn, Pydantic
- Database: SQLite
- Authentication: signed session cookie and PBKDF2 password hashing
- Resume parsing: `pypdf`, `python-docx`
- Optional AI: local Ollama `llama3.2`
