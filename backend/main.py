from pathlib import Path
import json
import re
import sqlite3
import uuid
import os
import hmac
import hashlib
import secrets
from fastapi import Request
from fastapi.responses import RedirectResponse, HTMLResponse
from starlette.middleware.sessions import SessionMiddleware

import requests
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
FRONT = ROOT / "frontend"
DATA = ROOT / "careerpilot.db"
UPLOADS = ROOT / "uploads"
UPLOADS.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="CareerPilot Pro API",
    version="3.0.0",
    description="Personalized education and career preparation platform",
)
if FRONT.exists():
    app.mount("/static", StaticFiles(directory=str(FRONT)), name="static")

# Local-demo session signing key can be overridden with CAREERPILOT_SECRET_KEY.
@app.middleware("http")
async def require_login(request: Request, call_next):
    path = request.url.path
    public = path.startswith("/static/") or path in {"/login", "/api/health", "/api/auth/login", "/api/auth/signup", "/api/auth/logout", "/api/auth/me", "/docs", "/redoc", "/openapi.json", "/favicon.ico"}
    if not public and not request.session.get("user_id"):
        if path.startswith("/api/"):
            return __import__("starlette.responses", fromlist=["JSONResponse"]).JSONResponse({"detail": "Please log in to continue."}, status_code=401)
        return RedirectResponse(url="/login", status_code=303)
    request.state.user_id = request.session.get("user_id")
    return await call_next(request)

# Added after the login middleware so the signed session is decoded first.
app.add_middleware(SessionMiddleware, secret_key=os.getenv("CAREERPILOT_SECRET_KEY", "careerpilot-local-demo-change-this-secret"), same_site="lax", https_only=False, max_age=60*60*24*7)


def _hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 240000)
    return f"pbkdf2_sha256${salt.hex()}${digest.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, salt_hex, digest_hex = stored.split("$", 2)
        if algorithm != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 240000).hex()
        return hmac.compare_digest(actual, digest_hex)
    except (ValueError, TypeError):
        return False

SKILLS = [
    "python", "java", "c++", "javascript", "html", "css", "react", "sql",
    "mysql", "mongodb", "fastapi", "flask", "django", "machine learning",
    "deep learning", "data analysis", "pandas", "numpy", "matplotlib",
    "power bi", "excel", "git", "github", "docker", "aws", "communication",
    "problem solving", "data structures", "algorithms", "statistics", "nlp",
    "tensorflow", "pytorch", "rest api", "linux", "accounting", "design",
    "market research", "legal research", "lesson planning", "sustainability",
]

CAREERS = [
    {"id": "data-analyst", "title": "Data Analyst", "skills": ["sql", "excel", "python", "pandas", "power bi", "statistics", "data analysis"], "desc": "Turn data into useful business insights.", "salary": "Varies by city, experience and employer", "projects": ["Sales dashboard", "Customer churn analysis", "Exploratory data analysis"]},
    {"id": "ml-engineer", "title": "Machine Learning Engineer", "skills": ["python", "statistics", "machine learning", "pandas", "numpy", "sql", "git"], "desc": "Build and evaluate predictive models.", "salary": "Varies by experience and employer", "projects": ["House-price prediction", "Spam classifier", "Recommendation system"]},
    {"id": "backend-dev", "title": "Backend Developer", "skills": ["python", "fastapi", "sql", "rest api", "git", "docker", "linux"], "desc": "Build APIs, business logic and databases.", "salary": "Varies by experience and employer", "projects": ["Task manager API", "Authentication service", "Job portal backend"]},
    {"id": "frontend-dev", "title": "Frontend Developer", "skills": ["html", "css", "javascript", "react", "git", "communication"], "desc": "Build accessible, responsive user interfaces.", "salary": "Varies by experience and employer", "projects": ["Portfolio website", "Expense tracker", "Career dashboard"]},
    {"id": "data-scientist", "title": "Data Scientist", "skills": ["python", "statistics", "machine learning", "pandas", "numpy", "sql", "data analysis"], "desc": "Use statistics and machine learning to answer complex questions.", "salary": "Varies by experience and employer", "projects": ["Customer segmentation", "Forecasting", "NLP sentiment analysis"]},
    {"id": "ai-engineer", "title": "AI Engineer", "skills": ["python", "machine learning", "deep learning", "nlp", "pytorch", "rest api", "git"], "desc": "Integrate AI models into useful applications.", "salary": "Varies by experience and employer", "projects": ["Document Q&A", "Text classifier", "AI study assistant"]},
    {"id": "teacher", "title": "Teacher / Educator", "skills": ["communication", "lesson planning", "problem solving"], "desc": "Help learners understand concepts and develop skills. Check local qualification requirements.", "salary": "Varies by subject, qualification and employer", "projects": ["Create a lesson plan", "Build a subject quiz", "Prepare a learning resource"]},
    {"id": "accountant", "title": "Accountant / Finance Associate", "skills": ["excel", "accounting", "statistics", "communication"], "desc": "Support accounting, reporting, budgeting and financial operations.", "salary": "Varies by qualification and employer", "projects": ["Personal budget workbook", "Expense analysis", "Sample financial report"]},
    {"id": "graphic-designer", "title": "Graphic / UI Designer", "skills": ["design", "communication", "html", "css"], "desc": "Create visual communication and digital experiences; a portfolio is useful.", "salary": "Varies by portfolio, experience and employer", "projects": ["Brand identity sample", "App screen redesign", "Accessible poster design"]},
    {"id": "healthcare", "title": "Healthcare Professional", "skills": ["communication", "problem solving", "research"], "desc": "Explore healthcare pathways with the required recognized qualifications and licensing.", "salary": "Varies by role, qualification and employer", "projects": ["Explore accredited courses", "Research a health topic", "Create a patient-education poster"]},
    {"id": "law", "title": "Law / Legal Services", "skills": ["legal research", "communication", "problem solving"], "desc": "Explore legal education, compliance and related pathways; requirements vary by jurisdiction.", "salary": "Varies by qualification, role and employer", "projects": ["Summarize a public case", "Compare legal career paths", "Practice structured argument writing"]},
    {"id": "agriculture", "title": "Agriculture / Environmental Careers", "skills": ["statistics", "communication", "data analysis", "sustainability"], "desc": "Explore agriculture, food systems, sustainability and environmental science.", "salary": "Varies by specialization and employer", "projects": ["Local crop information sheet", "Sustainability audit", "Analyze public agriculture data"]},
    {"id": "business", "title": "Business / Marketing", "skills": ["excel", "communication", "data analysis", "market research"], "desc": "Support business operations, marketing, customer research and project coordination.", "salary": "Varies by role and employer", "projects": ["Simple market research", "Campaign plan", "Customer survey analysis"]},
]

