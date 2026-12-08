import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  FilePlus,
  Cpu,
  Save,
  Users,
  AlertCircle,
  CheckCircle2,
  Sparkles,
  ClipboardList
} from 'lucide-react';
import { api } from '../services/api';

const CLINICAL_TEMPLATES = [
  {
    name: 'Cardiology (Acute Coronary Syndrome)',
    department: 'Cardiovascular / Pulmonary',
    title: 'Cardiology Consult - Exertional Chest Pain & ST Changes',
    text: `HISTORY OF PRESENT ILLNESS: 64-year-old male presents with acute substernal chest tightness radiating to the left arm and dyspnea on exertion. EKG demonstrates ST-segment depressions in lateral leads. Troponin I elevated at 2.4 ng/mL. Patient denies fever, denies cough, and has no history of gastrointestinal bleeding.
MEDICATIONS: Aspirin 81 mg daily, atorvastatin 40 mg PO daily.
PHYSICAL EXAMINATION: BP 148/92, HR 88, SpO2 96% on room air. Lungs clear to auscultation bilaterally.
IMPRESSION: Non-ST elevation myocardial infarction (NSTEMI), acute coronary syndrome. Plan for urgent cardiac catheterization.`
  },
  {
    name: 'Orthopedics (Meniscal Tear / Arthroscopy)',
    department: 'Orthopedics',
    title: 'Operative Report - Left Knee Arthroscopy & Meniscectomy',
    text: `PREOPERATIVE DIAGNOSIS: Left knee medial meniscal tear.
POSTOPERATIVE DIAGNOSIS: Complex tear of posterior horn of medial meniscus, left knee.
PROCEDURE PERFORMED: Left knee arthroscopy with partial medial meniscectomy and chondroplasty.
FINDINGS: The patellofemoral joint demonstrated grade II chondromalacia. A complex bucket-handle tear of the medial meniscus was identified and debrided back to a stable vascular rim. Patient tolerated procedure well with no acute complications.`
  },
  {
    name: 'Neurology (Chronic Migraine)',
    department: 'Neurology',
    title: 'Neurology Follow-up - Refractory Migraine with Aura',
    text: `CHIEF COMPLAINT: Recurrent throbbing unilateral headaches with visual photophobia and nausea.
HISTORY OF PRESENT ILLNESS: 42-year-old female with a 10-year history of migraine with aura reports worsening headache frequency over the past three months. She denies syncope, denies focal motor weakness, and has no history of seizure disorder.
MEDICATIONS: Sumatriptan 50 mg as needed, propranolol 40 mg daily.
ASSESSMENT & PLAN: Chronic migraine without status migrainosus. Increase propranolol prophylaxis; continue triptan abortive therapy.`
  }
];

