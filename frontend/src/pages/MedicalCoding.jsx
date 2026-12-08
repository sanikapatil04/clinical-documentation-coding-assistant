import React, { useState, useEffect } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import {
  Code2,
  CheckCircle2,
  XCircle,
  Edit3,
  Search,
  AlertTriangle,
  RefreshCw,
  ArrowRight,
  HelpCircle,
  FileText
} from 'lucide-react';
import { api } from '../services/api';
import ClinicalSafetyNotice from '../components/ClinicalSafetyNotice';

export default function MedicalCoding() {
  const [searchParams, setSearchParams] = useSearchParams();
  const noteIdParam = searchParams.get('noteId');

  const [notesList, setNotesList] = useState([]);
  const [selectedNoteId, setSelectedNoteId] = useState(noteIdParam || '');
  const [noteData, setNoteData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [actionSuccess, setActionSuccess] = useState('');

  // Alternative code modal
  const [modalOpen, setModalOpen] = useState(false);
  const [currentSuggestion, setCurrentSuggestion] = useState(null);
  const [icdSearch, setIcdSearch] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [customComment, setCustomComment] = useState('');
  const [submittingAction, setSubmittingAction] = useState(false);

  // Synchronize when URL search param changes
  useEffect(() => {
    if (noteIdParam && String(noteIdParam) !== String(selectedNoteId)) {
      setSelectedNoteId(String(noteIdParam));
    }
  }, [noteIdParam]);

  useEffect(() => {
    const fetchNotes = async () => {
      try {
        const res = await api.getNotes();
        const list = res.notes || [];
        setNotesList(list);

        if (noteIdParam) {
          setSelectedNoteId(String(noteIdParam));
        } else if (list.length > 0) {
          setSelectedNoteId(String(list[0].id));
          setSearchParams({ noteId: String(list[0].id) });
        }
      } catch (err) {
        console.warn('Failed to fetch notes list:', err);
      }
    };
    fetchNotes();
  }, []);

  const fetchNoteDetail = async (id, clearSuccess = true) => {
    if (!id) return;
    setLoading(true);
    setError(null);
    if (clearSuccess) setActionSuccess('');
    try {
      const res = await api.getNote(id);
      if (res && res.note) {
        setNoteData(res.note);
      } else {
        setError(`Clinical note #${id} was not found.`);
        setNoteData(null);
      }
    } catch (err) {
      setError(err.message || `Failed to retrieve clinical note #${id}.`);
      setNoteData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (selectedNoteId) {
      fetchNoteDetail(selectedNoteId);
    }
  }, [selectedNoteId]);

  const handleSelectNote = (id) => {
    setSelectedNoteId(id);
    setSearchParams({ noteId: id });
  };

  const handleReviewAction = async (suggestionId, status, confirmedCode = null, commentOverride = null) => {
    setSubmittingAction(true);
    setError(null);
    try {
      await api.reviewCodingSuggestion({
        note_id: parseInt(selectedNoteId, 10),
        suggestion_id: suggestionId,
        status,
        confirmed_code: confirmedCode,
        comments: commentOverride || customComment || `Clinician marked suggestion as ${status}.`
      });
      setActionSuccess(`ICD-10 code suggestion marked as ${status.toUpperCase()}.`);
      setModalOpen(false);
      setCustomComment('');
      fetchNoteDetail(selectedNoteId, false);
    } catch (err) {
      setError(err.message || 'Failed to submit review action.');
    } finally {
      setSubmittingAction(false);
    }
  };

  const handleSearchDirectory = async (q) => {
    setIcdSearch(q);
    if (q.length >= 2) {
      try {
        const res = await api.searchICD10(q);
        setSearchResults(res.codes || []);
      } catch (err) {
        console.warn('ICD search failed:', err);
      }
    } else {
      setSearchResults([]);
    }
  };

  const suggestions = noteData?.icd_suggestions || [];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* Header & Selector */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2>Medical Coding Assistance (ICD-10-CM)</h2>
          <p style={{ fontSize: '0.875rem', color: '#64748b' }}>
            Evidence-grounded ICD-10 diagnostic code recommendations generated for clinician review and verification.
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569' }}>Select Clinical Note:</label>
          <select
            className="form-select"
            style={{ width: '280px' }}
            value={selectedNoteId}
            onChange={(e) => handleSelectNote(e.target.value)}
          >
            {selectedNoteId && !notesList.some((n) => String(n.id) === String(selectedNoteId)) && (
              <option value={selectedNoteId}>
                #{selectedNoteId} — {noteData?.title || (error ? 'Not Found' : 'Selected Encounter')}
              </option>
            )}
            {notesList.map((n) => (
              <option key={n.id} value={n.id}>
                #{n.id} — {n.title}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Clinical Safety Notice (single instance) */}
      <ClinicalSafetyNotice variant="full" />

      {actionSuccess && (
        <div className="toast-success" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <CheckCircle2 size={16} />
          <span>{actionSuccess}</span>
        </div>
      )}

      {error && (
        <div className="toast-error" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <AlertTriangle size={16} />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '280px', gap: '1rem' }}>
          <RefreshCw size={26} className="spin" style={{ color: '#0284c7' }} />
          <p style={{ color: '#64748b' }}>Loading ICD-10 recommendation candidates and clinical evidence...</p>
        </div>
      ) : !noteData ? (
        <div className="card" style={{ padding: '3rem', textAlign: 'center', color: '#94a3b8' }}>
          Select a clinical note to inspect ICD-10 recommendations.
        </div>
      ) : (
        <>
          {/* Note Context Summary Card */}
          <div className="card" style={{ padding: '1rem 1.25rem', background: '#ffffff' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
              <div>
                <span style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>CURRENT ENCOUNTER</span>
                <h4 style={{ margin: '0.2rem 0', color: '#0f172a' }}>
                  #{noteData.id} — {noteData.title}
                </h4>
                <span style={{ fontSize: '0.825rem', color: '#64748b' }}>
                  Patient: <strong>{noteData.patient_name || 'Synthetic Patient'}</strong> • Specialty: <span className="badge badge-info">{noteData.predicted_department || noteData.department || 'General'}</span>
                </span>
              </div>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <span className={`badge ${noteData.review_status === 'confirmed' ? 'badge-success' : 'badge-warning'}`}>
                  Review Status: {noteData.review_status}
                </span>
                <Link to={`/analysis?noteId=${noteData.id}`} className="btn btn-secondary btn-sm">
                  <FileText size={14} />
                  <span>View Full Note</span>
                </Link>
              </div>
            </div>
          </div>

          {/* Ranked ICD-10 Suggestions */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <h3 style={{ fontSize: '1.05rem', color: '#1e293b', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Code2 size={18} style={{ color: '#0284c7' }} />
              Ranked ICD-10-CM Recommendations ({suggestions.length})
            </h3>
            <p style={{ fontSize: '0.78rem', color: '#64748b', marginTop: '-0.5rem' }}>
              The percentage shown is a heuristic relevance score based on documented-entity and keyword overlap with the verified directory — it is a ranking aid, not a probability, match likelihood, or measure of clinical certainty.
            </p>

            {suggestions.length === 0 ? (
              <div className="card" style={{ padding: '2.5rem', textAlign: 'center', color: '#94a3b8' }}>
                <AlertTriangle size={24} style={{ margin: '0 auto 0.5rem auto', color: '#f59e0b' }} />
                <p>No suitable verified ICD-10-CM code was found in the curated directory for this note. Manual lookup in the complete official code set may be required.</p>
                <Link to={`/analysis?noteId=${noteData.id}`} className="btn btn-primary btn-sm" style={{ marginTop: '0.75rem' }}>
                  Run AI Pipeline
                </Link>
              </div>
            ) : (
              suggestions.map((sug, idx) => {
                const isAccepted = sug.status === 'accepted';
                const isRejected = sug.status === 'rejected';
                const isModified = sug.status === 'modified';

                return (
                  <div
                    key={sug.id || idx}
                    className="card"
                    style={{
                      borderLeft: `5px solid ${isAccepted ? '#10b981' : isRejected ? '#ef4444' : isModified ? '#f59e0b' : '#0284c7'}`,
                    }}
                  >
                    <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '0.5rem' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                          <span
                            style={{
                              background: '#f1f5f9',
                              color: '#334155',
                              padding: '0.35rem 0.65rem',
                              borderRadius: '6px',
                              fontFamily: 'monospace',
                              fontWeight: 700,
                              fontSize: '1.1rem',
                              border: '1px solid #cbd5e1'
                            }}
                          >
                            {sug.icd_code}
                          </span>
                          <div>
                            <h4 style={{ margin: 0, color: '#0f172a' }}>{sug.description}</h4>
                            <span style={{ fontSize: '0.75rem', color: '#64748b' }}>
                              Recommendation Rank #{sug.ranking || idx + 1}
                            </span>
                          </div>
                        </div>

                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                          <span
                            className={`badge ${
                              isAccepted ? 'badge-success' : isRejected ? 'badge-danger' : isModified ? 'badge-warning' : 'badge-neutral'
                            }`}
                          >
                            {sug.status?.toUpperCase()}
                          </span>
                          <span
                            className="badge badge-neutral"
                            title="Heuristic relevance score (entity/keyword overlap), not a probability or clinical certainty"
                            style={{ fontSize: '0.8rem', fontWeight: 600, color: '#0284c7' }}
                          >
                            Relevance {Math.round((sug.confidence_score || 0.75) * 100)}
                          </span>
                        </div>
                      </div>

                      {/* Evidence Text */}
                      {sug.evidence_text && (
                        <div style={{ background: '#f8fafc', padding: '0.65rem 0.85rem', borderRadius: '6px', border: '1px solid #e2e8f0', fontSize: '0.825rem', color: '#475569' }}>
                          <strong>Clinical Grounding:</strong> {sug.evidence_text}
                        </div>
                      )}

                      {/* Unspecified-code specificity notice */}
                      {(sug.description || '').toLowerCase().includes('unspecified') && (
                        <div style={{ display: 'flex', alignItems: 'flex-start', gap: '0.45rem', background: '#fffbeb', border: '1px solid #fde68a', borderRadius: '6px', padding: '0.55rem 0.75rem', fontSize: '0.78rem', color: '#92400e' }}>
                          <HelpCircle size={15} style={{ flexShrink: 0, marginTop: '1px' }} />
                          <span>
                            This is an unspecified-category code. The note documents greater specificity (e.g. infarct location), but the verified directory does not include a more specific code — a qualified coder should consult the full ICD-10-CM before finalizing.
                          </span>
                        </div>
                      )}

                      {/* Actions */}
                      <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.5rem', marginTop: '0.5rem' }}>
                        <button
                          className={`btn btn-sm ${isAccepted ? 'btn-success' : 'btn-secondary'}`}
                          onClick={() => handleReviewAction(sug.id, 'accepted')}
                          disabled={submittingAction || isAccepted}
                          title={isAccepted ? 'Already confirmed — modify or revoke below to revise' : 'Confirm this code as clinically accurate'}
                        >
                          <CheckCircle2 size={14} />
                          <span>{isAccepted ? 'Confirmed' : 'Confirm Code'}</span>
                        </button>

                        <button
                          className={`btn btn-sm ${isRejected ? 'btn-danger' : 'btn-secondary'}`}
                          onClick={() => handleReviewAction(sug.id, 'rejected', null, isAccepted ? 'Revoked previous acceptance' : undefined)}
                          disabled={submittingAction || isRejected}
                          title={isAccepted ? 'Revoke acceptance — marks this suggestion as rejected' : (isRejected ? 'Already rejected — use Confirm Code to revise' : 'Reject this code recommendation')}
                        >
                          <XCircle size={14} />
                          <span>{isRejected ? 'Rejected' : (isAccepted ? 'Revoke' : 'Reject')}</span>
                        </button>

                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => {
                            setCurrentSuggestion(sug);
                            setModalOpen(true);
                          }}
                          disabled={submittingAction}
                          title="Select an alternative code or enter manual correction"
                        >
                          <Edit3 size={14} />
                          <span>Modify / Alternate</span>
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })
            )}
          </div>

          {/* Alternative Code Selection Modal */}
          {modalOpen && (
            <div className="modal-overlay">
              <div className="modal-dialog" style={{ maxWidth: '600px' }}>
                <div className="card-header">
                  <div className="card-title">
                    <Edit3 size={18} style={{ color: '#0284c7' }} />
                    Select Alternative ICD-10 Code
                  </div>
                </div>

                <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                  <p style={{ fontSize: '0.85rem', color: '#475569' }}>
                    Replace suggestion <code>{currentSuggestion?.icd_code}</code> with an alternative verified code from the ICD-10-CM directory.
                  </p>

                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label className="form-label">Search Verified ICD-10 Directory</label>
                    <div style={{ position: 'relative' }}>
                      <Search size={15} style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
                      <input
                        type="text"
                        className="form-input"
                        style={{ paddingLeft: '32px' }}
                        placeholder="Search by code (e.g. I25) or keyword (e.g. coronary, diabetes)..."
                        value={icdSearch}
                        onChange={(e) => handleSearchDirectory(e.target.value)}
                      />
                    </div>
                  </div>

                  {searchResults.length > 0 ? (
                    <div style={{ maxHeight: '180px', overflowY: 'auto', border: '1px solid #e2e8f0', borderRadius: '6px' }}>
                      {searchResults.map((code) => (
                        <div
                          key={code.code}
                          style={{
                            padding: '0.5rem 0.75rem',
                            borderBottom: '1px solid #f1f5f9',
                            display: 'flex',
                            justifyContent: 'space-between',
                            alignItems: 'center',
                            cursor: 'pointer'
                          }}
                          onClick={() => handleReviewAction(currentSuggestion?.id, 'modified', code.code)}
                        >
                          <div>
                            <strong style={{ fontFamily: 'monospace', color: '#0284c7' }}>{code.code}</strong>
                            <p style={{ margin: 0, fontSize: '0.775rem', color: '#475569' }}>{code.description}</p>
                          </div>
                          <button type="button" className="btn btn-secondary btn-sm" style={{ flexShrink: 0 }}>
                            Select
                          </button>
                        </div>
                      ))}
                    </div>
                  ) : icdSearch.trim().length >= 2 ? (
                    <p style={{ fontSize: '0.8rem', color: '#64748b', margin: 0 }}>
                      No verified ICD-10-CM codes matched "{icdSearch.trim()}".
                    </p>
                  ) : null}

                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label className="form-label">Clinician Comments / Justification</label>
                    <textarea
                      className="form-textarea"
                      style={{ minHeight: '80px' }}
                      placeholder="Optional explanation for audit logging..."
                      value={customComment}
                      onChange={(e) => setCustomComment(e.target.value)}
                    />
                  </div>

                  <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '0.5rem' }}>
                    <button className="btn btn-secondary" onClick={() => setModalOpen(false)}>
                      Cancel
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
