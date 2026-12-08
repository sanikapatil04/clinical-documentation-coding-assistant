import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  FileText,
  Search,
  Filter,
  PlusCircle,
  Eye,
  Trash2,
  RefreshCw,
  Cpu,
  AlertCircle,
  CheckCircle2
} from 'lucide-react';
import { api } from '../services/api';

const DEPARTMENTS = [
  'Cardiovascular / Pulmonary',
  'Orthopedics',
  'Neurology',
  'Gastroenterology',
  'General Medicine',
  'Obstetrics / Gynecology',
  'Urology',
  'Surgery',
  'ENT / Otolaryngology',
  'Ophthalmology',
  'Hematology / Oncology',
  'Nephrology'
];

export default function ClinicalNotes() {
  const navigate = useNavigate();
  const [notes, setNotes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Filters
  const [search, setSearch] = useState('');
  const [department, setDepartment] = useState('');
  const [aiStatus, setAiStatus] = useState('');
  const [reviewStatus, setReviewStatus] = useState('');

  // Delete modal state
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const fetchNotes = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getNotes({
        search,
        department,
        ai_status: aiStatus,
        review_status: reviewStatus,
      });
      setNotes(res.notes || []);
    } catch (err) {
      setError(err.message || 'Failed to retrieve clinical notes.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchNotes();
  }, [department, aiStatus, reviewStatus]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    fetchNotes();
  };

  const confirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await api.deleteNote(deleteTarget.id);
      setDeleteTarget(null);
      fetchNotes();
    } catch (err) {
      setError(`Error deleting note: ${err.message}`);
      setDeleteTarget(null);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* Page Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2>Clinical Notes Management</h2>
          <p style={{ fontSize: '0.875rem', color: '#64748b' }}>
            Ingest, inspect, filter, and dispatch clinical transcription notes for AI inference.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '0.75rem' }}>
          <button className="btn btn-secondary btn-sm" onClick={fetchNotes} title="Refresh records">
            <RefreshCw size={15} />
            <span>Refresh</span>
          </button>
          <Link to="/notes/new" className="btn btn-primary btn-sm">
            <PlusCircle size={16} />
            <span>New Clinical Note</span>
          </Link>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="card" style={{ padding: '1rem 1.25rem' }}>
        <form onSubmit={handleSearchSubmit} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '0.75rem', alignItems: 'flex-end' }}>
          <div>
            <label className="form-label">Search Keywords</label>
            <div style={{ position: 'relative' }}>
              <Search size={15} style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
              <input
                type="text"
                className="form-input"
                style={{ paddingLeft: '32px' }}
                placeholder="Search patient, text..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
          </div>

          <div>
            <label className="form-label">Department</label>
            <select className="form-select" value={department} onChange={(e) => setDepartment(e.target.value)}>
              <option value="">All Departments</option>
              {DEPARTMENTS.map((dept) => (
                <option key={dept} value={dept}>{dept}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="form-label">AI Status</label>
            <select className="form-select" value={aiStatus} onChange={(e) => setAiStatus(e.target.value)}>
              <option value="">All Statuses</option>
              <option value="completed">Completed</option>
              <option value="unprocessed">Unprocessed</option>
              <option value="processing">Processing</option>
            </select>
          </div>

          <div>
            <label className="form-label">Clinician Review</label>
            <select className="form-select" value={reviewStatus} onChange={(e) => setReviewStatus(e.target.value)}>
              <option value="">All Review States</option>
              <option value="pending_review">Pending Review</option>
              <option value="confirmed">Confirmed</option>
              <option value="corrected">Corrected</option>
              <option value="rejected">Rejected</option>
            </select>
          </div>

          <div>
            <button type="submit" className="btn btn-secondary" style={{ width: '100%' }}>
              <Filter size={15} />
              <span>Apply Filters</span>
            </button>
          </div>
        </form>
      </div>

      {error && (
        <div className="toast-error">
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {/* Clinical Notes Table */}
      <div className="card">
        <div className="table-container">
          <table className="data-table notes-table">
            <colgroup>
              <col style={{ width: '64px' }} />
              <col style={{ width: '180px' }} />
              <col />
              <col style={{ width: '190px' }} />
              <col style={{ width: '95px' }} />
              <col style={{ width: '115px' }} />
              <col style={{ width: '135px' }} />
              <col style={{ width: '105px' }} />
              <col style={{ width: '160px' }} />
            </colgroup>
            <thead>
              <tr>
                <th>Note ID</th>
                <th>Patient Reference</th>
                <th>Clinical Title</th>
                <th>Department</th>
                <th>Word Count</th>
                <th>AI Processing</th>
                <th>Review Status</th>
                <th>Created</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="9" style={{ textAlign: 'center', padding: '3rem' }}>
                    <RefreshCw size={24} className="spin" style={{ color: '#0284c7', margin: '0 auto' }} />
                    <p style={{ marginTop: '0.5rem', color: '#64748b' }}>Loading clinical notes...</p>
                  </td>
                </tr>
              ) : notes.length === 0 ? (
                <tr>
                  <td colSpan="9" style={{ textAlign: 'center', padding: '3rem', color: '#94a3b8' }}>
                    No clinical notes found matching your criteria.
                  </td>
                </tr>
              ) : (
                notes.map((note) => (
                  <tr key={note.id}>
                    <td className="u-nowrap"><code>#{note.id}</code></td>
                    <td className="u-nowrap">
                      <strong>{note.patient_name || 'Unassigned'}</strong>
                      <span style={{ display: 'block', fontSize: '0.75rem', color: '#94a3b8' }}>
                        {note.patient_code || 'No ID'}
                      </span>
                    </td>
                    <td
                      style={{ fontWeight: 600, color: '#1e293b', maxWidth: '280px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}
                      title={note.title}
                    >
                      {note.title}
                    </td>
                    <td className="u-nowrap">
                      <span className="badge badge-info">
                        {note.predicted_department || note.department || 'General'}
                      </span>
                    </td>
                    <td className="u-nowrap">{note.word_count || 0} words</td>
                    <td>
                      <span className={`badge ${note.ai_status === 'completed' ? 'badge-success' : 'badge-neutral'}`}>
                        {note.ai_status}
                      </span>
                    </td>
                    <td>
                      <span className={`badge ${note.review_status === 'confirmed' ? 'badge-success' : note.review_status === 'rejected' ? 'badge-danger' : note.review_status === 'corrected' ? 'badge-info' : note.review_status === 'pending_review' ? 'badge-warning' : 'badge-neutral'}`}>
                        {note.review_status}
                      </span>
                    </td>
                    <td className="u-nowrap" style={{ fontSize: '0.8rem', color: '#64748b' }}>
                      {note.created_at ? new Date(note.created_at).toLocaleDateString() : 'N/A'}
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: '0.35rem' }}>
                        <Link
                          to={`/analysis?noteId=${note.id}`}
                          className="btn btn-secondary btn-sm"
                          title="View AI Analysis"
                        >
                          <Cpu size={14} />
                          <span>AI Analysis</span>
                        </Link>
                        <button
                          className="btn btn-secondary btn-sm"
                          style={{ color: '#ef4444' }}
                          onClick={() => setDeleteTarget(note)}
                          title="Delete Note"
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Delete Confirmation Modal */}
      {deleteTarget && (
        <div className="modal-overlay">
          <div className="modal-dialog">
            <div className="card-header">
              <div className="card-title" style={{ color: '#ef4444' }}>
                <AlertCircle size={20} />
                Confirm Note Deletion
              </div>
            </div>
            <div className="card-body">
              <p>
                Are you sure you want to permanently delete clinical note <strong>#{deleteTarget.id} — "{deleteTarget.title}"</strong>?
              </p>
              <p style={{ fontSize: '0.8rem', color: '#64748b', marginTop: '0.5rem' }}>
                This will also delete associated extracted entities and ICD-10 recommendation logs.
              </p>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '1.5rem' }}>
                <button className="btn btn-secondary" onClick={() => setDeleteTarget(null)} disabled={deleting}>
                  Cancel
                </button>
                <button className="btn btn-danger" onClick={confirmDelete} disabled={deleting}>
                  {deleting ? 'Deleting...' : 'Delete Note'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
