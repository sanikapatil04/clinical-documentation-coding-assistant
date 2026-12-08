import React, { useState, useEffect } from 'react';
import {
  Settings as SettingsIcon,
  User,
  Shield,
  Key,
  Save,
  CheckCircle2,
  AlertCircle,
  Server,
  Database,
  Cpu
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';
import ClinicalSafetyNotice from '../components/ClinicalSafetyNotice';

export default function Settings() {
  const { user } = useAuth();
  const [success, setSuccess] = useState('');
  const [error, setError] = useState('');
  const [currentPwd, setCurrentPwd] = useState('');
  const [newPwd, setNewPwd] = useState('');
  const [confirmPwd, setConfirmPwd] = useState('');
  const [pwdSubmitting, setPwdSubmitting] = useState(false);
  const [dbEngine, setDbEngine] = useState(null);

  useEffect(() => {
    api.checkHealth()
      .then((res) => setDbEngine(res?.database_engine || null))
      .catch(() => setDbEngine(null));
  }, []);

  const handlePasswordSubmit = async (e) => {
    e.preventDefault();
    setSuccess('');
    setError('');
    if (newPwd.length < 8) {
      setError('New password must be at least 8 characters.');
      return;
    }
    if (newPwd !== confirmPwd) {
      setError('New password and confirmation do not match.');
      return;
    }
    setPwdSubmitting(true);
    try {
      await api.changePassword(currentPwd, newPwd);
      setSuccess('Password updated successfully.');
      setCurrentPwd('');
      setNewPwd('');
      setConfirmPwd('');
    } catch (err) {
      setError(err.message || 'Failed to update password.');
    } finally {
      setPwdSubmitting(false);
    }
  };

  return (
    <div style={{ maxWidth: '850px', margin: '0 auto', display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      <div>
        <h2>System Settings &amp; Clinician Profile</h2>
        <p style={{ fontSize: '0.875rem', color: '#64748b' }}>
          Account credentials, operational role permissions, and platform architectural specifications.
        </p>
      </div>

      {error && (
        <div className="toast-error" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {success && (
        <div className="toast-success" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <CheckCircle2 size={16} />
          <span>{success}</span>
        </div>
      )}

      {/* User Profile Card */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <User size={18} style={{ color: '#0284c7' }} />
            Clinician Profile Information
          </div>
          <span className={`badge ${user?.role === 'admin' ? 'badge-warning' : 'badge-info'}`}>
            {user?.role?.toUpperCase()}
          </span>
        </div>

        <div className="card-body">
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '1rem' }}>
            <div>
              <span style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>NAME</span>
              <p style={{ fontWeight: 600, color: '#0f172a', margin: '0.2rem 0' }}>{user?.name || 'Clinician'}</p>
            </div>
            <div>
              <span style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>HOSPITAL EMAIL</span>
              <p style={{ fontWeight: 600, color: '#0f172a', margin: '0.2rem 0' }}>{user?.email}</p>
            </div>
            <div>
              <span style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>CLINICAL SPECIALTY</span>
              <p style={{ fontWeight: 600, color: '#0f172a', margin: '0.2rem 0' }}>{user?.department || 'General Practice'}</p>
            </div>
            <div>
              <span style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: 600 }}>USER IDENTIFIER</span>
              <p style={{ fontWeight: 600, color: '#0f172a', margin: '0.2rem 0' }}><code>ID #{user?.id}</code></p>
            </div>
          </div>
        </div>
      </div>

      {/* Password Update Form */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <Key size={18} style={{ color: '#0284c7' }} />
            Update Account Credentials
          </div>
        </div>

        <form onSubmit={handlePasswordSubmit} className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label">Current Password</label>
            <input
              type="password"
              className="form-input"
              value={currentPwd}
              onChange={(e) => setCurrentPwd(e.target.value)}
              placeholder="••••••••"
              required
            />
          </div>

          <div className="grid-2">
            <div className="form-group" style={{ marginBottom: 0 }}>
              <label className="form-label">New Password</label>
              <input
                type="password"
                className="form-input"
                value={newPwd}
                onChange={(e) => setNewPwd(e.target.value)}
                placeholder="Minimum 8 characters"
                required
              />
            </div>
            <div className="form-group" style={{ marginBottom: 0 }}>
              <label className="form-label">Confirm New Password</label>
              <input
                type="password"
                className="form-input"
                value={confirmPwd}
                onChange={(e) => setConfirmPwd(e.target.value)}
                placeholder="Repeat new password"
                required
              />
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '0.5rem' }}>
            <button type="submit" className="btn btn-primary btn-sm" disabled={pwdSubmitting}>
              <Save size={14} />
              <span>{pwdSubmitting ? 'Updating...' : 'Update Password'}</span>
            </button>
          </div>
        </form>
      </div>

      {/* Architectural Specifications Panel */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <Cpu size={18} style={{ color: '#8b5cf6' }} />
            Underlying Architectural Services
          </div>
        </div>

        <div className="card-body">
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '1rem' }}>
            <div style={{ background: '#f8fafc', padding: '0.85rem', borderRadius: '8px', border: '1px solid #e2e8f0' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', color: '#0284c7', fontWeight: 600, fontSize: '0.85rem' }}>
                <Server size={16} /> Backend Runtime
              </div>
              <p style={{ fontSize: '0.8rem', color: '#475569', marginTop: '0.25rem' }}>
                Python 3.11 + Flask REST API with Blueprints and Application Factory.
              </p>
            </div>

            <div style={{ background: '#f8fafc', padding: '0.85rem', borderRadius: '8px', border: '1px solid #e2e8f0' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', color: '#10b981', fontWeight: 600, fontSize: '0.85rem' }}>
                <Cpu size={16} /> Active Champion NLP Model
              </div>
              <p style={{ fontSize: '0.8rem', color: '#475569', marginTop: '0.25rem' }}>
                Combined Word &amp; Char TF-IDF + Logistic Regression (79.01% test accuracy).
              </p>
            </div>

            <div style={{ background: '#f8fafc', padding: '0.85rem', borderRadius: '8px', border: '1px solid #e2e8f0' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', color: '#f59e0b', fontWeight: 600, fontSize: '0.85rem' }}>
                <Database size={16} /> Persistence Store
              </div>
              <p style={{ fontSize: '0.8rem', color: '#475569', marginTop: '0.25rem' }}>
                {dbEngine === 'postgresql'
                  ? 'PostgreSQL 16 (Port 5433 via Docker Compose).'
                  : dbEngine === 'sqlite'
                    ? 'SQLite development database (clinical_doc_dev.db) — PostgreSQL fallback active.'
                    : 'PostgreSQL 16 with automatic SQLite development fallback.'}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Clinical Safety Notice */}
      <ClinicalSafetyNotice variant="compact" />
    </div>
  );
}
