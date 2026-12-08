-- ============================================================================
-- Clinical Documentation & Medical Coding Assistant
-- Analytical and Transactional Database Queries
-- ============================================================================

-- 1. Dashboard Summary KPI Metrics
-- Returns total notes, patients, AI-processed notes, pending reviews, accepted suggestions
SELECT 
    (SELECT COUNT(*) FROM clinical_notes) AS total_notes,
    (SELECT COUNT(*) FROM patients) AS total_patients,
    (SELECT COUNT(*) FROM clinical_notes WHERE ai_status = 'completed') AS ai_processed_notes,
    (SELECT COUNT(*) FROM clinical_notes WHERE review_status = 'pending_review') AS pending_reviews,
    (SELECT COUNT(*) FROM note_icd_suggestions WHERE status = 'accepted') AS accepted_icd_codes,
    (SELECT COUNT(*) FROM clinical_notes WHERE DATE(created_at) = CURRENT_DATE) AS notes_today;

-- 2. Notes Processed Distribution by Department
SELECT 
    COALESCE(department, 'Unassigned') AS department,
    COUNT(*) AS note_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM clinical_notes), 1) AS percentage
FROM clinical_notes
GROUP BY department
ORDER BY note_count DESC;

-- 3. AI Processing and Review Status Breakdown
SELECT 
    ai_status,
    review_status,
    COUNT(*) AS count
FROM clinical_notes
GROUP BY ai_status, review_status;

-- 4. Clinician Acceptance vs. Rejection Rates on ICD-10 Suggestions
SELECT 
    status,
    COUNT(*) AS count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM note_icd_suggestions), 1) AS percentage
FROM note_icd_suggestions
GROUP BY status;

-- 5. Audit Trail for Clinical Note Workflow
SELECT 
    al.id,
    al.timestamp,
    al.user_email,
    al.action,
    al.entity_type,
    al.entity_id,
    al.details
FROM audit_logs al
ORDER BY al.timestamp DESC
LIMIT 50;
