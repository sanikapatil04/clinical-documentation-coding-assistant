import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Users,
  Search,
  PlusCircle,
  FileText,
  Calendar,
  Heart,
  Activity,
  ArrowRight,
  RefreshCw,
  AlertCircle,
  X
} from 'lucide-react';
import { api } from '../services/api';

export default function PatientRecords() {
  const [patients, setPatients] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Patient detail modal
  const [selectedPatient, setSelectedPatient] = useState(null);
  const [patientDetail, setPatientDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  // New patient modal
  const [newModalOpen, setNewModalOpen] = useState(false);
  const [newPatientName, setNewPatientName] = useState('');
  const [newAge, setNewAge] = useState('');
  const [newGender, setNewGender] = useState('Male');
  const [newCondition, setNewCondition] = useState('');
  const [creating, setCreating] = useState(false);

  const fetchPatients = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getPatients(search);
      setPatients(res.patients || []);
    } catch (err) {
      setError(err.message || 'Failed to retrieve patient records.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPatients();
  }, []);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    fetchPatients();
  };

  const handleOpenDetail = async (patient) => {
    setSelectedPatient(patient);
    setDetailLoading(true);
    try {
      const res = await api.getPatient(patient.id);
      setPatientDetail(res.patient);
    } catch (err) {
      console.warn('Failed to load patient details:', err);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleCreatePatient = async (e) => {
    e.preventDefault();
    if (!newPatientName.trim() || !newAge) return;

    setCreating(true);
    setError('');
    try {
      await api.createPatient({
        full_name: newPatientName.trim(),
        age: parseInt(newAge, 10),
        gender: newGender,
        primary_condition: newCondition.trim() || 'General Evaluation',
        blood_type: 'O+',
        dob: '1975-01-01',
      });
      setNewModalOpen(false);
      setNewPatientName('');
      setNewAge('');
      setNewCondition('');
      fetchPatients();
    } catch (err) {
      setError(`Error creating patient: ${err.message}`);
    } finally {
      setCreating(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* Page Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2>Synthetic Patient Records &amp; Cohorts</h2>
          <p style={{ fontSize: '0.875rem', color: '#64748b' }}>
            Patient records use synthetic data only; all identities and clinical histories are non-real.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '0.75rem' }}>
          <button className="btn btn-secondary btn-sm" onClick={fetchPatients} title="Refresh">
            <RefreshCw size={15} />
            <span>Refresh</span>
          </button>
          <button className="btn btn-primary btn-sm" onClick={() => { setError(''); setNewModalOpen(true); }}>
            <PlusCircle size={16} />
            <span>Add Synthetic Patient</span>
          </button>
        </div>
      </div>

      {/* Search Bar */}
      <div className="card" style={{ padding: '0.85rem 1.25rem' }}>
        <form onSubmit={handleSearchSubmit} style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
          <div style={{ position: 'relative', flex: 1 }}>
            <Search size={16} style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
            <input
              type="text"
              className="form-input"
              style={{ paddingLeft: '34px' }}
              placeholder="Search synthetic patient by name, ID (e.g. SYNTH-P1001), or diagnosis..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <button type="submit" className="btn btn-secondary">
            Search
          </button>
        </form>
      </div>

      {error && (
        <div className="toast-error">
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {/* Patients Table */}
      <div className="card">
        <div className="table-container">
          <table className="data-table compact-table">
            <thead>
              <tr>
                <th>Patient ID</th>
                <th>Full Name</th>
                <th>Demographics</th>
                <th>Blood</th>
                <th>Primary Condition</th>
                <th>Notes</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="7" style={{ textAlign: 'center', padding: '3rem' }}>
                    <RefreshCw size={24} className="spin" style={{ color: '#0284c7', margin: '0 auto' }} />
                    <p style={{ marginTop: '0.5rem', color: '#64748b' }}>Loading patient registry...</p>
                  </td>
                </tr>
              ) : patients.length === 0 ? (
                <tr>
                  <td colSpan="7" style={{ textAlign: 'center', padding: '2.5rem', color: '#94a3b8' }}>
                    No synthetic patients found matching search query.
                  </td>
                </tr>
              ) : (
                patients.map((p) => (
                  <tr key={p.id}>
                    <td><code>{p.patient_id}</code></td>
                    <td><strong>{p.full_name}</strong></td>
                    <td>{p.gender}, {p.age} yrs</td>
                    <td><span className="badge badge-neutral">{p.blood_type || 'O+'}</span></td>
                    <td style={{ maxWidth: '130px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }} title={p.primary_condition}>
                      {p.primary_condition}
                    </td>
                    <td>
                      <span className="badge badge-info">
                        <FileText size={12} />
                        {p.note_count || 0} Notes
                      </span>
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: '0.4rem' }}>
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleOpenDetail(p)}
                          title="View patient history"
                        >
                          <span>History</span>
                        </button>
                        <Link
                          to={`/notes/new?patientId=${p.id}`}
                          className="btn btn-secondary btn-sm"
                          title="Create note for patient"
                        >
                          <PlusCircle size={13} />
                          <span>Note</span>
                        </Link>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Patient Detail History Modal */}
      {selectedPatient && (
        <div className="modal-overlay">
          <div className="modal-dialog" style={{ maxWidth: '640px' }}>
            <div className="card-header">
              <div className="card-title">
                <Users size={18} style={{ color: '#0284c7' }} />
                Patient Record: {selectedPatient.full_name} ({selectedPatient.patient_id})
              </div>
              <button
                className="btn btn-secondary btn-sm"
                onClick={() => { setSelectedPatient(null); setPatientDetail(null); }}
              >
                <X size={16} />
              </button>
            </div>

            <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div className="grid-3" style={{ background: '#f8fafc', padding: '0.85rem', borderRadius: '8px', border: '1px solid #e2e8f0' }}>
                <div>
                  <span style={{ fontSize: '0.75rem', color: '#64748b' }}>Age / Gender</span>
                  <div style={{ fontWeight: 600 }}>{selectedPatient.age} yrs • {selectedPatient.gender}</div>
                </div>
                <div>
                  <span style={{ fontSize: '0.75rem', color: '#64748b' }}>Blood Group</span>
                  <div style={{ fontWeight: 600 }}>{selectedPatient.blood_type || 'O+'}</div>
                </div>
                <div>
                  <span style={{ fontSize: '0.75rem', color: '#64748b' }}>Primary Diagnosis</span>
                  <div style={{ fontWeight: 600, fontSize: '0.85rem' }}>{selectedPatient.primary_condition}</div>
                </div>
              </div>

              <div>
                <h4 style={{ marginBottom: '0.5rem', color: '#334155' }}>Associated Clinical Notes Timeline</h4>
                {detailLoading ? (
                  <p style={{ color: '#64748b', fontSize: '0.85rem' }}>Loading encounter notes...</p>
                ) : !patientDetail?.clinical_notes || patientDetail.clinical_notes.length === 0 ? (
                  <p style={{ color: '#94a3b8', fontSize: '0.85rem' }}>No clinical notes documented yet for this patient.</p>
                ) : (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', maxHeight: '200px', overflowY: 'auto' }}>
                    {patientDetail.clinical_notes.map((n) => (
                      <div
                        key={n.id}
                        style={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          padding: '0.6rem 0.85rem',
                          background: '#f8fafc',
                          borderRadius: '6px',
                          border: '1px solid #e2e8f0',
                        }}
                      >
                        <div>
                          <strong>#{n.id} — {n.title}</strong>
                          <span style={{ display: 'block', fontSize: '0.75rem', color: '#64748b' }}>
                            {n.predicted_department || n.department} • {n.ai_status}
                          </span>
                        </div>
                        <Link to={`/analysis?noteId=${n.id}`} className="btn btn-secondary btn-sm">
                          Inspect AI
                        </Link>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '0.5rem' }}>
                <Link to={`/notes/new?patientId=${selectedPatient.id}`} className="btn btn-primary btn-sm">
                  <PlusCircle size={14} />
                  <span>Draft New Note for Patient</span>
                </Link>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Add New Synthetic Patient Modal */}
      {newModalOpen && (
        <div className="modal-overlay">
          <div className="modal-dialog">
            <div className="card-header">
              <div className="card-title">
                <PlusCircle size={18} style={{ color: '#0284c7' }} />
                Register Synthetic Patient Record
              </div>
              <button className="btn btn-secondary btn-sm" onClick={() => setNewModalOpen(false)}>
                <X size={16} />
              </button>
            </div>

            <form onSubmit={handleCreatePatient} className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div className="form-group" style={{ marginBottom: 0 }}>
                <label className="form-label">Full Synthetic Name</label>
                <input
                  type="text"
                  className="form-input"
                  placeholder="e.g. Katherine Hayes"
                  value={newPatientName}
                  onChange={(e) => setNewPatientName(e.target.value)}
                  required
                />
              </div>

              <div className="grid-2">
                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label">Age</label>
                  <input
                    type="number"
                    className="form-input"
                    placeholder="e.g. 52"
                    value={newAge}
                    onChange={(e) => setNewAge(e.target.value)}
                    required
                  />
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label">Gender</label>
                  <select
                    className="form-select"
                    value={newGender}
                    onChange={(e) => setNewGender(e.target.value)}
                  >
                    <option value="Male">Male</option>
                    <option value="Female">Female</option>
                    <option value="Other">Other</option>
                  </select>
                </div>
              </div>

              <div className="form-group" style={{ marginBottom: 0 }}>
                <label className="form-label">Primary Clinical Condition / Indication</label>
                <input
                  type="text"
                  className="form-input"
                  placeholder="e.g. Essential Hypertension, Knee Osteoarthritis"
                  value={newCondition}
                  onChange={(e) => setNewCondition(e.target.value)}
                />
              </div>

              {error && (
                <div className="toast-error" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <AlertCircle size={16} />
                  <span>{error}</span>
                </div>
              )}

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '0.5rem' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setNewModalOpen(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={creating}>
                  {creating ? 'Registering...' : 'Save Patient'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