# Each question is: topic, level, question, options, correct-option-index, explanation.
QUESTIONS = [
    ("Python", "Beginner", "Which keyword defines a function in Python?", ["func", "def", "function", "define"], 1, "The def keyword begins a function definition."),
    ("Python", "Beginner", "Which type stores an ordered, mutable collection?", ["tuple", "set", "list", "frozenset"], 2, "Lists are ordered and mutable."),
    ("Python", "Beginner", "What does len([2, 4, 6]) return?", ["2", "3", "6", "Error"], 1, "There are three elements."),
    ("Python", "Intermediate", "What is the result of 7 // 2?", ["3.5", "3", "4", "2"], 1, "// performs floor division."),
    ("Python", "Intermediate", "Which structure maps keys to values?", ["List", "Dictionary", "Tuple", "String"], 1, "Dictionaries store key-value pairs."),
    ("Python", "Advanced", "What does a decorator commonly do?", ["Deletes a function", "Wraps or modifies function behavior", "Compiles Python", "Creates a loop"], 1, "Decorators wrap a callable to add behavior."),
    ("DSA", "Beginner", "Which data structure follows FIFO?", ["Stack", "Queue", "Tree", "Graph"], 1, "A queue is first-in, first-out."),
    ("DSA", "Beginner", "Binary search requires which input property?", ["Random order", "Sorted order", "Unique strings only", "No duplicates"], 1, "Binary search relies on sorted data."),
    ("DSA", "Intermediate", "Average lookup in a hash table is typically:", ["O(1)", "O(n log n)", "O(n²)", "O(log n)"], 0, "Average-case hash lookup is constant time."),
    ("DSA", "Intermediate", "A stack follows which rule?", ["FIFO", "LIFO", "Sorted order", "Priority only"], 1, "A stack is last-in, first-out."),
    ("DSA", "Advanced", "What is the worst-case time of quicksort?", ["O(log n)", "O(n)", "O(n log n)", "O(n²)"], 3, "Poor pivots can produce quadratic time."),
    ("SQL", "Beginner", "Which clause filters rows before grouping?", ["ORDER BY", "WHERE", "HAVING", "LIMIT"], 1, "WHERE filters rows."),
    ("SQL", "Beginner", "Which command retrieves data?", ["GET", "SELECT", "FETCH TABLE", "OPEN"], 1, "SELECT reads data from tables."),
    ("SQL", "Intermediate", "Which join returns matching rows from both tables?", ["CROSS JOIN", "INNER JOIN", "FULL JOIN", "SELF JOIN"], 1, "INNER JOIN returns rows matching its condition."),
    ("SQL", "Intermediate", "Which clause filters grouped results?", ["WHERE", "HAVING", "FROM", "VALUES"], 1, "HAVING filters groups after aggregation."),
    ("SQL", "Advanced", "What is a database index primarily used for?", ["Encrypt data", "Speed up retrieval", "Replace backups", "Normalize all tables"], 1, "Indexes can accelerate reads but add storage and write cost."),
    ("DBMS", "Beginner", "What does DBMS stand for?", ["Data Backup Management System", "Database Management System", "Digital Base Model Service", "Database Memory Store"], 1, "DBMS means Database Management System."),
    ("DBMS", "Intermediate", "Which ACID property means all-or-nothing?", ["Consistency", "Isolation", "Atomicity", "Durability"], 2, "Atomicity prevents partial transactions."),
    ("OS", "Beginner", "Which is an operating system?", ["Python", "Linux", "HTML", "SQL"], 1, "Linux is an operating system."),
    ("OS", "Intermediate", "A process is:", ["A program in execution", "A file extension", "A database key", "A compiler warning"], 0, "A process is an executing program with state and resources."),
    ("OS", "Advanced", "Deadlock requires how many Coffman conditions?", ["2", "3", "4", "5"], 2, "The four conditions are mutual exclusion, hold-and-wait, no preemption and circular wait."),
    ("Networks", "Beginner", "HTTP primarily supports:", ["Web communication", "Disk formatting", "CPU scheduling", "Image editing"], 0, "HTTP is an application-layer web protocol."),
    ("Networks", "Intermediate", "Which protocol provides reliable ordered byte-stream delivery?", ["UDP", "TCP", "ARP", "ICMP"], 1, "TCP provides reliable ordered delivery."),
    ("Networks", "Intermediate", "What is the default HTTPS port?", ["21", "25", "80", "443"], 3, "HTTPS conventionally uses port 443."),
    ("Aptitude", "Beginner", "What is 15% of 200?", ["15", "20", "30", "35"], 2, "0.15 × 200 = 30."),
    ("Aptitude", "Beginner", "A car travels 120 km in 2 hours. Average speed?", ["40 km/h", "50 km/h", "60 km/h", "80 km/h"], 2, "Speed = distance/time = 60 km/h."),
    ("Aptitude", "Intermediate", "If 3x = 27, x equals:", ["6", "8", "9", "12"], 2, "Divide both sides by 3."),
    ("Aptitude", "Intermediate", "Next number: 2, 4, 8, 16, __", ["18", "24", "30", "32"], 3, "Each term doubles."),
    ("Machine Learning", "Beginner", "Supervised learning uses:", ["Only unlabeled data", "Labeled examples", "No data", "Only rewards"], 1, "Supervised learning learns from labeled examples."),
    ("Machine Learning", "Beginner", "Which task predicts a continuous value?", ["Classification", "Regression", "Clustering", "Tokenization"], 1, "Regression predicts numeric outcomes."),
    ("Machine Learning", "Intermediate", "Overfitting means a model:", ["Cannot train", "Fits training data too closely and generalizes poorly", "Always has high bias", "Has no parameters"], 1, "Overfit models often perform poorly on unseen data."),
    ("Machine Learning", "Intermediate", "Which split is commonly used to estimate generalization?", ["Training set only", "Test set", "Feature names", "Database schema"], 1, "A held-out test set estimates performance on unseen data."),
    ("Machine Learning", "Advanced", "Why use cross-validation?", ["To remove all features", "To estimate performance across data splits", "To guarantee 100% accuracy", "To encrypt labels"], 1, "Cross-validation tests stability across folds."),
    ("Statistics", "Beginner", "The mean is the:", ["Middle sorted value", "Most frequent value", "Arithmetic average", "Range"], 2, "Mean is the sum divided by the count."),
    ("Statistics", "Intermediate", "Standard deviation measures:", ["Central tendency only", "Dispersion around the mean", "Sample size", "Causality"], 1, "It measures spread around the mean."),
    ("AI/NLP", "Beginner", "NLP stands for:", ["Natural Language Processing", "Neural Logic Program", "Network Link Protocol", "Numeric Learning Process"], 0, "NLP studies computational processing of human language."),
    ("AI/NLP", "Intermediate", "Tokenization splits text into:", ["Tokens", "Databases", "Models only", "Images"], 0, "Tokenization creates units such as words or subwords."),
    ("AI/NLP", "Intermediate", "In POS tagging, a tag describes a word’s:", ["File size", "Grammatical category", "Screen position", "Hash value"], 1, "POS tags include noun, verb, adjective and more."),
    ("Web", "Beginner", "Which language structures web page content?", ["HTML", "SQL", "Bash", "R"], 0, "HTML defines page structure."),
    ("Web", "Beginner", "CSS is mainly used for:", ["Styling web pages", "Querying SQL", "Training neural nets", "Version control"], 0, "CSS controls presentation and layout."),
    ("Web", "Intermediate", "What does a REST API usually expose?", ["Resources through HTTP endpoints", "CPU registers", "Only local files", "Compiler tokens"], 0, "REST APIs expose resources and operations over HTTP."),
    ("Web", "Intermediate", "Which HTTP status usually means Not Found?", ["200", "301", "404", "500"], 2, "404 indicates the requested resource was not found."),
    ("Git", "Beginner", "Which command shows working-tree status?", ["git status", "git push", "git merge", "git init"], 0, "git status summarizes changed and untracked files."),
    ("Git", "Intermediate", "What is a Git commit?", ["A saved snapshot in repository history", "A web browser", "A database join", "A network port"], 0, "A commit records a snapshot and metadata."),
    ("Cloud/DevOps", "Beginner", "Docker is commonly used to:", ["Package apps and dependencies into containers", "Design logos", "Write SQL queries only", "Replace all testing"], 0, "Containers package applications and runtime dependencies."),
    ("Cloud/DevOps", "Intermediate", "CI commonly stands for:", ["Continuous Integration", "Code Inspection only", "Central Internet", "Computer Input"], 0, "CI automatically integrates and tests code changes."),
    ("Cybersecurity", "Beginner", "Which is a strong password practice?", ["Reuse one password everywhere", "Use unique long passwords and a password manager", "Share passwords in chat", "Use 123456"], 1, "Unique, long passwords reduce reuse risk."),
    ("Cybersecurity", "Intermediate", "What does HTTPS add to HTTP?", ["TLS-protected transport", "A larger screen", "Database normalization", "Faster CPU"], 0, "HTTPS uses TLS to protect communication."),
    ("Excel/BI", "Beginner", "Which spreadsheet function calculates an average?", ["SUM", "AVERAGE", "COUNTIF only", "JOIN"], 1, "AVERAGE calculates the arithmetic mean."),
    ("Excel/BI", "Intermediate", "A dashboard is most useful for:", ["Monitoring key metrics visually", "Replacing all raw data", "Guaranteeing business success", "Encrypting files"], 0, "Dashboards summarize key measures for monitoring."),
    ("Projects", "Beginner", "What should a project README explain?", ["Purpose, setup, usage and requirements", "Only the author’s favorite color", "Passwords", "Private keys"], 0, "A README helps others understand and run the project."),
    ("Projects", "Intermediate", "Why include tests in a project?", ["To catch regressions and verify behavior", "To increase bugs", "To hide errors", "To replace documentation entirely"], 0, "Tests check expected behavior and reduce regressions."),
    ("Communication", "Beginner", "In an interview, if you do not know an answer, it is best to:", ["Invent facts confidently", "Explain what you know and how you would investigate", "Stay silent forever", "Blame the interviewer"], 1, "Honesty and structured reasoning are more useful than bluffing."),
    ("Communication", "Intermediate", "STAR interview answers organize:", ["Situation, Task, Action, Result", "Skill, Time, Aim, Review", "Start, Test, Add, Run", "Search, Tag, Analyze, Read"], 0, "STAR helps structure behavioral interview examples."),
    ("Python", "Beginner", "Which value represents no value in Python?", ["null", "None", "void", "empty"], 1, "Python uses None to represent absence of a value."),
    ("Python", "Intermediate", "Which expression creates a list of squares from 0 to 3?", ["[x*x for x in range(4)]", "{x*x in range(4)}", "square(range(4))", "(x*x for x in 4)"], 0, "A list comprehension evaluates an expression for each item."),
    ("DSA", "Intermediate", "Breadth-first search commonly uses a:", ["Queue", "Stack only", "Sorted array", "Hash function"], 0, "BFS explores nodes level by level using a queue."),
    ("SQL", "Beginner", "Which aggregate counts rows?", ["TOTAL()", "COUNT()", "ROWS()", "SIZE()"], 1, "COUNT returns the number of rows or values according to its argument."),
    ("DBMS", "Beginner", "A primary key should be:", ["Unique and non-null", "Always a text string", "Repeated in every row", "A calculated chart"], 0, "Primary keys uniquely identify each row and cannot be null."),
    ("Networks", "Beginner", "DNS translates domain names into:", ["IP addresses", "HTML tags", "Passwords", "CPU instructions"], 0, "DNS resolves names to records such as IP addresses."),
    ("Machine Learning", "Beginner", "Which algorithm is commonly used for clustering?", ["K-means", "Linear regression", "Naive Bayes only", "Linear search"], 0, "K-means groups observations into k clusters."),
    ("Statistics", "Intermediate", "Correlation alone proves that one variable causes another:", ["True", "False", "Only for integers", "Only in large files"], 1, "Correlation does not establish causation."),
    ("Web", "Beginner", "Which JavaScript keyword declares a block-scoped variable that can change?", ["let", "const only", "style", "select"], 0, "let declares a block-scoped variable that can be reassigned."),
    ("Git", "Beginner", "Which command copies a remote repository locally?", ["git clone", "git status", "git log", "git diff"], 0, "git clone creates a local copy of a repository."),
    ("Excel/BI", "Beginner", "Which chart is often suitable for comparing categories?", ["Bar chart", "Random scatter of labels", "Password chart", "File tree"], 0, "Bar charts make category comparisons easy to read."),
]

