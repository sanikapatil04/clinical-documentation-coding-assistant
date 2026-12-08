import React, { useState, useEffect } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import {
  CheckSquare,
  CheckCircle2,
  XCircle,
  AlertCircle,
  RefreshCw,
  MessageSquare,
  ArrowRight,
  ShieldCheck,
  User,
  Clock,
  Send
} from 'lucide-react';
import { api } from '../services/api';

const DEPARTMENTS = [
  'Cardiovascular / Pulmonary',
  'Orthopedics',
  'Neurology',
  'Gastroenterology',
  'General Medicine',
  'Obstetrics / Gynecology',
  'Surgery',
  'Urology',
  'ENT / Otolaryngology',
  'Ophthalmology',
  'Hematology / Oncology',
  'Nephrology'
];

export default function ReviewFeedback() {
  const [searchParams, setSearchParams] = useSearchParams();
  const noteIdParam = searchParams.get('noteId');

  const [pendingNotes, setPendingNotes] = useState([]);
  const [selectedNoteId, setSelectedNoteId] = useState(noteIdParam || '');
  const [activeNote, setActiveNote] = useState(null);
  const [feedbackHistory, setFeedbackHistory] = useState([]);

  // Form review state
  const [departmentAccepted, setDepartmentAccepted] = useState(true);
  const [confirmedDept, setConfirmedDept] = useState('');
  const [codingAccepted, setCodingAccepted] = useState(true);
  const [confirmedIcd, setConfirmedIcd] = useState('');
  const [comments, setComments] = useState('');

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [statusMessage, setStatusMessage] = useState({ type: '', text: '' });

  // 1. Sync noteId from URL param
  useEffect(() => {
    if (noteIdParam && String(noteIdParam) !== String(selectedNoteId)) {
      setSelectedNoteId(String(noteIdParam));
    }
  }, [noteIdParam]);

  // 2. Load pending notes and feedback history
  const loadData = async () => {
    setLoading(true);
    setStatusMessage({ type: '', text: '' });
    try {
      const [notesRes, fbRes] = await Promise.all([
        api.getNotes({ review_status: 'pending_review' }),
        api.getFeedbackList()
      ]);
      const list = notesRes.notes || [];
      setPendingNotes(list);
      setFeedbackHistory(fbRes.feedback || []);

      if (!selectedNoteId && !noteIdParam && list.length > 0) {
        const firstId = String(list[0].id);
        setSelectedNoteId(firstId);
        setSearchParams({ noteId: firstId });
      }
    } catch (err) {
      console.warn('Could not load review queue:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleSelectNote = (id) => {
    const sId = String(id);
    setSelectedNoteId(sId);
    setSearchParams({ noteId: sId });
  };

  // 3. Load selected note details and reset transient review form state
  useEffect(() => {
    const fetchNote = async () => {
      if (!selectedNoteId) return;
      try {
        const res = await api.getNote(selectedNoteId);
        const n = res.note;
        setActiveNote(n);
        setDepartmentAccepted(true);
        setCodingAccepted(true);
        setComments('');
        setConfirmedDept(n.confirmed_department || n.predicted_department || n.department || '');
        if (n.icd_suggestions && n.icd_suggestions.length > 0) {
          setConfirmedIcd(n.icd_suggestions[0].icd_code);
        } else {
          setConfirmedIcd('');
        }
      } catch (err) {
        console.warn('Failed to load note details:', err);
        setActiveNote(null);
      }
    };
    fetchNote();
  }, [selectedNoteId]);

  const handleSubmitFeedback = async (e) => {
    e.preventDefault();
    if (!selectedNoteId || submitting) return;

    setSubmitting(true);
    setStatusMessage({ type: '', text: '' });
    try {
      await api.submitFeedback({
        note_id: parseInt(selectedNoteId, 10),
        confirmed_department: departmentAccepted ? (activeNote?.predicted_department || activeNote?.department || confirmedDept) : confirmedDept,
        confirmed_icd_code: confirmedIcd,
        is_department_accepted: departmentAccepted,
        is_coding_accepted: codingAccepted,
        comments: comments.trim() || 'Clinician validated AI documentation recommendations.'
      });
      setStatusMessage({ type: 'success', text: 'Clinician review and feedback successfully recorded in audit log.' });
      setComments('');
      loadData();
    } catch (err) {
      setStatusMessage({ type: 'error', text: err.message || 'Failed to submit clinician review.' });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* Page Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2>Clinician Review &amp; Feedback Workspace</h2>
          <p style={{ fontSize: '0.875rem', color: '#64748b' }}>
            Human-in-the-loop validation: review AI-suggested departments, verify extracted entities, and sign off on ICD-10 coding.
          </p>
        </div>

        <button className="btn btn-secondary btn-sm" onClick={loadData} title="Refresh queue">
          <RefreshCw size={15} />
          <span>Refresh Queue</span>
        </button>
      </div>

      {statusMessage.text && (
        <div className={statusMessage.type === 'success' ? 'toast-success' : 'toast-error'} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          {statusMessage.type === 'success' ? <CheckCircle2 size={16} /> : <AlertCircle size={16} />}
          <span>{statusMessage.text}</span>
        </div>
      )}

      {/* Review Queue and Active Form Grid */}
      <div className="grid-1-2">
        {/* Left: Pending Notes Queue */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">
              <Clock size={16} style={{ color: '#d97706' }} />
              Pending Review Queue ({pendingNotes.length})
            </div>
          </div>
          <div className="card-body" style={{ padding: '0.75rem', maxHeight: '550px', overflowY: 'auto' }}>
            {/* If selected note is not in pending queue (e.g. loaded via direct URL noteId), show it at top */}
            {activeNote && !pendingNotes.some((n) => String(n.id) === String(activeNote.id)) && (
              <div
                style={{
                  padding: '0.75rem',
                  borderRadius: '8px',
                  border: '1px solid #0284c7',
                  background: '#f0f9ff',
                  marginBottom: '0.75rem'
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.25rem' }}>
                  <span style={{ fontWeight: 700, fontSize: '0.85rem', color: '#0f172a' }}>
                    #{activeNote.id} — {activeNote.patient_name || 'Patient'}
                  </span>
                  <span className={`badge ${activeNote.review_status === 'confirmed' ? 'badge-success' : 'badge-neutral'}`} style={{ fontSize: '0.7rem' }}>
                    {activeNote.review_status || 'Active'}
                  </span>
                </div>
                <p style={{ fontSize: '0.8rem', color: '#475569', margin: '0 0 0.35rem 0', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                  {activeNote.title}
                </p>
                <span className="badge badge-info" style={{ fontSize: '0.7rem' }}>
                  Loaded via URL (?noteId={activeNote.id})
                </span>
              </div>
            )}

            {loading ? (
              <p style={{ textAlign: 'center', color: '#94a3b8', padding: '1rem' }}>Loading queue...</p>
            ) : pendingNotes.length === 0 && !activeNote ? (
              <div style={{ textAlign: 'center', padding: '2rem 1rem', color: '#10b981' }}>
                <CheckCircle2 size={24} style={{ margin: '0 auto 0.5rem auto' }} />
                <p style={{ fontWeight: 600 }}>All caught up!</p>
                <span style={{ fontSize: '0.775rem', color: '#64748b' }}>No pending clinician reviews at this time.</span>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                {pendingNotes.map((n) => {
                  const isSelected = String(n.id) === String(selectedNoteId);
                  return (
                    <div
                      key={n.id}
                      onClick={() => handleSelectNote(n.id)}
                      style={{
                        padding: '0.75rem',
                        borderRadius: '8px',
                        border: `1px solid ${isSelected ? '#0284c7' : '#e2e8f0'}`,
                        background: isSelected ? '#f0f9ff' : '#ffffff',
                        cursor: 'pointer',
                        transition: 'var(--transition)'
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.25rem' }}>
                        <span style={{ fontWeight: 700, fontSize: '0.85rem', color: '#0f172a' }}>
                          #{n.id} — {n.patient_name || 'Patient'}
                        </span>
                        <span className="badge badge-warning" style={{ fontSize: '0.7rem' }}>
                          Pending
                        </span>
                      </div>
                      <p style={{ fontSize: '0.8rem', color: '#475569', margin: '0 0 0.35rem 0', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                        {n.title}
                      </p>
                      <span className="badge badge-neutral" style={{ fontSize: '0.7rem' }}>
                        {n.predicted_department || n.department || 'General'}
                      </span>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* Right: Clinician Review & Feedback Form */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">
              <CheckSquare size={18} style={{ color: '#0284c7' }} />
              Encounter Review Workspace {activeNote && `(#${activeNote.id} — ${activeNote.patient_name || 'Patient'})`}
            </div>
            {activeNote && (
              <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                <span className={`badge ${activeNote.review_status === 'confirmed' ? 'badge-success' : activeNote.review_status === 'pending_review' ? 'badge-warning' : 'badge-neutral'}`} style={{ fontSize: '0.75rem' }}>
                  {activeNote.review_status === 'pending_review' ? 'Pending Review' : (activeNote.review_status || 'Draft')}
                </span>
                <Link to={`/analysis?noteId=${activeNote.id}`} className="btn btn-secondary btn-sm">
                  View Entity Graph
                </Link>
              </div>
            )}
          </div>

          <div className="card-body">
            {!activeNote ? (
              <div style={{ textAlign: 'center', padding: '3rem', color: '#94a3b8' }}>
                Select a pending clinical note from the left queue to conduct clinician review.
              </div>
            ) : (
              <form onSubmit={handleSubmitFeedback} style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                {/* 3-way Specialty / Department Summary */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '0.75rem' }}>
                  <div style={{ background: '#f8fafc', padding: '0.65rem 0.85rem', borderRadius: '6px', border: '1px solid #e2e8f0' }}>
                    <div style={{ fontSize: '0.7rem', color: '#64748b', textTransform: 'uppercase', fontWeight: 600 }}>Original Intake Dept</div>
                    <div style={{ fontWeight: 600, fontSize: '0.875rem', color: '#334155', marginTop: '0.2rem' }}>
                      {activeNote.department || 'Unassigned'}
                    </div>
                  </div>
                  <div style={{ background: '#eff6ff', padding: '0.65rem 0.85rem', borderRadius: '6px', border: '1px solid #bfdbfe' }}>
                    <div style={{ fontSize: '0.7rem', color: '#1d4ed8', textTransform: 'uppercase', fontWeight: 600 }}>AI Predicted Dept</div>
                    <div style={{ fontWeight: 700, fontSize: '0.875rem', color: '#1e40af', marginTop: '0.2rem' }}>
                      {activeNote.predicted_department || 'General Medicine'}
                      <span style={{ fontSize: '0.75rem', fontWeight: 400, marginLeft: '0.35rem', color: '#3b82f6' }}>
                        ({Math.round((activeNote.prediction_confidence || 0.8) * 100)}%)
                      </span>
                    </div>
                  </div>
                  <div style={{ background: '#f0fdf4', padding: '0.65rem 0.85rem', borderRadius: '6px', border: '1px solid #bbf7d0' }}>
                    <div style={{ fontSize: '0.7rem', color: '#15803d', textTransform: 'uppercase', fontWeight: 600 }}>Clinician Confirmed Dept</div>
                    <div style={{ fontWeight: 700, fontSize: '0.875rem', color: '#166534', marginTop: '0.2rem' }}>
                      {activeNote.confirmed_department || (departmentAccepted ? activeNote.predicted_department : confirmedDept) || 'Pending'}
                    </div>
                  </div>
                </div>

                {/* Note Excerpt */}
                <div style={{ background: '#f8fafc', padding: '0.85rem', borderRadius: '8px', border: '1px solid #e2e8f0' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.35rem' }}>
                    <strong style={{ fontSize: '0.85rem', color: '#0f172a' }}>{activeNote.title}</strong>
                    <span style={{ fontSize: '0.75rem', color: '#64748b' }}>Patient: {activeNote.patient_name}</span>
                  </div>
                  <p style={{ fontSize: '0.8rem', color: '#475569', maxHeight: '90px', overflowY: 'auto', lineHeight: 1.5 }}>
                    {activeNote.transcription}
                  </p>
                </div>

                {/* 1. Department Review Section */}
                <div style={{ border: '1px solid #e2e8f0', borderRadius: '8px', padding: '1rem' }}>
                  <h4 style={{ color: '#1e293b', marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    1. Specialty / Department Validation
                  </h4>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
                    <span style={{ fontSize: '0.875rem' }}>
                      AI Model Prediction:{' '}
                      <strong style={{ color: '#0284c7' }}>
                        {activeNote.predicted_department || 'General Medicine'}
                      </strong>{' '}
                      ({Math.round((activeNote.prediction_confidence || 0.8) * 100)}% model score)
                    </span>

                    <div style={{ display: 'flex', gap: '0.5rem', marginLeft: 'auto' }}>
                      <button
                        type="button"
                        className={`btn btn-sm ${departmentAccepted ? 'btn-success' : 'btn-secondary'}`}
                        onClick={() => setDepartmentAccepted(true)}
                      >
                        <CheckCircle2 size={14} />
                        <span>Accept Department</span>
                      </button>
                      <button
                        type="button"
                        className={`btn btn-sm ${!departmentAccepted ? 'btn-primary' : 'btn-secondary'}`}
                        onClick={() => setDepartmentAccepted(false)}
                      >
                        <span>Change / Correct</span>
                      </button>
                    </div>
                  </div>

                  {!departmentAccepted && (
                    <div className="form-group" style={{ marginTop: '0.75rem', marginBottom: 0 }}>
                      <label className="form-label">Corrected Specialty Department</label>
                      <select
                        className="form-select"
                        value={confirmedDept}
                        onChange={(e) => setConfirmedDept(e.target.value)}
                      >
                        {DEPARTMENTS.map((dept) => (
                          <option key={dept} value={dept}>{dept}</option>
                        ))}
                      </select>
                    </div>
                  )}
                </div>

                {/* 2. Coding Review Section */}
                <div style={{ border: '1px solid #e2e8f0', borderRadius: '8px', padding: '1rem' }}>
                  <h4 style={{ color: '#1e293b', marginBottom: '0.5rem' }}>
                    2. ICD-10-CM Code Sign-Off
                  </h4>

                  {activeNote.icd_suggestions && activeNote.icd_suggestions.length > 0 ? (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', marginBottom: '0.75rem' }}>
                      {activeNote.icd_suggestions.map((sug) => (
                        <div
                          key={sug.id}
                          style={{
                            padding: '0.6rem 0.85rem',
                            borderRadius: '6px',
                            background: confirmedIcd === sug.icd_code ? '#f0fdf4' : '#ffffff',
                            border: `1px solid ${confirmedIcd === sug.icd_code ? '#86efac' : '#e2e8f0'}`,
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center'
                          }}
                        >
                          <div>
                            <strong style={{ fontFamily: 'monospace', color: '#0284c7' }}>{sug.icd_code}</strong>
                            <span style={{ marginLeft: '0.5rem', fontSize: '0.825rem' }}>{sug.description}</span>
                          </div>
                          <button
                            type="button"
                            className={`btn btn-sm ${confirmedIcd === sug.icd_code ? 'btn-success' : 'btn-secondary'}`}
                            onClick={() => {
                              setConfirmedIcd(sug.icd_code);
                              setCodingAccepted(true);
                            }}
                          >
                            {confirmedIcd === sug.icd_code ? 'Selected' : 'Select Code'}
                          </button>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p style={{ color: '#94a3b8', fontSize: '0.85rem' }}>No ICD recommendations pre-generated.</p>
                  )}
                </div>

                {/* 3. Clinician Comments */}
                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label">Clinician Sign-off Notes &amp; Rationale</label>
                  <textarea
                    className="form-textarea"
                    style={{ minHeight: '80px' }}
                    placeholder="Enter clinical rationale, documentation notes, or coding confirmation comments..."
                    value={comments}
                    onChange={(e) => setComments(e.target.value)}
                  />
                </div>

                {/* Submit Action */}
                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem' }}>
                  <button type="submit" className="btn btn-primary" disabled={submitting}>
                    <Send size={15} />
                    <span>{submitting ? 'Recording Feedback...' : 'Submit Clinician Sign-Off'}</span>
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      </div>

      {/* Audit History of Recent Clinician Reviews */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <ShieldCheck size={18} style={{ color: '#10b981' }} />
            Completed Clinician Reviews &amp; Feedback Audit ({feedbackHistory.length})
          </div>
        </div>
        <div className="table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th>Log ID</th>
                <th>Encounter Note</th>
                <th>Reviewer</th>
                <th>Dept Confirmed</th>
                <th>ICD-10 Confirmed</th>
                <th>Dept Concordance</th>
                <th>Clinician Rationale</th>
                <th>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {feedbackHistory.length === 0 ? (
                <tr>
                  <td colSpan="8" style={{ textAlign: 'center', padding: '2rem', color: '#94a3b8' }}>
                    No clinician reviews logged in database yet.
                  </td>
                </tr>
              ) : (
                feedbackHistory.map((fb) => (
                  <tr key={fb.id}>
                    <td><code>#{fb.id}</code></td>
                    <td><strong>{fb.note_title || `Note #${fb.note_id}`}</strong></td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                        <User size={13} style={{ color: '#0284c7' }} />
                        <span>{fb.reviewer_name || fb.reviewer_email || 'Dr. Chen'}</span>
                      </div>
                    </td>
                    <td>
                      <span className="badge badge-info">{fb.confirmed_department || 'General'}</span>
                    </td>
                    <td>
                      <strong style={{ fontFamily: 'monospace' }}>{fb.confirmed_icd_code || 'N/A'}</strong>
                    </td>
                    <td>
                      <span className={`badge ${fb.is_department_accepted ? 'badge-success' : 'badge-warning'}`}>
                        {fb.is_department_accepted ? 'Concordant' : 'Corrected'}
                      </span>
                    </td>
                    <td style={{ maxWidth: '200px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                      {fb.comments || 'Confirmed'}
                    </td>
                    <td style={{ fontSize: '0.775rem', color: '#64748b' }}>
                      {fb.created_at ? new Date(fb.created_at).toLocaleString() : 'N/A'}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