export default function NewClinicalNote() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const initialPatientId = searchParams.get('patientId') || '';
  const [patients, setPatients] = useState([]);
  const [patientId, setPatientId] = useState(initialPatientId);
  const [title, setTitle] = useState('');
  const [department, setDepartment] = useState('Cardiovascular / Pulmonary');
  const [transcription, setTranscription] = useState('');

  const [saving, setSaving] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchPatients = async () => {
      try {
        const res = await api.getPatients();
        const list = res.patients || [];
        setPatients(list);
        if (initialPatientId && list.some((p) => String(p.id) === String(initialPatientId))) {
          setPatientId(String(initialPatientId));
        } else if (list.length > 0) {
          setPatientId(String(list[0].id));
        }
      } catch (err) {
        console.warn('Could not load patients list:', err);
      }
    };
    fetchPatients();
  }, []);

  const handleApplyTemplate = (tmpl) => {
    setTitle(tmpl.title);
    setDepartment(tmpl.department);
    setTranscription(tmpl.text);
    setError(null);
  };

  const handleSaveDraft = async () => {
    if (!title.trim() || !transcription.trim()) {
      setError('Please provide both note title and clinical transcription text.');
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const res = await api.createNote({
        title,
        transcription,
        department,
        patient_id: patientId || null,
      });
      navigate(`/notes`);
    } catch (err) {
      setError(err.message || 'Failed to save note draft.');
    } finally {
      setSaving(false);
    }
  };

  const handleAnalyzeNow = async () => {
    if (!title.trim() || !transcription.trim()) {
      setError('Please provide both note title and clinical transcription text before analyzing.');
      return;
    }
    setAnalyzing(true);
    setError(null);
    try {
      const res = await api.processNote({
        title,
        transcription,
        department,
        patient_id: patientId || null,
      });
      navigate(`/analysis?noteId=${res.note_id}`);
    } catch (err) {
      setError(err.message || 'AI processing pipeline failed.');
    } finally {
      setAnalyzing(false);
    }
  };

  const wordCount = transcription.trim() ? transcription.trim().split(/\s+/).length : 0;
  const charCount = transcription.length;

  return (
    <div style={{ maxWidth: '900px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2>New Clinical Note &amp; AI Analysis</h2>
          <p style={{ fontSize: '0.875rem', color: '#64748b' }}>
            Draft a clinical encounter note or select a sample note template for instant NLP processing.
          </p>
        </div>
      </div>

      {error && (
        <div className="toast-error" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {/* Quick Template Selector */}
      <div className="card" style={{ padding: '0.85rem 1.25rem', backgroundColor: '#f0f9ff', borderColor: '#bae6fd' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
          <Sparkles size={16} style={{ color: '#0284c7' }} />
          <strong style={{ fontSize: '0.825rem', color: '#0369a1' }}>
            SAMPLE CLINICAL TEMPLATES:
          </strong>
        </div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
          {CLINICAL_TEMPLATES.map((tmpl, idx) => (
            <button
              key={idx}
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => handleApplyTemplate(tmpl)}
              style={{ fontSize: '0.775rem' }}
            >
              <ClipboardList size={13} style={{ color: '#0284c7' }} />
              <span>{tmpl.name}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Note Form Card */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <FilePlus size={18} style={{ color: '#0284c7' }} />
            Clinical Note Details
          </div>
          <span style={{ fontSize: '0.8rem', color: '#64748b' }}>
            {wordCount} words • {charCount} characters
          </span>
        </div>

        <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div className="grid-2">
            <div className="form-group" style={{ marginBottom: 0 }}>
              <label className="form-label">Synthetic Patient</label>
              <select
                className="form-select"
                value={patientId}
                onChange={(e) => setPatientId(e.target.value)}
              >
                {patients.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.patient_id} — {p.full_name} ({p.gender}, Age {p.age})
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group" style={{ marginBottom: 0 }}>
              <label className="form-label">Clinical Department (Pre-Classification)</label>
              <select
                className="form-select"
                value={department}
                onChange={(e) => setDepartment(e.target.value)}
              >
                <option value="Cardiovascular / Pulmonary">Cardiovascular / Pulmonary</option>
                <option value="Orthopedics">Orthopedics</option>
                <option value="Neurology">Neurology</option>
                <option value="Gastroenterology">Gastroenterology</option>
                <option value="General Medicine">General Medicine</option>
                <option value="Obstetrics / Gynecology">Obstetrics / Gynecology</option>
                <option value="Surgery">Surgery</option>
                <option value="Urology">Urology</option>
                <option value="ENT / Otolaryngology">ENT / Otolaryngology</option>
                <option value="Ophthalmology">Ophthalmology</option>
                <option value="Hematology / Oncology">Hematology / Oncology</option>
                <option value="Nephrology">Nephrology</option>
              </select>
            </div>
          </div>

          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">Encounter Title / Subject</label>
            <input
              type="text"
              className="form-input"
              placeholder="e.g. Cardiology Initial Consult - Exertional Chest Tightness"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>

          <div className="form-group" style={{ marginBottom: 0 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <label className="form-label">Clinical Transcription Text</label>
              <span style={{ fontSize: '0.75rem', color: '#94a3b8' }}>
                Include History of Present Illness, Physical Exam, and Plan
              </span>
            </div>
            <textarea
              className="form-textarea"
              style={{ minHeight: '260px' }}
              placeholder="Type or paste physician clinical transcription notes here..."
              value={transcription}
              onChange={(e) => setTranscription(e.target.value)}
            />
          </div>

          {/* Action Buttons */}
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '0.5rem', paddingTop: '1rem', borderTop: '1px solid #e2e8f0' }}>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleSaveDraft}
              disabled={saving || analyzing}
            >
              <Save size={16} />
              <span>{saving ? 'Saving Draft...' : 'Save as Draft'}</span>
            </button>

            <button
              type="button"
              className="btn btn-primary"
              onClick={handleAnalyzeNow}
              disabled={saving || analyzing}
              style={{ backgroundColor: '#0284c7', borderColor: '#0284c7' }}
            >
              <Cpu size={16} className={analyzing ? 'spin' : ''} />
              <span>{analyzing ? 'Running AI Engine...' : 'Analyze with Clinical AI'}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
