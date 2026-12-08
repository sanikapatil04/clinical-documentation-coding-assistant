import React, { useState, useEffect } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import {
  Cpu,
  Activity,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Clock,
  ArrowRight,
  RefreshCw,
  Tag,
  Stethoscope,
  Pill,
  Layers,
  HeartHandshake
} from 'lucide-react';
import { api } from '../services/api';

export default function AIAnalysis() {
  const [searchParams, setSearchParams] = useSearchParams();
  const noteIdParam = searchParams.get('noteId');

  const [notesList, setNotesList] = useState([]);
  const [selectedNoteId, setSelectedNoteId] = useState(noteIdParam || '');
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [reprocessing, setReprocessing] = useState(false);
  const [error, setError] = useState(null);
  const [actionMsg, setActionMsg] = useState('');
  const [entityFilter, setEntityFilter] = useState('all');
  const [assertionFilter, setAssertionFilter] = useState('all');

  // Synchronize with URL search param
  useEffect(() => {
    if (noteIdParam && noteIdParam !== selectedNoteId) {
      setSelectedNoteId(noteIdParam);
    }
  }, [noteIdParam]);

  // Fetch available notes for the selector
  useEffect(() => {
    const loadNotes = async () => {
      try {
        const res = await api.getNotes();
        const list = res.notes || [];
        setNotesList(list);
        if (noteIdParam) {
          const match = list.find((n) => String(n.id) === String(noteIdParam));
          if (match) {
            setSelectedNoteId(String(noteIdParam));
          } else if (list.length > 0) {
            setSelectedNoteId(String(noteIdParam));
          }
        } else if (list.length > 0) {
          setSelectedNoteId(String(list[0].id));
          setSearchParams({ noteId: String(list[0].id) });
        }
      } catch (err) {
        console.warn('Could not load notes selector:', err);
      }
    };
    loadNotes();
  }, []);

  // Fetch AI Analysis when selectedNoteId changes
  const fetchAnalysis = async (id) => {
    if (!id) return;
    setLoading(true);
    setError(null);
    setActionMsg('');
    try {
      const res = await api.getNoteAnalysis(id);
      setAnalysis(res);
    } catch (err) {
      setAnalysis(null);
      setError(err.message || 'Failed to retrieve AI analysis for note.');
    } finally {
      setLoading(false);
    }
  };

  const handleReprocess = async () => {
    if (!selectedNoteId || reprocessing) return;
    setReprocessing(true);
    setError(null);
    setActionMsg('');
    try {
      await api.processNote({ note_id: parseInt(selectedNoteId, 10) });
      await fetchAnalysis(selectedNoteId);
      setActionMsg(`Note #${selectedNoteId} re-processed with the latest NLP pipeline.`);
    } catch (err) {
      setError(err.message || 'Failed to re-run AI analysis.');
    } finally {
      setReprocessing(false);
    }
  };

  useEffect(() => {
    if (selectedNoteId) {
      fetchAnalysis(selectedNoteId);
    }
  }, [selectedNoteId]);

  const handleSelectNote = (id) => {
    setSelectedNoteId(id);
    setSearchParams({ noteId: id });
  };

  const pred = analysis?.department_prediction || {};
  const entities = analysis?.entities || {};
  const allEntities = entities.all_entities || [];
  const positiveFindings = entities.positive_findings || [];
  const negatedFindings = entities.negated_findings || [];
  const historicalFindings = entities.historical_findings || [];
  const counts = entities.counts || { total: 0, positive: 0, negated: 0, historical: 0 };

  const filteredEntities = allEntities.filter((ent) => {
    const matchesCategory = entityFilter === 'all' || ent.category === entityFilter;
    const isNeg = ent.is_negated || ent.context_type === 'negated';
    const isHist = !isNeg && ent.context_type === 'historical';
    const isPos = !isNeg && !isHist;
    const matchesAssertion =
      assertionFilter === 'all' ||
      (assertionFilter === 'positive' && isPos) ||
      (assertionFilter === 'negated' && isNeg) ||
      (assertionFilter === 'historical' && isHist);
    return matchesCategory && matchesAssertion;
  });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* Top Header & Note Selector */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2>AI Clinical Analysis &amp; NLP Inspection</h2>
          <p style={{ fontSize: '0.875rem', color: '#64748b' }}>
            Multi-stage clinical NLP extraction: Department classification, Named Entity Recognition, and Negation detection.
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
          <label style={{ fontSize: '0.8rem', fontWeight: 600, color: '#475569' }}>Select Note:</label>
          <select
            className="form-select"
            style={{ width: '280px' }}
            value={selectedNoteId}
            onChange={(e) => handleSelectNote(e.target.value)}
          >
            {selectedNoteId && !notesList.some((n) => String(n.id) === String(selectedNoteId)) && (
              <option value={selectedNoteId}>#{selectedNoteId} — {analysis?.title || 'Selected Note'}</option>
            )}
            {notesList.map((n) => (
              <option key={n.id} value={n.id}>
                #{n.id} — {n.title}
              </option>
            ))}
          </select>
          {selectedNoteId && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={handleReprocess}
              disabled={reprocessing || loading}
              title="Re-run NLP entity extraction, negation detection, and ICD-10 matching"
            >
              <RefreshCw size={14} className={reprocessing ? 'spin' : ''} />
              <span>{reprocessing ? 'Re-analyzing...' : 'Re-run AI Analysis'}</span>
            </button>
          )}
        </div>
      </div>

      {actionMsg && (
        <div className="toast-success" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <CheckCircle2 size={16} />
          <span>{actionMsg}</span>
        </div>
      )}

      {error && (
        <div className="toast-error">
          <AlertTriangle size={16} />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '300px', gap: '1rem' }}>
          <RefreshCw size={26} className="spin" style={{ color: '#0284c7' }} />
          <p style={{ color: '#64748b' }}>Retrieving AI inference tensors and clinical entity graph...</p>
        </div>
      ) : !analysis ? (
        <div className="card" style={{ padding: '3rem', textAlign: 'center', color: '#94a3b8' }}>
          Please select a clinical note to inspect AI outputs.
        </div>
      ) : (
        <>
          {/* Encounter Context Summary */}
          <div className="card" style={{ padding: '0.9rem 1.25rem', background: '#ffffff' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem' }}>
              <div>
                <span style={{ fontSize: '0.72rem', color: '#64748b', fontWeight: 600 }}>ACTIVE ENCOUNTER</span>
                <h4 style={{ margin: '0.15rem 0', color: '#0f172a' }}>
                  #{analysis.note_id} — {analysis.title}
                </h4>
                <span style={{ fontSize: '0.82rem', color: '#64748b' }}>
                  Patient: <strong>{analysis.patient_name || 'Synthetic Patient'}</strong>
                  {analysis.patient_code ? ` (${analysis.patient_code})` : ''} • Intake Dept:{' '}
                  <span className="badge badge-neutral">{analysis.department || 'Unassigned'}</span>
                </span>
              </div>
              <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                <span className={`badge ${analysis.review_status === 'confirmed' ? 'badge-success' : analysis.review_status === 'rejected' ? 'badge-danger' : 'badge-warning'}`}>
                  Review: {analysis.review_status || 'pending_review'}
                </span>
                <Link to={`/feedback?noteId=${analysis.note_id}`} className="btn btn-secondary btn-sm">
                  Clinician Review
                </Link>
              </div>
            </div>
          </div>
          {/* Section 1: Department Prediction Card */}
          <div className="card">
            <div className="card-header">
              <div className="card-title">
                <Cpu size={18} style={{ color: '#0284c7' }} />
                Supervised Medical Department Prediction
              </div>
              <span className="badge badge-info">
                Model: {pred.model_version || 'v1.0.0-champion'}
              </span>
            </div>

            <div className="card-body">
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1.5rem', alignItems: 'center' }}>
                <div>
                  <span style={{ fontSize: '0.8rem', color: '#64748b', fontWeight: 600 }}>PREDICTED SPECIALTY</span>
                  <h3 style={{ fontSize: '1.45rem', color: '#0284c7', margin: '0.25rem 0' }}>
                    {pred.predicted_department || 'Unassigned'}
                  </h3>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginTop: '0.5rem' }}>
                    <div style={{ flex: 1, height: '8px', background: '#e2e8f0', borderRadius: '4px', overflow: 'hidden' }}>
                      <div
                        style={{
                          width: `${Math.round((pred.confidence || 0) * 100)}%`,
                          height: '100%',
                          background: '#0284c7',
                          borderRadius: '4px',
                        }}
                      />
                    </div>
                    <strong style={{ fontSize: '0.9rem', color: '#0f172a' }}>
                      {Math.round((pred.confidence || 0) * 100)}% Model Score
                    </strong>
                  </div>
                  <p style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '0.4rem', marginBottom: 0 }}>
                    Softmax class probability from the logistic-regression head — a model ranking score for the predicted specialty, not a measure of diagnostic certainty.
                  </p>
                </div>

                {(pred.ranked_predictions || []).length > 0 && (
                  <div style={{ background: '#f8fafc', padding: '1rem', borderRadius: '8px', border: '1px solid #e2e8f0' }}>
                    <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#64748b', letterSpacing: '0.04em' }}>
                      TOP CANDIDATE PROBABILITIES
                    </span>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', marginTop: '0.5rem' }}>
                      {pred.ranked_predictions.map((cand, idx) => (
                        <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.825rem' }}>
                          <span>{idx + 1}. {cand.department}</span>
                          <strong style={{ color: idx === 0 ? '#0284c7' : '#64748b' }}>{cand.percentage}</strong>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Section 2: Clinical Named Entity Recognition (NER) */}
          <div className="card">
            <div className="card-header" style={{ flexDirection: 'column', alignItems: 'stretch', gap: '0.75rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div className="card-title">
                  <Tag size={18} style={{ color: '#8b5cf6' }} />
                  Extracted Clinical Entities ({filteredEntities.length} of {allEntities.length})
                </div>
              </div>

              {/* Separate, clearly labeled Category and Assertion filter chip rows */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem', paddingTop: '0.25rem', borderTop: '1px solid #f1f5f9' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
                  <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#64748b', minWidth: '75px', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                    Category:
                  </span>
                  <div className="filter-chip-row" role="group" aria-label="Entity category filter">
                    {[
                      { id: 'all', label: 'All Categories' },
                      { id: 'symptom', label: 'Symptoms' },
                      { id: 'condition', label: 'Conditions' },
                      { id: 'medication', label: 'Medications' },
                      { id: 'anatomy', label: 'Anatomy' },
                      { id: 'procedure', label: 'Procedures' }
                    ].map((cat) => (
                      <button
                        key={cat.id}
                        type="button"
                        className={`filter-chip ${entityFilter === cat.id ? 'filter-chip-active' : ''}`}
                        onClick={() => setEntityFilter(cat.id)}
                        aria-pressed={entityFilter === cat.id}
                      >
                        {cat.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
                  <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#64748b', minWidth: '75px', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                    Assertion:
                  </span>
                  <div className="filter-chip-row" role="group" aria-label="Entity assertion filter">
                    {[
                      { id: 'all', label: 'All Assertions' },
                      { id: 'positive', label: 'Positive Active' },
                      { id: 'negated', label: 'Negated / Ruled-Out' },
                      { id: 'historical', label: 'Historical / Prior' }
                    ].map((asrt) => (
                      <button
                        key={asrt.id}
                        type="button"
                        className={`filter-chip ${assertionFilter === asrt.id ? 'filter-chip-active' : ''}`}
                        onClick={() => setAssertionFilter(asrt.id)}
                        aria-pressed={assertionFilter === asrt.id}
                      >
                        {asrt.label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            <div className="card-body">
              {/* Entity Legend: category colors vs. assertion status */}
              <div className="entity-legend">
                <div className="entity-legend-group">
                  <span className="entity-legend-label">Category:</span>
                  <span className="entity-legend-item"><span className="entity-tag entity-symptom">Symptom</span></span>
                  <span className="entity-legend-item"><span className="entity-tag entity-condition">Condition</span></span>
                  <span className="entity-legend-item"><span className="entity-tag entity-medication">Medication</span></span>
                  <span className="entity-legend-item"><span className="entity-tag entity-anatomy">Anatomy</span></span>
                  <span className="entity-legend-item"><span className="entity-tag entity-procedure">Procedure</span></span>
                </div>
                <div className="entity-legend-sep" />
                <div className="entity-legend-group">
                  <span className="entity-legend-label">Assertion:</span>
                  <span className="entity-legend-item"><span className="entity-tag entity-symptom">Positive</span></span>
                  <span className="entity-legend-item"><span className="entity-tag entity-symptom entity-negated">Negated</span></span>
                  <span className="entity-legend-item"><span className="entity-tag entity-symptom entity-historical">Historical</span></span>
                </div>
              </div>

              {filteredEntities.length === 0 ? (
                <p style={{ color: '#94a3b8', textAlign: 'center', padding: '1.5rem' }}>
                  No entities found in this category.
                </p>
              ) : (
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                  {filteredEntities.map((ent, idx) => {
                    const isNeg = ent.is_negated || ent.context_type === 'negated';
                    const isHist = !isNeg && ent.context_type === 'historical';
                    return (
                      <span
                        key={idx}
                        className={`entity-tag entity-${ent.category} ${isNeg ? 'entity-negated' : ''} ${isHist ? 'entity-historical' : ''}`}
                        title={`Category: ${ent.category} • Char Spans: [${ent.start_char}:${ent.end_char}] • Context: ${ent.context_type || (isNeg ? 'negated' : 'positive')}`}
                      >
                        {ent.category === 'medication' && <Pill size={12} />}
                        {ent.category === 'symptom' && <Activity size={12} />}
                        {ent.category === 'condition' && <Stethoscope size={12} />}
                        {ent.category === 'anatomy' && <Layers size={12} />}
                        <span>{ent.text || ent.entity_text}</span>
                        {isNeg && <span style={{ fontSize: '0.7em', color: '#ef4444' }}>(Negated)</span>}
                        {isHist && <span style={{ fontSize: '0.7em', color: '#d97706' }}>(Historical)</span>}
                      </span>
                    );
                  })}
                </div>
              )}
            </div>
          </div>

          {/* Section 3: Negation & Clinical Assertion Analysis */}
          <div className="card">
            <div className="card-header">
              <div className="card-title">
                <HeartHandshake size={18} style={{ color: '#10b981' }} />
                Clinical Assertion &amp; Negation Grounding
              </div>
            </div>

            <div className="card-body">
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '1.25rem' }}>
                {/* Positive Findings */}
                <div style={{ border: '1px solid #bbf7d0', borderRadius: '8px', padding: '1rem', background: '#f0fdf4' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}>
                    <CheckCircle2 size={16} style={{ color: '#16a34a' }} />
                    <strong style={{ fontSize: '0.85rem', color: '#15803d' }}>
                      Positive Findings ({positiveFindings.length})
                    </strong>
                  </div>
                  <ul style={{ paddingLeft: '1.25rem', fontSize: '0.825rem', color: '#166534', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                    {positiveFindings.length === 0 ? (
                      <li style={{ listStyle: 'none', color: '#94a3b8' }}>None detected</li>
                    ) : (
                      positiveFindings.map((f, i) => (
                        <li key={i}>
                          <strong>{f.text || f.entity_text}</strong> ({f.category})
                        </li>
                      ))
                    )}
                  </ul>
                </div>

                {/* Negated Findings */}
                <div style={{ border: '1px solid #fecaca', borderRadius: '8px', padding: '1rem', background: '#fef2f2' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}>
                    <XCircle size={16} style={{ color: '#dc2626' }} />
                    <strong style={{ fontSize: '0.85rem', color: '#b91c1c' }}>
                      Negated / Ruled-Out ({negatedFindings.length})
                    </strong>
                  </div>
                  <ul style={{ paddingLeft: '1.25rem', fontSize: '0.825rem', color: '#991b1b', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                    {negatedFindings.length === 0 ? (
                      <li style={{ listStyle: 'none', color: '#94a3b8' }}>None detected</li>
                    ) : (
                      negatedFindings.map((f, i) => (
                        <li key={i}>
                          <span style={{ textDecoration: 'line-through' }}>{f.text || f.entity_text}</span>{' '}
                          <em>({f.context_type || 'negated'})</em>
                        </li>
                      ))
                    )}
                  </ul>
                </div>

                {/* Historical Context */}
                <div style={{ border: '1px solid #fed7aa', borderRadius: '8px', padding: '1rem', background: '#fffbeb' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.75rem' }}>
                    <Clock size={16} style={{ color: '#d97706' }} />
                    <strong style={{ fontSize: '0.85rem', color: '#b45309' }}>
                      Historical Context ({historicalFindings.length})
                    </strong>
                  </div>
                  <ul style={{ paddingLeft: '1.25rem', fontSize: '0.825rem', color: '#92400e', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                    {historicalFindings.length === 0 ? (
                      <li style={{ listStyle: 'none', color: '#94a3b8' }}>None detected</li>
                    ) : (
                      historicalFindings.map((f, i) => (
                        <li key={i}>
                          <strong>{f.text || f.entity_text}</strong> (Historical/Prior)
                        </li>
                      ))
                    )}
                  </ul>
                </div>
              </div>

              {/* Proceed to Coding CTA */}
              <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '1.5rem', paddingTop: '1rem', borderTop: '1px solid #e2e8f0' }}>
                <Link to={`/coding?noteId=${selectedNoteId}`} className="btn btn-primary">
                  <span>Review ICD-10 Code Suggestions</span>
                  <ArrowRight size={16} />
                </Link>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
