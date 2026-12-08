# Clinical Documentation & ICD-10 Coding Assistant

> **IMPORTANT DISCLAIMER (SYNTHETIC DATA & DECISION SUPPORT ONLY)**
>
> This is an academic full-stack engineering project and clinical decision-support prototype.
> - **All patient records, encounters, and test notes are 100% synthetic or public anonymized transcriptions** (`MTSamples`); no real patient health information (PHI) is stored or processed.
> - **Not a Diagnostic or Autonomous Coding System**: Department predictions, extracted entities, and ICD-10-CM suggestions are decision-support aids requiring verification and sign-off by a qualified clinician/coder.

---

## 1. Project Overview

**Clinical Documentation & ICD-10 Coding Assistant** streamlines clinical note documentation and ICD-10-CM coding review. Given a free-text clinical transcription note, the application:

1. **Predicts the Medical Specialty** using a trained **TF-IDF + Logistic Regression** classifier (`baseline_model.joblib`) with top-k softmax class probabilities across 12 clinical departments.
2. **Extracts Clinical Named Entities** using **rule-based NLP (curated regex lexicons)** covering 5 entity categories (`symptom`, `condition`, `medication`, `anatomy`, `procedure`) with character offsets.
3. **Detects Assertion Context (Negation & History)** using **rule-based NegEx-style rules** to classify extracted findings into `positive`, `negated`, `historical`, and `suspected`.
4. **Recommends ICD-10-CM Codes** from a curated 23-code directory using heuristic matching over active positive entities and keywords, guarded by laterality (`left`/`right`/`bilateral`) and chronicity (`old tear`) checks with traceable text evidence.
5. **Enforces Human-in-the-Loop Sign-Off** via a Clinician Review & Feedback workspace, coding review actions (`accepted`, `rejected`, `modified`), 2-role RBAC (`admin`, `clinician`), and immutable audit logging.

---

## 2. Implemented Features

- **Authentication & RBAC**: PBKDF2-HMAC-SHA256 password hashing (100k iterations + per-user salt), HMAC-SHA256 signed Bearer tokens, login rate limiting, clinician self-registration with Admin approval queue, and strict Admin vs. Clinician access controls.
- **Clinical Notes & Patient Registry**: Synthetic patient cohort management, note templates (Cardiology, Orthopedics, Neurology), search/filtering, and cascade deletion of child entities/suggestions/feedback.
- **AI Analysis Dashboard (`/analysis`)**: Top candidate department probabilities, interactive Category & Assertion filter chips, entity legend, 3-column assertion grounding (Positive / Negated / Historical), and one-click re-analysis.
- **Medical Coding Workspace (`/coding`)**: URL-synchronized note selector, evidence-grounded ICD-10-CM recommendations, Confirm / Reject / Revoke / Modify actions, and searchable curated directory modal.
- **Review & Feedback (`/feedback`)**: Pending review queue, 3-way department breakdown (Original Intake / AI Predicted / Clinician Confirmed), duplicate-submission debounce, and audit history table.
- **Analytics & Audit Logs (`/analytics`, `/audit-logs`)**: Separates offline TF-IDF + Logistic Regression benchmark metrics from live clinician review metrics, plus searchable audit logs.
- **Configurable Multi-Engine Database**: Configured via `DATABASE_URL` in `.env` — uses **SQLite** (`clinical_doc_dev.db`) by default, and supports **PostgreSQL** or **MySQL** via connection string.

---

## 3. Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, Vite 8, React Router v7, Recharts, Lucide React, CSS Design System |
| **Backend** | Python 3.11, Flask 3.x, Flask-CORS, `sqlite3` (default), `psycopg2-binary` (PostgreSQL), `pymysql` (MySQL), `python-dotenv` |
| **ML & NLP** | Scikit-learn (`FeatureUnion` of Word & Char TF-IDF + `LogisticRegression`), Joblib, Pandas, NumPy, rule-based NLP (regex lexicons + NegEx-style assertion rules) |
| **Testing** | Pytest (66 automated unit & integration tests using an isolated temporary SQLite database) |

---

## 4. Architecture

```text
+------------------------------------------------------------------+
|                  React 19 + Vite Frontend (:5173)                |
|  Login | Dashboard | Notes | AI Analysis | Coding | Feedback     |
+--------------------------------+---------------------------------+
                                 | /api/* (Vite Dev Proxy)
                                 v
+------------------------------------------------------------------+
|                  Flask 3.x REST API (:5000)                      |
|  Blueprints: auth, notes, patients, ai, coding, feedback,        |
|              analytics, audit, users, health                     |
+--------+-------------------+-------------------+-----------------+
         |                   |                   |
         v                   v                   v
+----------------+  +------------------+  +------------------------+
| ML Classifier  |  | Rule-Based NLP   |  | Curated ICD-10 Matcher |
| TF-IDF +       |  | Regex Lexicons + |  | Evidence, Laterality   |
| Logistic Reg.  |  | NegEx-Style Rules|  | & Chronicity Guards    |
+----------------+  +------------------+  +-----------+------------+
                                                      |
                                                      v
                                    +----------------------------------+
                                    | Configurable DB Layer (.env)     |
                                    | SQLite (default) | PostgreSQL |  |
                                    | MySQL (via DATABASE_URL)         |
                                    +----------------------------------+
```

