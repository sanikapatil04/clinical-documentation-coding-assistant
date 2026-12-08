"""
Database Layer & Multi-Engine Connection Manager
Clinical Documentation & Medical Coding Assistant

Configurable via DATABASE_URL in .env:
  - Default: SQLite (sqlite:///clinical_doc_dev.db)
  - PostgreSQL: postgresql://user:password@host:port/dbname
  - MySQL: mysql://user:password@host:port/dbname
Handles schema initialization, transaction execution, and synthetic seeding.
"""

import os
import sys
import sqlite3
import hashlib
import secrets
import json
from pathlib import Path
from urllib.parse import urlparse, unquote
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
from dotenv import load_dotenv

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    PSYCOPG2_AVAILABLE = True
except ImportError:
    PSYCOPG2_AVAILABLE = False

try:
    import pymysql
    import pymysql.cursors
    PYMYSQL_AVAILABLE = True
except ImportError:
    PYMYSQL_AVAILABLE = False

BASE_DIR = Path(__file__).resolve().parent.parent.parent
ROOT_DIR = BASE_DIR.parent
DEFAULT_SQLITE_PATH = ROOT_DIR / "clinical_doc_dev.db"

env_path = ROOT_DIR / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()


class Database:
    """Configurable Multi-Engine Database Manager (SQLite default, PostgreSQL, MySQL)."""

    def __init__(self, database_url: Optional[str] = None):
        self.engine_type = "sqlite"
        self.database_url = database_url or os.getenv("DATABASE_URL") or f"sqlite:///{DEFAULT_SQLITE_PATH}"
        self.sqlite_path = DEFAULT_SQLITE_PATH
        self._pg_dsn: Optional[str] = None
        self._mysql_params: Dict[str, Any] = {}
        self.configure_from_url(self.database_url)

    def configure_from_url(self, database_url: str):
        """Parses DATABASE_URL and configures SQLite, PostgreSQL, or MySQL settings."""
        self.database_url = database_url or f"sqlite:///{DEFAULT_SQLITE_PATH}"
        parsed = urlparse(self.database_url)
        scheme = (parsed.scheme or "sqlite").lower().split("+")[0]

        if scheme == "sqlite":
            self.engine_type = "sqlite"
            raw_path = self.database_url[len("sqlite:///"):] if self.database_url.startswith("sqlite:///") else parsed.path
            if not raw_path or raw_path == ":memory:":
                self.sqlite_path = raw_path or DEFAULT_SQLITE_PATH
            else:
                p = Path(unquote(raw_path))
                self.sqlite_path = p if p.is_absolute() else (ROOT_DIR / p)
        elif scheme in ("postgresql", "postgres"):
            self.engine_type = "postgresql"
            self._pg_dsn = self.database_url
        elif scheme == "mysql":
            self.engine_type = "mysql"
            self._mysql_params = {
                "host": parsed.hostname or "localhost",
                "port": int(parsed.port or 3306),
                "user": unquote(parsed.username or ""),
                "password": unquote(parsed.password or ""),
                "database": (parsed.path or "").lstrip("/"),
                "charset": "utf8mb4",
                "cursorclass": pymysql.cursors.DictCursor if PYMYSQL_AVAILABLE else None,
                "autocommit": False,
                "connect_timeout": 5,
            }
        else:
            raise ValueError(f"Unsupported DATABASE_URL scheme '{scheme}'. Use sqlite:///, postgresql://, or mysql://.")

    def _detect_engine(self):
        """Re-reads DATABASE_URL from environment and configures engine."""
        env_url = os.getenv("DATABASE_URL")
        if env_url:
            self.configure_from_url(env_url)

    def get_connection(self):
        """Returns a live connection for the configured engine."""
        if self.engine_type == "postgresql":
            if not PSYCOPG2_AVAILABLE:
                raise RuntimeError("psycopg2-binary is required for PostgreSQL connections.")
            conn = psycopg2.connect(self._pg_dsn)
            conn.autocommit = False
            return conn
        elif self.engine_type == "mysql":
            if not PYMYSQL_AVAILABLE:
                raise RuntimeError("pymysql is required for MySQL connections.")
            return pymysql.connect(**self._mysql_params)
        else:
            conn = sqlite3.connect(str(self.sqlite_path))
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA foreign_keys=ON;")
            return conn

    def adapt_query(self, query: str) -> str:
        """Adapts SQL dialects across SQLite, PostgreSQL, and MySQL."""
        if self.engine_type == "sqlite":
            adapted = query.replace("%s", "?")
            adapted = adapted.replace("SERIAL PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")
            adapted = adapted.replace("TIMESTAMP WITH TIME ZONE", "TIMESTAMP")
            adapted = adapted.replace("BOOLEAN", "INTEGER")
            return adapted
        elif self.engine_type == "mysql":
            adapted = query.replace("SERIAL PRIMARY KEY", "INT AUTO_INCREMENT PRIMARY KEY")
            adapted = adapted.replace("TIMESTAMP WITH TIME ZONE", "DATETIME")
            return adapted
        return query

    def execute_query(self, query: str, params: Tuple = (), fetch_all: bool = True, fetch_one: bool = False, commit: bool = False):
        """
        Executes query cross-engine (SQLite, PostgreSQL, or MySQL).
        """
        conn = self.get_connection()
        try:
            adapted_query = self.adapt_query(query)
            if self.engine_type == "sqlite":
                cursor = conn.cursor()
                cursor.execute(adapted_query, params)

                if commit:
                    conn.commit()
                    last_id = cursor.lastrowid
                    cursor.close()
                    conn.close()
                    return last_id

                if fetch_one:
                    row = cursor.fetchone()
                    res = dict(row) if row else None
                    cursor.close()
                    conn.close()
                    return res

                if fetch_all:
                    rows = cursor.fetchall()
                    res = [dict(r) for r in rows]
                    cursor.close()
                    conn.close()
                    return res

                cursor.close()
                conn.close()
                return None
            elif self.engine_type == "mysql":
                cursor = conn.cursor()
                cursor.execute(adapted_query, params)

                if commit:
                    conn.commit()
                    last_id = cursor.lastrowid
                    cursor.close()
                    conn.close()
                    return last_id

                if fetch_one:
                    row = cursor.fetchone()
                    res = dict(row) if row else None
                    cursor.close()
                    conn.close()
                    return res

                if fetch_all:
                    rows = cursor.fetchall()
                    res = [dict(r) for r in rows]
                    cursor.close()
                    conn.close()
                    return res

                cursor.close()
                conn.close()
                return None
            else:
                # PostgreSQL path
                cursor = conn.cursor(cursor_factory=RealDictCursor)
                cursor.execute(adapted_query, params)
                if commit:
                    conn.commit()
                    last_id = None
                    try:
                        row = cursor.fetchone()
                        if row and "id" in row:
                            last_id = row["id"]
                    except Exception:
                        pass
                    if last_id is None:
                        try:
                            cursor.execute("SELECT LASTVAL()")
                            seq_row = cursor.fetchone()
                            if seq_row:
                                last_id = seq_row[0] if not isinstance(seq_row, dict) else seq_row.get("lastval")
                        except Exception:
                            pass
                    cursor.close()
                    conn.close()
                    return last_id

                if fetch_one:
                    row = cursor.fetchone()
                    res = dict(row) if row else None
                    cursor.close()
                    conn.close()
                    return res

                if fetch_all:
                    rows = cursor.fetchall()
                    res = [dict(r) for r in rows]
                    cursor.close()
                    conn.close()
                    return res

                cursor.close()
                conn.close()
                return None
        except Exception as e:
            if conn:
                conn.rollback()
                conn.close()
            raise e

    def init_schema_and_seed(self):
        """Initializes tables and seeds synthetic patients, ICD-10 directory, and users."""
        self._detect_engine()
        # Create tables
        tables = [
            """
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                email VARCHAR(255) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                salt VARCHAR(64) NOT NULL,
                name VARCHAR(255) NOT NULL,
                role VARCHAR(50) NOT NULL DEFAULT 'clinician',
                department VARCHAR(100),
                is_active BOOLEAN NOT NULL DEFAULT TRUE,
                registration_status VARCHAR(20) NOT NULL DEFAULT 'approved',
                professional_designation VARCHAR(100),
                medical_reg_number VARCHAR(100),
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP WITH TIME ZONE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS patients (
                id SERIAL PRIMARY KEY,
                patient_id VARCHAR(50) UNIQUE NOT NULL,
                full_name VARCHAR(255) NOT NULL,
                age INT NOT NULL,
                gender VARCHAR(20) NOT NULL,
                dob DATE,
                blood_type VARCHAR(10),
                primary_condition VARCHAR(255),
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS clinical_notes (
                id SERIAL PRIMARY KEY,
                patient_id INT,
                author_id INT,
                title VARCHAR(255) NOT NULL,
                department VARCHAR(100),
                transcription TEXT NOT NULL,
                word_count INT DEFAULT 0,
                ai_status VARCHAR(50) DEFAULT 'unprocessed',
                review_status VARCHAR(50) DEFAULT 'pending_review',
                predicted_department VARCHAR(100),
                confirmed_department VARCHAR(100),
                prediction_confidence FLOAT,
                model_version VARCHAR(50),
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS clinical_entities (
                id SERIAL PRIMARY KEY,
                note_id INT,
                entity_text VARCHAR(255) NOT NULL,
                category VARCHAR(50) NOT NULL,
                is_negated BOOLEAN DEFAULT FALSE,
                context_type VARCHAR(50) DEFAULT 'positive',
                start_char INT,
                end_char INT,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS icd10_directory (
                id SERIAL PRIMARY KEY,
                code VARCHAR(20) UNIQUE NOT NULL,
                description TEXT NOT NULL,
                chapter VARCHAR(100),
                department VARCHAR(100),
                keywords TEXT,
                is_active BOOLEAN DEFAULT TRUE
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS note_icd_suggestions (
                id SERIAL PRIMARY KEY,
                note_id INT,
                icd_code VARCHAR(20) NOT NULL,
                description TEXT NOT NULL,
                confidence_score FLOAT,
                ranking INT DEFAULT 1,
                evidence_text TEXT,
                status VARCHAR(50) DEFAULT 'suggested',
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS clinical_feedback (
                id SERIAL PRIMARY KEY,
                note_id INT,
                user_id INT,
                original_department VARCHAR(100),
                confirmed_department VARCHAR(100),
                original_icd_code VARCHAR(20),
                confirmed_icd_code VARCHAR(20),
                is_department_accepted BOOLEAN,
                is_coding_accepted BOOLEAN,
                comments TEXT,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
            """,
            """
            CREATE TABLE IF NOT EXISTS audit_logs (
                id SERIAL PRIMARY KEY,
                user_id INT,
                user_email VARCHAR(255),
                action VARCHAR(100) NOT NULL,
                entity_type VARCHAR(50),
                entity_id VARCHAR(50),
                details TEXT,
                ip_address VARCHAR(50),
                timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
            );
            """
        ]

        for stmt in tables:
            self.execute_query(stmt, commit=True)

        # Non-destructive column migrations for the users table
        self._ensure_column("users", "registration_status", "VARCHAR(20) NOT NULL DEFAULT 'approved'")
        self._ensure_column("users", "professional_designation", "VARCHAR(100)")
        self._ensure_column("users", "medical_reg_number", "VARCHAR(100)")
        self._ensure_column("clinical_notes", "confirmed_department", "VARCHAR(100)")

        self._seed_default_data()

    def _ensure_column(self, table: str, column: str, column_ddl: str):
        """Adds a column to an existing table if missing (idempotent migration)."""
        if self.engine_type == "sqlite":
            rows = self.execute_query(f"PRAGMA table_info({table})", fetch_all=True) or []
            cols = [r.get("name") if isinstance(r, dict) else r[1] for r in rows]
        elif self.engine_type == "mysql":
            row = self.execute_query(
                "SELECT column_name FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = %s AND column_name = %s",
                (table, column), fetch_one=True
            )
            cols = [column] if row else []
        else:
            row = self.execute_query(
                "SELECT column_name FROM information_schema.columns WHERE table_name = %s AND column_name = %s",
                (table, column), fetch_one=True
            )
            cols = [column] if row else []
        if column not in cols:
            self.execute_query(f"ALTER TABLE {table} ADD COLUMN {column} {column_ddl}", commit=True)

    def _hash_password(self, password: str, salt: str = None) -> Tuple[str, str]:
        """Cryptographically secure PBKDF2-HMAC-SHA256 password hashing."""
        if not salt:
            salt = hashlib.sha256(os.urandom(32)).hexdigest()[:16]
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
        return dk.hex(), salt

    def _seed_default_data(self):
        """Seeds default users, synthetic patients, and ICD-10 directory."""
        # 1. Users (passwords read from .env or generated randomly — never hardcoded)
        user_count = self.execute_query("SELECT COUNT(*) AS c FROM users", fetch_one=True)["c"]
        if user_count == 0:
            admin_pwd = os.getenv("SEED_ADMIN_PASSWORD") or secrets.token_urlsafe(12)
            clinician_pwd = os.getenv("SEED_CLINICIAN_PASSWORD") or secrets.token_urlsafe(12)
            users = [
                ("admin@hospital.org", "Admin User", "admin", "Health Informatics", admin_pwd),
                ("dr.chen@hospital.org", "Dr. Marcus Chen, MD", "clinician", "Cardiology", clinician_pwd),
                ("dr.patel@hospital.org", "Dr. Priya Patel, MD", "clinician", "Orthopedics", clinician_pwd),
            ]
            for email, name, role, dept, pwd in users:
                pwd_hash, salt = self._hash_password(pwd)
                self.execute_query(
                    """
                    INSERT INTO users (email, name, role, department, password_hash, salt, is_active)
                    VALUES (%s, %s, %s, %s, %s, %s, TRUE)
                    """,
                    (email, name, role, dept, pwd_hash, salt),
                    commit=True
                )

        # 2. Synthetic Patients
        patient_count = self.execute_query("SELECT COUNT(*) AS c FROM patients", fetch_one=True)["c"]
        if patient_count == 0:
            patients = [
                ("SYNTH-P1001", "Robert Miller", 62, "Male", "1964-05-12", "A+", "Coronary Artery Disease"),
                ("SYNTH-P1002", "Eleanor Vance", 54, "Female", "1972-11-20", "O+", "Hypertension / Type 2 Diabetes"),
                ("SYNTH-P1003", "Marcus Sterling", 38, "Male", "1988-03-15", "B+", "Meniscal Tear, Left Knee"),
                ("SYNTH-P1004", "Sarah Jenkins", 45, "Female", "1981-08-04", "AB-", "Intractable Migraine"),
                ("SYNTH-P1005", "David Brooks", 68, "Male", "1958-01-29", "O-", "Benign Prostatic Hyperplasia"),
                ("SYNTH-P1006", "Maria Rodriguez", 29, "Female", "1997-07-18", "A-", "Prenatal Normal Supervision"),
            ]
            for pid, name, age, gender, dob, blood, cond in patients:
                self.execute_query(
                    """
                    INSERT INTO patients (patient_id, full_name, age, gender, dob, blood_type, primary_condition)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (pid, name, age, gender, dob, blood, cond),
                    commit=True
                )

        # 3. ICD-10 Directory
        icd_count = self.execute_query("SELECT COUNT(*) AS c FROM icd10_directory", fetch_one=True)["c"]
        if icd_count == 0:
            codes = [
                ("I25.10", "Atherosclerotic heart disease of native coronary artery without angina pectoris", "Diseases of circulatory system", "Cardiovascular / Pulmonary", "coronary artery disease, cad, atherosclerosis, native coronary, ischemic"),
                ("I21.9", "Acute myocardial infarction, unspecified", "Diseases of circulatory system", "Cardiovascular / Pulmonary", "myocardial infarction, mi, heart attack, elevated troponin, st elevation"),
                ("I10", "Essential (primary) hypertension", "Diseases of circulatory system", "Cardiovascular / Pulmonary", "hypertension, high blood pressure, htn, elevated bp"),
                ("E11.9", "Type 2 diabetes mellitus without complications", "Endocrine and metabolic diseases", "General Medicine", "type 2 diabetes, t2dm, diabetes mellitus, hyperglycemia, a1c"),
                ("M23.20", "Derangement of meniscus due to tear or injury, unspecified meniscus or knee", "Diseases of musculoskeletal system", "Orthopedics", "meniscal tear, meniscus tear, medial meniscus, knee pain, swelling, meniscus"),
                ("M23.23", "Derangement of meniscus due to old tear or injury, medial meniscus, left knee", "Diseases of musculoskeletal system", "Orthopedics", "meniscal tear, medial meniscus, left knee, arthroscopy, joint pain"),
                ("M23.22", "Derangement of meniscus due to old tear or injury, medial meniscus, right knee", "Diseases of musculoskeletal system", "Orthopedics", "meniscal tear, medial meniscus, right knee, arthroscopy"),
                ("M54.50", "Low back pain, unspecified", "Diseases of musculoskeletal system", "Orthopedics", "low back pain, lumbar pain, lumbago, back ache"),
                ("G43.909", "Migraine, unspecified, not intractable, without status migrainosus", "Diseases of nervous system", "Neurology", "migraine, headache, photophobia, throbbing head pain, aura"),
                ("K21.9", "Gastro-esophageal reflux disease without esophagitis", "Diseases of digestive system", "Gastroenterology", "gerd, acid reflux, heartburn, regurgitation"),
                ("K52.9", "Noninfective gastroenteritis and colitis, unspecified", "Diseases of digestive system", "Gastroenterology", "gastroenteritis, abdominal cramping, diarrhea, colitis, nausea"),
                ("J44.9", "Chronic obstructive pulmonary disease, unspecified", "Diseases of respiratory system", "Cardiovascular / Pulmonary", "copd, chronic bronchitis, emphysema, wheezing, dyspnea"),
                ("N40.0", "Benign prostatic hyperplasia without lower urinary tract symptoms", "Diseases of genitourinary system", "Urology", "bph, prostatic hyperplasia, enlarged prostate, urinary hesitancy"),
                ("H10.9", "Unspecified conjunctivitis", "Diseases of eye and adnexa", "Ophthalmology", "conjunctivitis, pink eye, eye redness, ocular discharge"),
                ("H52.13", "Myopia, bilateral", "Diseases of eye and adnexa", "Ophthalmology", "myopia, nearsightedness, refractive error"),
                ("J01.90", "Acute sinusitis, unspecified", "Diseases of respiratory system", "ENT / Otolaryngology", "acute sinusitis, sinus congestion, facial pressure, purulent drainage"),
                ("H66.90", "Otitis media, unspecified, unspecified ear", "Diseases of ear and mastoid", "ENT / Otolaryngology", "otitis media, ear infection, tympanic membrane erythema, ear pain"),
                ("Z34.00", "Encounter for supervision of normal first pregnancy, unspecified trimester", "Factors influencing health status", "Obstetrics / Gynecology", "pregnancy, prenatal, gestation, fetus, antenatal, ultrasound"),
                ("C50.919", "Malignant neoplasm of unspecified site of unspecified female breast", "Neoplasms", "Hematology / Oncology", "breast carcinoma, breast neoplasm, breast cancer, biopsy"),
                ("N18.9", "Chronic kidney disease, unspecified", "Diseases of genitourinary system", "Nephrology", "chronic kidney disease, ckd, elevated creatinine, renal failure, egfr"),
                ("R07.9", "Chest pain, unspecified", "Symptoms and signs", "Cardiovascular / Pulmonary", "chest pain, chest tightness, angina, substernal pressure"),
                ("R06.02", "Shortness of breath", "Symptoms and signs", "Cardiovascular / Pulmonary", "shortness of breath, sob, dyspnea, labored breathing"),
                ("R50.9", "Fever, unspecified", "Symptoms and signs", "General Medicine", "fever, febrile, elevated temperature, chills")
            ]
            for code, desc, chp, dept, kw in codes:
                self.execute_query(
                    """
                    INSERT INTO icd10_directory (code, description, chapter, department, keywords)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (code, desc, chp, dept, kw),
                    commit=True
                )

        # 4. Initial Sample Clinical Note with AI Processing
        note_count = self.execute_query("SELECT COUNT(*) AS c FROM clinical_notes", fetch_one=True)["c"]
        if note_count == 0:
            sample_text = (
                "HISTORY OF PRESENT ILLNESS: 62-year-old male with persistent chest tightness radiating to the left shoulder "
                "and shortness of breath upon exertion. EKG showed sinus rhythm with ST depressions in leads V4-V6. Cardiac enzymes "
                "troponin I elevated. Patient denies fever, denies cough, and has no history of stroke. "
                "PLAN: Urgent cardiac catheterization, aspirin 325 mg PO, and heparin infusion."
            )
            note_id = self.execute_query(
                """
                INSERT INTO clinical_notes (
                    patient_id, author_id, title, department, transcription, word_count,
                    ai_status, review_status, predicted_department, prediction_confidence, model_version
                ) VALUES (
                    1, 2, 'Cardiology Initial Consult - Exertional Chest Tightness', 'Cardiovascular / Pulmonary',
                    %s, %s, 'completed', 'pending_review', 'Cardiovascular / Pulmonary', 0.885, 'v1.0.0-champion'
                )
                """,
                (sample_text, len(sample_text.split())),
                commit=True
            )

            # Sample Entities
            entities = [
                (note_id, "chest tightness", "symptom", 0, "positive", 51, 66),
                (note_id, "shortness of breath", "symptom", 0, "positive", 107, 126),
                (note_id, "troponin I elevated", "condition", 0, "positive", 204, 223),
                (note_id, "fever", "symptom", 1, "negated", 239, 244),
                (note_id, "cough", "symptom", 1, "negated", 253, 258),
                (note_id, "stroke", "condition", 1, "negated", 283, 289),
                (note_id, "aspirin", "medication", 0, "positive", 336, 343),
                (note_id, "heparin", "medication", 0, "positive", 360, 367),
            ]
            for nid, text, cat, neg, ctx, sc, ec in entities:
                self.execute_query(
                    """
                    INSERT INTO clinical_entities (note_id, entity_text, category, is_negated, context_type, start_char, end_char)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (nid, text, cat, bool(neg), ctx, sc, ec),
                    commit=True
                )

            # Sample ICD Suggestions
            suggestions = [
                (note_id, "I25.10", "Atherosclerotic heart disease of native coronary artery without angina pectoris", 0.89, 1, "Evidence: chest tightness, exertional dyspnea, ST depressions", "suggested"),
                (note_id, "I21.9", "Acute myocardial infarction, unspecified", 0.74, 2, "Evidence: elevated troponin I, ST depressions V4-V6", "suggested"),
                (note_id, "R07.9", "Chest pain, unspecified", 0.65, 3, "Evidence: persistent chest tightness radiating to left shoulder", "suggested")
            ]
            for nid, code, desc, conf, rnk, evid, st in suggestions:
                self.execute_query(
                    """
                    INSERT INTO note_icd_suggestions (note_id, icd_code, description, confidence_score, ranking, evidence_text, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (nid, code, desc, conf, rnk, evid, st),
                    commit=True
                )

            # Audit Log
            self.execute_query(
                """
                INSERT INTO audit_logs (user_id, user_email, action, entity_type, entity_id, details)
                VALUES (2, 'dr.chen@hospital.org', 'SEED_SAMPLE_NOTE', 'clinical_notes', %s, 'Generated seeded sample note and AI analysis.')
                """,
                (str(note_id),),
                commit=True
            )


# Global Database Instance
db = Database()
