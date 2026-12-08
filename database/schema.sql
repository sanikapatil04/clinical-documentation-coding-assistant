-- ============================================================================
-- Clinical Documentation & Medical Coding Assistant
-- Complete Relational Database Schema (Stage 3)
-- Compatible with PostgreSQL 14+ and SQLite 3
-- ============================================================================

-- 1. USERS & ACCESS CONTROL TABLE
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    salt VARCHAR(64) NOT NULL,
    name VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'clinician', -- 'admin', 'clinician'
    department VARCHAR(100),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP WITH TIME ZONE
);

-- 2. SYNTHETIC PATIENTS TABLE
CREATE TABLE IF NOT EXISTS patients (
    id SERIAL PRIMARY KEY,
    patient_id VARCHAR(50) UNIQUE NOT NULL, -- e.g. SYNTH-001
    full_name VARCHAR(255) NOT NULL,
    age INT NOT NULL,
    gender VARCHAR(20) NOT NULL,
    dob DATE,
    blood_type VARCHAR(10),
    primary_condition VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 3. CLINICAL NOTES TABLE
CREATE TABLE IF NOT EXISTS clinical_notes (
    id SERIAL PRIMARY KEY,
    patient_id INT REFERENCES patients(id) ON DELETE SET NULL,
    author_id INT REFERENCES users(id) ON DELETE SET NULL,
    title VARCHAR(255) NOT NULL,
    department VARCHAR(100),
    transcription TEXT NOT NULL,
    word_count INT DEFAULT 0,
    ai_status VARCHAR(50) DEFAULT 'unprocessed', -- 'unprocessed', 'processing', 'completed', 'failed'
    review_status VARCHAR(50) DEFAULT 'pending_review', -- 'pending_review', 'confirmed', 'corrected', 'rejected'
    predicted_department VARCHAR(100),
    prediction_confidence FLOAT,
    model_version VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 4. CLINICAL EXTRACTED ENTITIES TABLE
CREATE TABLE IF NOT EXISTS clinical_entities (
    id SERIAL PRIMARY KEY,
    note_id INT REFERENCES clinical_notes(id) ON DELETE CASCADE,
    entity_text VARCHAR(255) NOT NULL,
    category VARCHAR(50) NOT NULL, -- 'symptom', 'condition', 'medication', 'anatomy', 'procedure'
    is_negated BOOLEAN DEFAULT FALSE,
    context_type VARCHAR(50) DEFAULT 'positive', -- 'positive', 'negated', 'historical'
    start_char INT,
    end_char INT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 5. VERIFIED ICD-10 DIRECTORY TABLE
CREATE TABLE IF NOT EXISTS icd10_directory (
    id SERIAL PRIMARY KEY,
    code VARCHAR(20) UNIQUE NOT NULL,
    description TEXT NOT NULL,
    chapter VARCHAR(100),
    department VARCHAR(100),
    keywords TEXT, -- comma-delimited clinical keywords
    is_active BOOLEAN DEFAULT TRUE
);

-- 6. NOTE ICD-10 RECOMMENDATIONS TABLE
CREATE TABLE IF NOT EXISTS note_icd_suggestions (
    id SERIAL PRIMARY KEY,
    note_id INT REFERENCES clinical_notes(id) ON DELETE CASCADE,
    icd_code VARCHAR(20) NOT NULL,
    description TEXT NOT NULL,
    confidence_score FLOAT,
    ranking INT DEFAULT 1,
    evidence_text TEXT,
    status VARCHAR(50) DEFAULT 'suggested', -- 'suggested', 'accepted', 'rejected', 'modified'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 7. CLINICIAN REVIEW & FEEDBACK TABLE
CREATE TABLE IF NOT EXISTS clinical_feedback (
    id SERIAL PRIMARY KEY,
    note_id INT REFERENCES clinical_notes(id) ON DELETE CASCADE,
    user_id INT REFERENCES users(id) ON DELETE SET NULL,
    original_department VARCHAR(100),
    confirmed_department VARCHAR(100),
    original_icd_code VARCHAR(20),
    confirmed_icd_code VARCHAR(20),
    is_department_accepted BOOLEAN,
    is_coding_accepted BOOLEAN,
    comments TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 8. AUDIT LOGS TABLE
CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id) ON DELETE SET NULL,
    user_email VARCHAR(255),
    action VARCHAR(100) NOT NULL, -- 'LOGIN', 'CREATE_NOTE', 'RUN_AI_ANALYSIS', 'SUBMIT_FEEDBACK', etc.
    entity_type VARCHAR(50),
    entity_id VARCHAR(50),
    details TEXT,
    ip_address VARCHAR(50),
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- PERFORMANCE INDEXES
CREATE INDEX IF NOT EXISTS idx_notes_patient ON clinical_notes(patient_id);
CREATE INDEX IF NOT EXISTS idx_notes_ai_status ON clinical_notes(ai_status);
CREATE INDEX IF NOT EXISTS idx_notes_review_status ON clinical_notes(review_status);
CREATE INDEX IF NOT EXISTS idx_entities_note ON clinical_entities(note_id);
CREATE INDEX IF NOT EXISTS idx_suggestions_note ON note_icd_suggestions(note_id);
CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_logs(timestamp);