---

## 5. Screenshots

Add captured UI screenshots under `docs/screenshots/` using the filenames below (recommended desktop viewport: `1440×900`):

| Page | Route | Viewport | Placeholder |
| :--- | :--- | :--- | :--- |
| **Login** | `/login` | `1440×900` | `![Login Page](docs/screenshots/login.png)` |
| **Dashboard** | `/` | `1440×900` | `![Dashboard Overview](docs/screenshots/dashboard.png)` |
| **New Clinical Note** | `/notes/new` | `1440×900` | `![New Clinical Note](docs/screenshots/new-note.png)` |
| **AI Analysis** | `/analysis?noteId=14` | `1440×900` | `![AI Analysis & Entities](docs/screenshots/ai-analysis.png)` |
| **Medical Coding** | `/coding?noteId=14` | `1440×900` | `![Medical Coding Assistant](docs/screenshots/medical-coding.png)` |
| **Review & Feedback** | `/feedback?noteId=14` | `1440×900` | `![Review & Feedback](docs/screenshots/feedback.png)` |

---

## 6. Setup Steps

### Prerequisites
- Python 3.11+
- Node.js 20+ and npm

### Step 1: Configure `.env`
Copy `.env.example` to `.env` in the project root and set your values:

```env
FLASK_ENV=development
FLASK_DEBUG=1
SECRET_KEY=replace-with-a-random-hex-secret

# Database (SQLite by default; switch to PostgreSQL or MySQL by changing DATABASE_URL)
DATABASE_URL=sqlite:///clinical_doc_dev.db
# DATABASE_URL=postgresql://clinical_user:your_password@localhost:5433/clinical_doc_db
# DATABASE_URL=mysql://clinical_user:your_password@localhost:3306/clinical_doc_db

# Initial seeded user passwords (used only when initializing an empty users table)
SEED_ADMIN_PASSWORD=your-admin-password
SEED_CLINICIAN_PASSWORD=your-clinician-password

MODEL_PATH=ml/models/baseline_model.joblib
```

### Step 2: Backend Setup & Run
```powershell
python -m venv backend/venv
.\backend\venv\Scripts\pip.exe install -r backend/requirements.txt
.\backend\venv\Scripts\python.exe backend/run.py
```
Backend listens at `http://127.0.0.1:5000` and initializes tables + seed data on startup.

### Step 3: Frontend Setup & Run
```powershell
cd frontend
npm install
npm run dev
```
Frontend runs at `http://localhost:5173` and proxies `/api` requests to `http://127.0.0.1:5000`.

### Production Frontend Build Check
```powershell
cd frontend
npm run build
```

---

## 7. Running the Tests

Run the full backend test suite from the project root:

```powershell
.\backend\venv\Scripts\pytest.exe backend/tests -v
```

Tests automatically spin up an **isolated temporary SQLite database** in a temp directory (`conftest.py`) and clean it up on exit so they never pollute `clinical_doc_dev.db`.

---

## 8. Seeded Demo Accounts (Empty-DB Initialization)

When initializing an empty `users` table, `backend/app/models/database.py` creates three synthetic staff accounts using passwords read from `SEED_ADMIN_PASSWORD` and `SEED_CLINICIAN_PASSWORD` in `.env` (or randomly generated passwords if those env vars are unset):

| Role | Email | Password Source |
| :--- | :--- | :--- |
| **Administrator** | `admin@hospital.org` | `SEED_ADMIN_PASSWORD` in `.env` |
| **Clinician** | `dr.chen@hospital.org` | `SEED_CLINICIAN_PASSWORD` in `.env` |
| **Clinician** | `dr.patel@hospital.org` | `SEED_CLINICIAN_PASSWORD` in `.env` |

*Note: All clinical data, patient identifiers (`SYNTH-P1001`–`SYNTH-P1006`), and accounts in this repository are synthetic test fixtures.*

---

## 9. Limitations

- **23 ICD-10-CM Codes Only:** The `icd10_directory` table contains a curated 23-code demonstration subset, not the full ~70,000+ official CMS ICD-10-CM code set.
- **Rule-Based NER & Negation:** Entity extraction and negation/history detection use curated regex lexicons and NegEx-style rules rather than a contextual transformer/spaCy NER model, so synonyms or phrasings outside the lexicons/triggers are not recognized.
- **Trained on MTSamples:** The TF-IDF + Logistic Regression department classifier was trained on anonymized `MTSamples` transcriptions (`4,999` raw rows mapped to `12` specialties) and lacks dedicated subspecialties such as standalone Pulmonology/Respiratory.
- **Synthetic Data Only:** All patients, encounters, notes, and reviews are synthetic or public sample data—no real clinical validation has been conducted.
- **Not HIPAA Compliant:** This prototype does not implement full HIPAA/DPDP production controls (key management/HSM, encrypted-at-rest DB enforcement, BAA infrastructure, or MFA).
