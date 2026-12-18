# CareerLens AI
### An intelligent, explainable student career-preparation application

CareerLens helps students compare their resumes with job profiles, identify skill gaps, plan what to learn, and practise interview questions. It is a local academic project, not a hiring platform or a real employer's ATS.

## Quick start (Windows / VS Code)

1. Extract the ZIP into a normal folder. Open the extracted `CareerLens_AI` folder in VS Code (File → Open Folder).
2. Install **Python 3.10 or newer** if you do not have it. Verify in the integrated terminal: `python --version` or `py -3 --version`. If installing on Windows, enable “Add Python to PATH.”
3. Run one command from the project folder:
   ```powershell
   python server.py
   ```
   Alternatively, use `py -3 server.py`, or double-click `run.bat`. The browser opens at **http://127.0.0.1:8000**. If it doesn't open automatically, enter the address yourself.
4. Use **Try the demo workspace** without registration, or create a local account.
5. For a quick demonstration, choose **Try a sample resume** and **Frontend Developer**. Click **Analyze resume**.
6. Stop the server with Ctrl+C.

No internet connection is required after Python and the project folder are available. There is no API key, npm install, virtual environment or pip installation required. The included `vendor/pypdf` is a pure-Python PDF reader; its license is bundled.

## Features

- Registration, login, logout and isolated demo accounts. Passwords use salted PBKDF2-HMAC-SHA256; authentication uses random session tokens in HttpOnly, SameSite cookies.
- Upload a text-based PDF, DOCX or UTF-8 TXT (up to 5 MB), or paste resume text.
- Seven built-in job profiles: frontend, full stack, Python developer, data analyst, software test engineer, junior DevOps and machine learning intern. Custom job descriptions are also supported.
- Skill recognition using a catalog of technical terms and aliases; matched skills, all detected skills and missing skills.
- Explainable job-fit estimate using TF-IDF cosine similarity and skill coverage.
- Resume quality checklist (separate from job fit), learning plan and downloadable PDF reports.
- Role-specific interview question bank with keyword/length-based feedback and history.
- Dashboard showing actual saved analyses and recent fit scores; SQLite persistence and item deletion.
- Responsive HTML/CSS interface, traditional application design with no external fonts or remote assets.

## Folder structure

```text
CareerLens_AI/
├── server.py                     HTTP routes, SQLite, auth and PDF reports
├── engine.py                     Text extraction and NLP/heuristic algorithms
├── static/
│   ├── index.html                Frontend entry point
│   ├── styles.css                Responsive layout
│   ├── app.js                    UI rendering, state and API requests
│   └── favicon.svg
├── demo/
│   ├── sample_resume.txt         Fictional resume for demonstration
│   ├── sample_resume.pdf
│   └── sample_resume.docx
├── tests/
│   ├── test_careerlens.py         Unit and live HTTP integration tests
│   ├── frontend_smoke.js         Node-based API/render logic smoke test
│   └── browser_smoke.py          Optional Playwright browser test
├── vendor/
│   ├── pypdf/                    Bundled PDF parser
│   └── pypdf-LICENSE.txt
├── data/                         Created automatically at first launch
│   └── careerlens.db             Local SQLite database (not distributed)
├── run.bat                       Windows launch shortcut
├── requirements.txt              No installation needed for normal use
├── START_HERE.txt
├── MOCK_TEST_PREPARATION.md
└── README.md
```

## Architecture

```text
Browser (HTML, CSS, JavaScript)
         | HTTP / JSON
         v
Python HTTP server (server.py)
  |           |                  |
  v           v                  v
SQLite      NLP engine         PDF report
users       engine.py          generator
sessions    skill matching     (in server.py)
analyses    TF-IDF + cosine
attempts    resume checklist
```

The browser sends JSON requests to the local server. The server validates input, authenticates sessions, runs the analysis engine, and saves results. It returns JSON, which JavaScript renders. PDF files are parsed with pypdf, DOCX with ZIP/XML, and TXT using UTF-8. Reports are generated as real PDF files with selectable text.

## Scoring explained

1. Normalize text and extract skills using case-insensitive regular expressions and aliases; boundaries avoid matching Java inside JavaScript, or C inside C++.
2. Identify required skills using a preset role or catalog terms in a custom job description.
3. Skill coverage = matched required skills / total recognized required skills × 100, rounded to a whole number.
4. Tokenize both documents, remove common stopwords, calculate smoothed TF-IDF weights (IDF = ln(3 / (1 + df)) + 1 for the two documents), and calculate cosine similarity. Convert to a percentage.
5. Job-fit estimate = round(0.80 × skill coverage + 0.20 × text similarity). If no known skills are recognized, report text similarity alone and show a warning.
6. Separately apply a 100-point resume checklist: contact (15), education (15), skills (20), project/experience (25), measurable achievements (15), readable word count (10). Passing an item earns its points.
7. A learning plan groups missing skills into weeks, at up to two skills per week. Tasks are mapped to the relevant skills.
8. Interview practice score = 80% suggested-keyword coverage + 20% answer-length indicator (capped at 40 words). It is not correctness grading.

