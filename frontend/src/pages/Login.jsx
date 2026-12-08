import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { LogIn, Key, Mail, AlertCircle, Shield, Stethoscope } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const DEMO_CLINICIAN_EMAIL = import.meta.env.VITE_DEMO_CLINICIAN_EMAIL || '';
const DEMO_CLINICIAN_PASSWORD = import.meta.env.VITE_DEMO_CLINICIAN_PASSWORD || '';
const DEMO_ADMIN_EMAIL = import.meta.env.VITE_DEMO_ADMIN_EMAIL || '';
const DEMO_ADMIN_PASSWORD = import.meta.env.VITE_DEMO_ADMIN_PASSWORD || '';
const HAS_ENV_DEMO_PROFILES = Boolean(
  (DEMO_CLINICIAN_EMAIL && DEMO_CLINICIAN_PASSWORD) || (DEMO_ADMIN_EMAIL && DEMO_ADMIN_PASSWORD)
);

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      await login(email, password);
      navigate('/');
    } catch (err) {
      setError(err.message || 'Authentication failed. Please verify credentials.');
    } finally {
      setLoading(false);
    }
  };

  const fillProfile = (roleEmail, rolePwd) => {
    setEmail(roleEmail);
    setPassword(rolePwd);
    setError('');
  };

  return (
    <div>
      <h3 style={{ marginBottom: '1.25rem', textAlign: 'center', fontWeight: 700 }}>
        Sign In to Portal
      </h3>

      {error && (
        <div className="toast-error" style={{ marginBottom: '1.25rem', display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label className="form-label">Hospital Email Address</label>
          <div style={{ position: 'relative' }}>
            <Mail size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
            <input
              type="email"
              className="form-input"
              style={{ paddingLeft: '36px' }}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Enter institutional email"
              required
            />
          </div>
        </div>

        <div className="form-group">
          <label className="form-label">Password</label>
          <div style={{ position: 'relative' }}>
            <Key size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
            <input
              type="password"
              className="form-input"
              style={{ paddingLeft: '36px' }}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              required
            />
          </div>
        </div>

        <button
          type="submit"
          className="btn btn-primary"
          style={{ width: '100%', marginTop: '0.75rem', padding: '0.7rem' }}
          disabled={loading}
        >
          <LogIn size={18} />
          <span>{loading ? 'Authenticating...' : 'Sign In'}</span>
        </button>
      </form>

      <p style={{ textAlign: 'center', fontSize: '0.8rem', color: '#64748b', marginTop: '1.25rem' }}>
        New clinician? <a href="/register" style={{ color: '#0284c7', fontWeight: 600 }}>Create an account</a>
      </p>

      {HAS_ENV_DEMO_PROFILES ? (
        <div style={{ marginTop: '1.5rem', paddingTop: '1.25rem', borderTop: '1px dashed #e2e8f0' }}>
          <span style={{ fontSize: '0.775rem', color: '#64748b', fontWeight: 600, display: 'block', marginBottom: '0.6rem' }}>
            LOCAL DEV PROFILES:
          </span>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
            {DEMO_CLINICIAN_EMAIL && DEMO_CLINICIAN_PASSWORD && (
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => fillProfile(DEMO_CLINICIAN_EMAIL, DEMO_CLINICIAN_PASSWORD)}
              >
                <Stethoscope size={14} style={{ color: '#0284c7' }} />
                <span>Clinician</span>
              </button>
            )}
            {DEMO_ADMIN_EMAIL && DEMO_ADMIN_PASSWORD && (
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => fillProfile(DEMO_ADMIN_EMAIL, DEMO_ADMIN_PASSWORD)}
              >
                <Shield size={14} style={{ color: '#7c3aed' }} />
                <span>System Admin</span>
              </button>
            )}
          </div>
        </div>
      ) : (
        <p style={{ textAlign: 'center', fontSize: '0.75rem', color: '#94a3b8', marginTop: '1.25rem', paddingTop: '1rem', borderTop: '1px dashed #e2e8f0' }}>
          Sign in with your seeded or registered institutional account (see <code>.env</code> / <code>README.md</code>).
        </p>
      )}
    </div>
  );
}