class Profile(BaseModel):
    name: str = "Student"
    email: str = ""
    education: str = ""
    year: str = ""
    interests: str = ""
    target_role: str = "Explore careers"
    skills: list[str] = Field(default_factory=list)
    education_level: str = "College"
    stream: str = ""
    school_college: str = ""
    goals: str = ""
    preferred_language: str = "English"
    photo_data: str = ""

class InterviewSave(BaseModel):
    role: str = ""
    notes: str = ""
    duration_seconds: int = 0


def db():
    conn = sqlite3.connect(DATA)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = db()
    conn.execute("CREATE TABLE IF NOT EXISTS profile (id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    conn.execute("CREATE TABLE IF NOT EXISTS user_profiles (user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, data TEXT NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS quiz_results (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL DEFAULT 1, topic TEXT, score INTEGER, total INTEGER, accuracy REAL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    conn.execute("CREATE TABLE IF NOT EXISTS resumes (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL DEFAULT 1, filename TEXT, extracted_text TEXT, score INTEGER, skills TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    conn.execute("CREATE TABLE IF NOT EXISTS interviews (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL DEFAULT 1, role TEXT, notes TEXT, duration_seconds INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    # Safe schema upgrades for databases created by earlier versions.
    for table in ("quiz_results", "resumes", "interviews"):
        columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
        if "user_id" not in columns:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN user_id INTEGER NOT NULL DEFAULT 1")
    if not conn.execute("SELECT id FROM profile WHERE id=1").fetchone():
        conn.execute("INSERT INTO profile(id, data) VALUES(1, ?)", (json.dumps(Profile().model_dump()),))
    conn.commit()
    conn.close()

init_db()

@app.get("/login", response_class=HTMLResponse)
def login_page():
    return FileResponse(FRONT / "login.html")

@app.get("/")
def home():
    index_file = FRONT / "index.html"
    if not index_file.exists():
        raise HTTPException(404, "Frontend index.html was not found in the frontend folder.")
    return FileResponse(index_file)

@app.get("/api/health")
def health():
    return {"status": "ok", "app": "CareerPilot Pro", "question_count": len(QUESTIONS), "version": "3.0.0"}

@app.post("/api/auth/signup")
def signup(payload: dict, request: Request):
    name = str(payload.get("name", "")).strip()
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    if len(name) < 2:
        raise HTTPException(400, "Please enter your full name (at least 2 characters).")
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(400, "Please enter a valid email address.")
    if len(password) < 8:
        raise HTTPException(400, "Password must contain at least 8 characters.")
    conn = db()
    try:
        cursor = conn.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)", (name, email, _hash_password(password)))
        user_id = cursor.lastrowid
        profile = Profile(name=name, email=email).model_dump()
        conn.execute("INSERT INTO user_profiles(user_id,data) VALUES(?,?)", (user_id, json.dumps(profile)))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(409, "An account with this email already exists. Please log in.")
    conn.close()
    request.session.clear()
    request.session["user_id"] = user_id
    request.session["user_name"] = name
    return {"message": "Account created successfully", "name": name, "email": email}

@app.post("/api/auth/login")
def login(payload: dict, request: Request):
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    conn = db()
    user = conn.execute("SELECT id,name,email,password_hash FROM users WHERE email=? COLLATE NOCASE", (email,)).fetchone()
    conn.close()
    if not user or not _verify_password(password, user["password_hash"]):
        raise HTTPException(401, "Email or password is incorrect.")
    request.session.clear()
    request.session["user_id"] = user["id"]
    request.session["user_name"] = user["name"]
    return {"message": "Login successful", "name": user["name"], "email": user["email"]}

@app.post("/api/auth/logout")
def logout(request: Request):
    request.session.clear()
    return {"message": "Logged out successfully"}

@app.get("/api/auth/me")
def auth_me(request: Request):
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(401, "Not logged in")
    conn = db()
    user = conn.execute("SELECT id,name,email FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()
    if not user:
        request.session.clear()
        raise HTTPException(401, "Session expired. Please log in again.")
    return dict(user)

@app.get("/api/profile")
def get_profile(request: Request):
    user_id = request.session.get("user_id")
    conn = db()
    row = conn.execute("SELECT data FROM user_profiles WHERE user_id=?", (user_id,)).fetchone()
    if not row:
        user = conn.execute("SELECT name,email FROM users WHERE id=?", (user_id,)).fetchone()
        profile = Profile(name=user["name"], email=user["email"]).model_dump() if user else Profile().model_dump()
        conn.execute("INSERT OR REPLACE INTO user_profiles(user_id,data) VALUES(?,?)", (user_id, json.dumps(profile)))
        conn.commit()
        conn.close()
        return profile
    conn.close()
    return json.loads(row["data"])

@app.put("/api/profile")
def save_profile(profile: Profile, request: Request):
    user_id = request.session.get("user_id")
    conn = db()
    conn.execute("INSERT INTO user_profiles(user_id,data) VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET data=excluded.data", (user_id, profile.model_dump_json()))
    conn.execute("UPDATE users SET name=? WHERE id=?", (profile.name, user_id))
    conn.commit()
    conn.close()
    request.session["user_name"] = profile.name
    return {"message": "Profile saved", "profile": profile.model_dump()}

@app.get("/api/careers")
def careers():
    return CAREERS

@app.get("/api/recommendations")
def recommendations(request: Request):
    profile = get_profile(request)
    have = {str(skill).strip().lower() for skill in (profile.get("skills") or [])}
    target = str(profile.get("target_role") or "").strip().lower()
    results = []
    for career in CAREERS:
        matched = [skill for skill in career["skills"] if skill.lower() in have]
        missing = [skill for skill in career["skills"] if skill.lower() not in have]
        score = round(100 * len(matched) / max(1, len(career["skills"])))
        results.append({**career, "match": score, "matched": matched, "missing": missing})
    return sorted(results, key=lambda item: (item["title"].lower() == target, item["match"]), reverse=True)

@app.get("/api/questions")
def questions(topic: str = "All", level: str = "All", limit: int = 15):
    rows = [
        {"id": index, "topic": question[0], "level": question[1], "question": question[2], "options": question[3]}
        for index, question in enumerate(QUESTIONS)
        if (topic == "All" or question[0] == topic) and (level == "All" or question[1] == level)
    ]
    return {"total": len(rows), "questions": rows[:max(1, min(limit, 100))]}

@app.post("/api/quiz/submit")
def quiz_submit(payload: dict, request: Request):
    ids = payload.get("question_ids", [])
    answers = payload.get("answers", [])
    topic = str(payload.get("topic", "Mixed"))
    if not isinstance(ids, list) or not isinstance(answers, list):
        raise HTTPException(400, "question_ids and answers must be lists")
    selected = [(idx, QUESTIONS[idx]) for idx in ids if isinstance(idx, int) and 0 <= idx < len(QUESTIONS)]
    if not selected:
        raise HTTPException(400, "No valid questions submitted")
    correct = 0
    details = []
    for position, (idx, question) in enumerate(selected):
        answer = answers[position] if position < len(answers) else -1
        is_correct = isinstance(answer, int) and answer == question[4]
        correct += int(is_correct)
        details.append({
            "id": idx, "question": question[2],
            "your_answer": question[3][answer] if isinstance(answer, int) and 0 <= answer < len(question[3]) else "Not answered",
            "correct_answer": question[3][question[4]], "correct": is_correct,
            "explanation": question[5], "topic": question[0],
        })
    accuracy = round(100 * correct / len(selected), 1)
    conn = db()
    conn.execute("INSERT INTO quiz_results(user_id,topic,score,total,accuracy) VALUES(?,?,?,?,?)", (request.session.get("user_id"), topic, correct, len(selected), accuracy))
    conn.commit()
    conn.close()
    return {"score": correct, "total": len(selected), "accuracy": accuracy, "details": details}

@app.get("/api/progress")
def progress(request: Request):
    user_id = request.session.get("user_id")
    conn = db()
    quizzes = [dict(row) for row in conn.execute("SELECT * FROM quiz_results WHERE user_id=? ORDER BY id DESC LIMIT 20", (user_id,))]
    resumes = conn.execute("SELECT COUNT(*) AS n FROM resumes WHERE user_id=?", (user_id,)).fetchone()["n"]
    interviews = conn.execute("SELECT COUNT(*) AS n FROM interviews WHERE user_id=?", (user_id,)).fetchone()["n"]
    conn.close()
    return {"quizzes": quizzes, "resume_analyses": resumes, "interviews_saved": interviews, "question_bank_size": len(QUESTIONS)}

@app.post("/api/resume/analyze")
async def analyze_resume(request: Request, file: UploadFile = File(...)):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in {".txt", ".pdf", ".docx"}:
        raise HTTPException(400, "Upload a TXT, PDF or DOCX file.")
    data = await file.read()
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(413, "File must be smaller than 8 MB")
    destination = UPLOADS / (uuid.uuid4().hex + ext)
    destination.write_bytes(data)
    text_content = ""
    if ext == ".txt":
        text_content = data.decode("utf-8", errors="ignore")
    elif ext == ".pdf":
        try:
            from pypdf import PdfReader
            text_content = "\n".join(page.extract_text() or "" for page in PdfReader(str(destination)).pages)
        except Exception:
            text_content = ""
    elif ext == ".docx":
        try:
            from docx import Document
            text_content = "\n".join(paragraph.text for paragraph in Document(str(destination)).paragraphs)
        except Exception:
            text_content = ""
    lower_text = text_content.lower()
    found = sorted({skill for skill in SKILLS if skill in lower_text})
    score = min(100, round(len(found) / 12 * 100))
    sections = {
        "contact": bool(re.search(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", text_content)),
        "education": bool(re.search(r"education|b\.?tech|bachelor|degree|university", text_content, re.I)),
        "projects": bool(re.search(r"projects?|experience", text_content, re.I)),
        "skills": len(found) >= 3,
    }
    suggestions = []
    if not sections["contact"]: suggestions.append("Add a professional email/contact section.")
    if not sections["education"]: suggestions.append("Add your education and graduation details.")
    if not sections["projects"]: suggestions.append("Add 2–3 projects with your contribution and outcomes.")
    if len(found) < 5: suggestions.append("Add a clear skills section with relevant skills for your target role.")
    if not text_content.strip(): suggestions.append("No selectable text was extracted. For scanned PDFs, use OCR or upload a text-based PDF/DOCX.")
    conn = db()
    conn.execute("INSERT INTO resumes(user_id,filename,extracted_text,score,skills) VALUES(?,?,?,?,?)", (request.session.get("user_id"), file.filename or "resume", text_content, score, json.dumps(found)))
    conn.commit()
    conn.close()
    return {"filename": file.filename, "score": score, "skills_found": found, "sections": sections, "suggestions": suggestions, "text_preview": text_content[:1800], "note": "Rule-based resume feedback, not an ATS guarantee."}

@app.post("/api/interviews")
def save_interview(item: InterviewSave, request: Request):
    conn = db()
    conn.execute("INSERT INTO interviews(user_id,role,notes,duration_seconds) VALUES(?,?,?,?)", (request.session.get("user_id"), item.role, item.notes, item.duration_seconds))
    conn.commit()
    conn.close()
    return {"message": "Practice session saved"}

@app.get("/api/interview-questions")
def interview_questions(role: str = ""):
    common = [
        "Tell me about yourself and your current learning goals.",
        "Describe a project or task you completed and one challenge you solved.",
        "How do you learn a new skill or subject?",
        "Describe a time you worked with others to solve a problem.",
        "What would you like to improve over the next six months?",
    ]
    technical = {
        "data analyst": ["How would you handle missing values in a dataset?", "Explain WHERE versus HAVING in SQL.", "What is the difference between mean and median?"],
        "machine learning engineer": ["Explain overfitting and two ways to reduce it.", "How would you evaluate an imbalanced classifier?", "Explain classification versus regression."],
        "software developer": ["Explain an API and common HTTP status codes.", "How would you debug a software issue?", "Why are tests useful?"],
        "backend developer": ["What is a REST API?", "How would you validate incoming data?", "How would you handle database errors?"],
        "frontend developer": ["How do HTML, CSS and JavaScript differ?", "How would you make a page accessible?", "What is responsive design?"],
        "teacher / educator": ["How would you explain a difficult topic to a beginner?", "How would you check whether students understood a lesson?", "How would you adapt to different learning needs?"],
        "accountant / finance associate": ["How would you check a spreadsheet for errors?", "What is the purpose of a budget?", "How would you explain a financial variance?"],
        "graphic / ui designer": ["How do you gather design requirements?", "How do contrast and typography affect readability?", "How do you use feedback to improve a design?"],
        "healthcare professional": ["Why is confidentiality important in healthcare?", "How would you explain health information clearly?", "Why must professional qualifications be verified?"],
        "law / legal services": ["How would you evaluate the reliability of a legal source?", "What makes a case summary clear?", "Why is jurisdiction important in legal research?"],
        "agriculture / environmental careers": ["How could data help assess a crop or environmental problem?", "What factors affect sustainable resource use?", "How would you communicate findings to a community?"],
        "business / marketing": ["How would you identify a target audience?", "Which metrics might help evaluate a campaign?", "How would you use customer feedback?"],
    }
    normalized = role.strip().lower()
    chosen = next((questions for key, questions in technical.items() if key in normalized or normalized in key), [])
    return {"role": role or "General career", "questions": common + chosen}

@app.get("/api/study-resources")
def study_resources(category: str = "All", query: str = ""):
    resources = [
        {"title": "NCERT Textbooks", "category": "School", "description": "Official school textbooks and learning material.", "url": "https://ncert.nic.in/textbook.php", "type": "Official books"},
        {"title": "DIKSHA Learning Platform", "category": "School", "description": "School learning resources and digital content.", "url": "https://diksha.gov.in/", "type": "Learning platform"},
        {"title": "Khan Academy", "category": "School", "description": "Free lessons and practice in maths, science and more.", "url": "https://www.khanacademy.org/", "type": "Lessons and practice"},
        {"title": "SWAYAM", "category": "College", "description": "Online courses from Indian institutions.", "url": "https://swayam.gov.in/", "type": "Online courses"},
        {"title": "NPTEL", "category": "College", "description": "Engineering, science and technical course materials.", "url": "https://nptel.ac.in/", "type": "Courses"},
        {"title": "e-PG Pathshala", "category": "College", "description": "Postgraduate-level e-content across subjects.", "url": "https://epgp.inflibnet.ac.in/", "type": "Study material"},
        {"title": "freeCodeCamp", "category": "Technology", "description": "Hands-on programming, web development and data learning.", "url": "https://www.freecodecamp.org/", "type": "Interactive practice"},
        {"title": "Python Tutorial", "category": "Technology", "description": "Official Python language tutorial.", "url": "https://docs.python.org/3/tutorial/", "type": "Documentation"},
        {"title": "Google Machine Learning Education", "category": "Technology", "description": "Machine learning concepts, exercises and learning paths.", "url": "https://developers.google.com/machine-learning", "type": "ML learning"},
        {"title": "GeeksforGeeks", "category": "Technology", "description": "Programming, computer science and interview preparation articles.", "url": "https://www.geeksforgeeks.org/", "type": "Articles and practice"},
        {"title": "National Career Service", "category": "Career", "description": "Government career services, job search and career information.", "url": "https://www.ncs.gov.in/", "type": "Career support"},
        {"title": "India Code", "category": "Competitive Exams", "description": "Official repository of central acts and legal information.", "url": "https://www.indiacode.nic.in/", "type": "Official reference"},
        {"title": "UPSC Official Website", "category": "Competitive Exams", "description": "Official notifications, syllabus and examination information.", "url": "https://upsc.gov.in/", "type": "Official exam information"},
        {"title": "NTA Official Website", "category": "Competitive Exams", "description": "Official notices and exam information for NTA-conducted examinations.", "url": "https://www.nta.ac.in/", "type": "Official exam information"},
        {"title": "National Digital Library of India", "category": "All Fields", "description": "Digital learning resources across subjects and disciplines.", "url": "https://ndl.iitkgp.ac.in/", "type": "Digital library"},
    ]
    query_lower = query.strip().lower()
    selected = [item for item in resources if (category == "All" or item["category"] == category or category == "All Fields") and (not query_lower or query_lower in (item["title"] + " " + item["description"] + " " + item["category"]).lower())]
    return {"resources": selected}

@app.post("/api/assistant")
def study_assistant(payload: dict, request: Request):
    question = str(payload.get("message", "")).strip()
    if not question:
        raise HTTPException(400, "Please enter a question.")
    profile = get_profile(request)
    skills = profile.get("skills") or []
    profile_context = (
        "Student Profile:\n"
        f"Name: {profile.get('name', 'Student')}\n"
        f"Education: {profile.get('education', 'Not provided')}\n"
        f"Year: {profile.get('year', 'Not provided')}\n"
        f"Target Career: {profile.get('target_role', 'Explore careers')}\n"
        f"Interests: {profile.get('interests', 'Not provided')}\n"
        f"Skills: {', '.join(skills) if skills else 'Not provided'}\n"
        f"Goals: {profile.get('goals', 'Not provided')}\n"
        f"Preferred Language: {profile.get('preferred_language', 'Hinglish')}\n"
    )
    system_prompt = """You are CareerPilot Pro's AI Study and Career Assistant.
Help students with school and college subjects, study plans, career guidance, skills, resumes, interviews and projects. Answer the actual question in simple natural Hinglish by default; use English if requested. Explain difficult concepts step by step. For coding questions, provide correct readable code. Personalize using the profile only when relevant. Do not invent profile details or claim to browse the internet. For current eligibility or official requirements, advise checking official sources. Be accurate, friendly and concise for simple questions."""
    try:
        response = requests.post(
            "http://127.0.0.1:11434/api/chat",
            json={"model": "llama3.2", "messages": [
                {"role": "system", "content": system_prompt + "\n\n" + profile_context},
                {"role": "user", "content": question},
            ], "stream": False, "options": {"temperature": 0.3}},
            timeout=180,
        )
        response.raise_for_status()
        answer = response.json().get("message", {}).get("content", "").strip()
        if not answer:
            raise HTTPException(502, "AI returned an empty response. Please try again.")
        return {"answer": answer, "disclaimer": "Educational guidance only. Verify current admission, exam, internship and job eligibility details with official sources."}
    except requests.exceptions.ConnectionError:
        # Keep the assistant usable on machines without a local LLM installed.
        role = profile.get("target_role") or "your chosen career"
        missing = [s for s in SKILLS if s not in {str(x).lower() for x in skills}][:5]
        answer = (f"For {role}, start by choosing one skill to practise this week. "
                  f"Based on your profile, useful skills to explore include: {', '.join(missing) if missing else 'project work, communication and problem solving'}. "
                  "Use the Roadmap page to turn these into weekly tasks, complete a Practice Lab quiz, and build one small project. "
                  "This is a built-in guidance response; connect Ollama with llama3.2 for open-ended local AI chat.")
        return {"answer": answer, "disclaimer": "Built-in fallback guidance. It is not a trained career prediction model; verify important decisions with mentors and official sources."}
    except requests.exceptions.Timeout:
        raise HTTPException(504, "AI response took too long. Please try again.")
    except requests.exceptions.HTTPError as exc:
        raise HTTPException(502, f"Ollama returned HTTP error {exc.response.status_code}.")
    except requests.exceptions.RequestException:
        raise HTTPException(502, "Could not connect to Ollama. Please check Ollama.")

@app.get("/api/roadmap")
def roadmap(request: Request):
    profile = get_profile(request)
    role = str(profile.get("target_role") or "Explore careers").strip()
    education = str(profile.get("education_level") or profile.get("education") or "Not specified")
    raw_skills = profile.get("skills") or []
    if isinstance(raw_skills, str):
        raw_skills = [item.strip() for item in raw_skills.split(",") if item.strip()]
    skills = [str(item).strip() for item in raw_skills if str(item).strip()]
    role_lower = role.lower()
    if not role or role_lower in {"explore careers", "undecided", "not decided", "none", "select a career"}:
        return {"role": "Career Exploration", "education": education, "current_skills": skills, "recommended_skills": [], "missing_skills": [], "weeks": [
            {"week": 1, "title": "Understand Your Interests", "tasks": ["List your favourite subjects and activities.", "Identify your strengths and current skills.", "Explore careers related to your interests."]},
            {"week": 2, "title": "Explore Career Options", "tasks": ["Compare three careers that interest you.", "Research the education required for each career.", "Compare daily responsibilities and required skills."]},
            {"week": 3, "title": "Try Different Learning Activities", "tasks": ["Complete a beginner activity related to one career.", "Explore learning resources for two career options.", "Record which activities you enjoyed most."]},
            {"week": 4, "title": "Choose Your Direction", "tasks": ["Compare your interests with career requirements.", "Choose a career to explore in greater depth.", "Set a learning goal for the next month."]},
        ]}
    # Match selected profile role against all career titles, not only tech roles.
    career = next((item for item in CAREERS if item["title"].lower() == role_lower or item["id"].lower() == role_lower), None)
    if career is None:
        career = next((item for item in CAREERS if role_lower in item["title"].lower() or item["title"].lower() in role_lower), None)
    if career:
        recommended = career["skills"]
        project = career["projects"][0]
        display_role = career["title"]
    else:
        recommended = ["Core subject knowledge", "Research and information evaluation", "Communication", "Practical problem solving"]
        project = f"Complete a practical assignment or project relevant to {role}."
        display_role = role
    current_lower = {skill.lower() for skill in skills}
    missing = [skill for skill in recommended if skill.lower() not in current_lower]
    focus_one = missing[0] if missing else "advanced " + recommended[0]
    focus_two = missing[1] if len(missing) > 1 else (missing[0] if missing else "practical application")
    weeks = [
        {"week": 1, "title": "Build Your Foundations", "tasks": [f"Review the fundamentals of {focus_one}.", f"Study beginner learning resources for {focus_two}.", "Complete a short practice activity and note weak areas."]},
        {"week": 2, "title": "Develop Career Skills", "tasks": [f"Practise {focus_one} using hands-on exercises.", f"Learn and apply {focus_two}.", f"Complete a quiz or practical activity related to {display_role}."]},
        {"week": 3, "title": "Build a Relevant Project", "tasks": [project, "Document your approach, results and what you learned.", "Review your work and identify areas for improvement."]},
        {"week": 4, "title": "Prepare for Your Career", "tasks": [f"Review your progress in the skills needed for {display_role}.", "Prepare a resume, portfolio or evidence of your work appropriate to this field.", "Practise explaining your project and plan your next learning steps."]},
    ]
    return {"role": display_role, "education": education, "current_skills": skills, "recommended_skills": recommended, "missing_skills": missing, "weeks": weeks}