### Reproducible sample

The fictional sample for Frontend Developer has 5/8 matched skills (HTML, CSS, JavaScript, Git, Testing), 62% rounded skill coverage, 13% TF-IDF similarity, 52/100 job fit and 100/100 resume checklist. React, REST APIs and HTML Accessibility are missing. These are calculated results, not hardcoded UI values.

## API routes (examples)

| Route | Method | Purpose |
|---|---|---|
| /api/register | POST | Create account |
| /api/login | POST | Authenticate |
| /api/demo | POST | Create isolated demo session |
| /api/me | GET | Check active session |
| /api/logout | POST | End session |
| /api/roles | GET | Built-in roles |
| /api/sample | GET | Demo resume text |
| /api/extract | POST | Extract PDF/DOCX/TXT text |
| /api/analyze | POST | Calculate and save resume analysis |
| /api/history | GET | Recent 100 analyses and attempts each |
| /api/analyses/{id} | GET | Open one saved analysis |
| /api/analyses/{id}/report | GET | Download PDF |
| /api/interview/{role} | GET | Get practice questions |
| /api/interview/answer | POST | Score answer and save feedback |
| /api/history/delete | POST | Delete an owned result/attempt |

## Database schema

- `users`: id (PK), name, email (unique), password (salt + hash), guest flag.
- `sessions`: token hash (PK), user_id (FK), expiry.
- `analyses`: id (PK), user_id (FK), created, title, result JSON.
- `attempts`: id (PK), user_id (FK), created, role, feedback JSON.

SQL inputs are parameterized; results are scoped by session user ID. The app does not store raw resumes or raw interview answers, but the saved derived analysis, job description and feedback are stored locally. Use fictitious sample data in demonstrations.

## Testing

Run the unit and HTTP integration tests:
```powershell
python -m unittest discover -s tests -v
```
The packaged implementation passed **14 tests** in the development environment using Python 3.12. Tests cover skill boundaries, TF-IDF, custom roles, validation, upload extraction, generated PDF parsing, scoring, account registration/login, authentication, isolation, report downloads, history and deletion.

The optional Node.js test validates frontend rendering and event logic using live API responses and a DOM stub. In two terminals, start a temporary database server and run:
```powershell
python server.py --no-browser --port 8765 --db data/smoke.db
node tests/frontend_smoke.js http://127.0.0.1:8765
```
This test passed in development. Node.js is NOT needed to use CareerLens.

The optional real browser test is included for environments with Playwright and Chromium:
```powershell
python -m pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
```
The real browser test could not run in the development environment (Chromium executable unavailable and cloud browser could not reach the local server). Run the manual demo steps on your Windows laptop before the mock test. The browser test launches its own temporary server and database.

## Troubleshooting

- **python not recognized:** use `py -3`; otherwise install Python with PATH enabled, reopen VS Code.
- **Can't open page:** leave the server terminal running. Use `http://127.0.0.1:8000`, not a file path.
- **Port already in use:** `python server.py --port 8001`, then open `http://127.0.0.1:8001`.
- **PDF text is empty:** scanned/image-only PDFs require OCR (not included). Try the sample PDF, DOCX or paste plain text.
- **Password issue:** use at least eight characters when registering. Demo mode avoids password setup.
- **File changes do not show:** refresh your browser, and restart Python after backend changes.
- **Reset demo:** sign out and open a fresh demo account. Do not delete a database containing work you need.

## Limitations and future improvements

This is an academic, local prototype, not a production-grade service. It uses deterministic NLP and rules rather than a trained hiring model or generative AI. It can miss unfamiliar aliases, misread context, or match keywords without proving competence. It does not judge eligibility, discriminate among applicants, verify resume truth, or predict recruitment decisions. The checklist is a heuristic and a high score is not a guarantee. Interview feedback does not verify factual correctness. OCR, password reset/email verification, production deployment security, audit logging and semantic/embedding-based matching are future work. The server listens only on the local machine; do not expose it publicly without a security review.

## Technology choices

Python standard library + SQLite + HTML/CSS/JavaScript were selected to minimise installation risk for a next-day academic demonstration. pypdf is bundled. TF-IDF is implemented directly in Python for a transparent viva explanation rather than relying on an external ML API.
