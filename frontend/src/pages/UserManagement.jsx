import React, { useState, useEffect } from 'react';
import {
  UserCheck,
  UserPlus,
  Shield,
  Stethoscope,
  CheckCircle2,
  XCircle,
  AlertCircle,
  RefreshCw,
  Mail,
  Lock,
  Building,
  X
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';

export default function UserManagement() {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState('');

  // New user modal
  const [modalOpen, setModalOpen] = useState(false);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('clinician');
  const [department, setDepartment] = useState('Cardiology');
  const [submitting, setSubmitting] = useState(false);

  const fetchUsers = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getUsers();
      setUsers(res.users || []);
    } catch (err) {
      setError(err.message || 'Failed to retrieve system users.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  const handleToggleStatus = async (userId) => {
    try {
      await api.toggleUserStatus(userId);
      setSuccess('User status updated successfully.');
      fetchUsers();
    } catch (err) {
      setError(`Error toggling user status: ${err.message}`);
    }
  };

  const handleReviewRegistration = async (userId, action) => {
    try {
      await api.reviewRegistration(userId, action, 'clinician');
      setSuccess(`Registration ${action === 'approve' ? 'approved' : 'rejected'} successfully.`);
      fetchUsers();
    } catch (err) {
      setError(`Error reviewing registration: ${err.message}`);
    }
  };

  const handleCreateUser = async (e) => {
    e.preventDefault();
    if (!name || !email || !password) return;

    setSubmitting(true);
    setError(null);
    try {
      await api.createUser({
        name,
        email,
        password,
        role,
        department,
      });
      setSuccess(`User ${email} created successfully.`);
      setModalOpen(false);
      setName('');
      setEmail('');
      setPassword('');
      fetchUsers();
    } catch (err) {
      setError(err.message || 'Failed to create user account.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2>User Accounts &amp; Access Control</h2>
          <p style={{ fontSize: '0.875rem', color: '#64748b' }}>
            System Administrator workspace: manage clinical staff accounts, assign roles, and toggle access credentials.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '0.75rem' }}>
          <button className="btn btn-secondary btn-sm" onClick={fetchUsers} title="Refresh">
            <RefreshCw size={15} />
            <span>Refresh</span>
          </button>
          <button className="btn btn-primary btn-sm" onClick={() => setModalOpen(true)}>
            <UserPlus size={16} />
            <span>Create New User</span>
          </button>
        </div>
      </div>

      {success && (
        <div className="toast-success" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <CheckCircle2 size={16} />
          <span>{success}</span>
        </div>
      )}

      {error && (
        <div className="toast-error" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {/* Users Table */}
      <div className="card">
        <div className="table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th>User ID</th>
                <th>Staff Name</th>
                <th>Hospital Email</th>
                <th>System Role</th>
                <th>Clinical Department</th>
                <th>Status</th>
                <th>Created Date</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="8" style={{ textAlign: 'center', padding: '3rem' }}>
                    <RefreshCw size={24} className="spin" style={{ color: '#0284c7', margin: '0 auto' }} />
                    <p style={{ marginTop: '0.5rem', color: '#64748b' }}>Loading user registry...</p>
                  </td>
                </tr>
              ) : (
                users.map((u) => {
                  const isCurrent = u.id === currentUser?.id;
                  const isActive = Boolean(u.is_active);
                  const regStatus = u.registration_status || 'approved';
                  const isPending = regStatus === 'pending';
                  const isRejected = regStatus === 'rejected';

                  return (
                    <tr key={u.id}>
                      <td><code>#{u.id}</code></td>
                      <td>
                        <strong>{u.name}</strong>
                        {isCurrent && <span style={{ marginLeft: '6px', fontSize: '0.7rem', color: '#0284c7' }}>(You)</span>}
                      </td>
                      <td>{u.email}</td>
                      <td>
                        <span className={`badge ${u.role === 'admin' ? 'badge-warning' : 'badge-info'}`}>
                          {u.role === 'admin' ? <Shield size={12} /> : <Stethoscope size={12} />}
                          <span>{u.role.toUpperCase()}</span>
                        </span>
                      </td>
                      <td>{u.department || 'General'}</td>
                      <td>
                        {isPending ? (
                          <span className="badge badge-warning">Pending Approval</span>
                        ) : isRejected ? (
                          <span className="badge badge-danger">Rejected</span>
                        ) : (
                          <span className={`badge ${isActive ? 'badge-success' : 'badge-danger'}`}>
                            {isActive ? 'Active' : 'Inactive'}
                          </span>
                        )}
                        {(u.professional_designation || u.medical_reg_number) && (
                          <span style={{ display: 'block', fontSize: '0.72rem', color: '#94a3b8', marginTop: '2px' }}>
                            {[u.professional_designation, u.medical_reg_number].filter(Boolean).join(' • ')}
                          </span>
                        )}
                      </td>
                      <td style={{ fontSize: '0.8rem', color: '#64748b' }}>
                        {u.created_at ? new Date(u.created_at).toLocaleDateString() : 'N/A'}
                      </td>
                      <td>
                        {isPending || isRejected ? (
                          <div style={{ display: 'flex', gap: '0.4rem' }}>
                            <button
                              className="btn btn-sm btn-success"
                              onClick={() => handleReviewRegistration(u.id, 'approve')}
                              title="Approve registration as Clinician"
                            >
                              Approve
                            </button>
                            {!isRejected && (
                              <button
                                className="btn btn-sm btn-danger"
                                onClick={() => handleReviewRegistration(u.id, 'reject')}
                                title="Reject registration"
                              >
                                Reject
                              </button>
                            )}
                          </div>
                        ) : (
                          <button
                            className={`btn btn-sm ${isActive ? 'btn-secondary' : 'btn-success'}`}
                            onClick={() => handleToggleStatus(u.id)}
                            disabled={isCurrent}
                            title={isCurrent ? 'Cannot deactivate yourself' : (isActive ? 'Deactivate user' : 'Activate user')}
                          >
                            {isActive ? 'Deactivate' : 'Activate'}
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Create User Modal */}
      {modalOpen && (
        <div className="modal-overlay">
          <div className="modal-dialog">
            <div className="card-header">
              <div className="card-title">
                <UserPlus size={18} style={{ color: '#0284c7' }} />
                Create New Healthcare User Account
              </div>
              <button className="btn btn-secondary btn-sm" onClick={() => setModalOpen(false)}>
                <X size={16} />
              </button>
            </div>

            <form onSubmit={handleCreateUser} className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div className="form-group" style={{ marginBottom: 0 }}>
                <label className="form-label">Full Staff Name</label>
                <input
                  type="text"
                  className="form-input"
                  placeholder="e.g. Dr. Sarah Jenkins, MD"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                />
              </div>

              <div className="form-group" style={{ marginBottom: 0 }}>
                <label className="form-label">Hospital Email</label>
                <input
                  type="email"
                  className="form-input"
                  placeholder="e.g. s.jenkins@hospital.org"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
              </div>

              <div className="grid-2">
                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label">Role</label>
                  <select className="form-select" value={role} onChange={(e) => setRole(e.target.value)}>
                    <option value="clinician">Clinician</option>
                    <option value="admin">System Admin</option>
                  </select>
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label">Department</label>
                  <input
                    type="text"
                    className="form-input"
                    placeholder="e.g. Cardiology"
                    value={department}
                    onChange={(e) => setDepartment(e.target.value)}
                  />
                </div>
              </div>

              <div className="form-group" style={{ marginBottom: 0 }}>
                <label className="form-label">Password</label>
                <input
                  type="password"
                  className="form-input"
                  placeholder="Minimum 8 characters"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '0.5rem' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={submitting}>
                  {submitting ? 'Creating...' : 'Create Account'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
