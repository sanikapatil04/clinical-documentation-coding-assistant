import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { UserPlus, AlertCircle, CheckCircle2, ArrowLeft } from 'lucide-react';
import { api } from '../services/api';

const DESIGNATIONS = ['Physician (MD/DO)', 'Resident Physician', 'Nurse Practitioner', 'Physician Assistant', 'Clinical Specialist', 'Other'];

export default function Register() {
  const [form, setForm] = useState({ name: '', email: '', password: '', confirm: '', designation: DESIGNATIONS[0], regNumber: '' });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [submitted, setSubmitted] = useState(false);
  const [loading, setLoading] = useState(false);

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  const validate = () => {
    const e = {};
    if (!form.name.trim()) e.name = 'Full name is required.';
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(form.email)) e.email = 'A valid professional email is required.';
    if (form.password.length < 8) e.password = 'Password must be at least 8 characters.';
    if (form.password !== form.confirm) e.confirm = 'Passwords do not match.';
    setErrors(e);
    return Object.keys(e).length === 0;
  };

  const handleSubmit = async (ev) => {
    ev.preventDefault();
    setServerError('');
    if (!validate()) return;
    setLoading(true);
    try {
      await api.register({
        name: form.name.trim(),
        email: form.email.trim(),
        password: form.password,
        confirm_password: form.confirm,
        designation: form.designation,
        medical_reg_number: form.regNumber.trim() || undefined,
      });
      setSubmitted(true);
    } catch (err) {
      setServerError(err.message || 'Registration failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  if (submitted) {
    return (
      <div style={{ textAlign: 'center' }}>
        <CheckCircle2 size={40} style={{ color: '#10b981', margin: '0 auto 1rem' }} />
        <h3>Registration Submitted</h3>
        <p style={{ color: '#64748b', fontSize: '0.875rem', marginBottom: '1.25rem' }}>
          Your account is pending administrator approval. You will be able to sign in once an administrator approves your registration.
        </p>
        <Link to="/login" className="btn btn-primary" style={{ width: '100%' }}>
          <ArrowLeft size={16} />
          <span>Back to Sign In</span>
        </Link>
      </div>
    );
  }

  const fieldError = (k) => errors[k] && <span style={{ color: '#dc2626', fontSize: '0.75rem' }}>{errors[k]}</span>;

  return (
    <div>
      <h3 style={{ marginBottom: '0.35rem', textAlign: 'center', fontWeight: 700 }}>Create Account</h3>
      <p style={{ textAlign: 'center', fontSize: '0.8rem', color: '#64748b', marginBottom: '1.25rem' }}>
        Register as a clinician — an administrator must approve your account before sign-in.
      </p>

      {serverError && (
        <div className="toast-error" style={{ marginBottom: '1rem', display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
          <AlertCircle size={16} /><span>{serverError}</span>
        </div>
      )}

      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label className="form-label">Full Name</label>
          <input type="text" className="form-input" value={form.name} onChange={set('name')} placeholder="e.g. Dr. Jane Smith" required />
          {fieldError('name')}
        </div>
        <div className="form-group">
          <label className="form-label">Professional Email</label>
          <input type="email" className="form-input" value={form.email} onChange={set('email')} placeholder="e.g. j.smith@hospital.org" required />
          {fieldError('email')}
        </div>
        <div className="form-group">
          <label className="form-label">Professional Designation</label>
          <select className="form-select" value={form.designation} onChange={set('designation')}>
            {DESIGNATIONS.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </div>
        <div className="form-group">
          <label className="form-label">Medical Registration Number <span style={{ color: '#94a3b8', fontWeight: 400 }}>(optional)</span></label>
          <input type="text" className="form-input" value={form.regNumber} onChange={set('regNumber')} placeholder="e.g. GMC-123456" />
        </div>
        <div className="form-group">
          <label className="form-label">Password</label>
          <input type="password" className="form-input" value={form.password} onChange={set('password')} placeholder="Minimum 8 characters" required />
          {fieldError('password')}
        </div>
        <div className="form-group">
          <label className="form-label">Confirm Password</label>
          <input type="password" className="form-input" value={form.confirm} onChange={set('confirm')} required />
          {fieldError('confirm')}
        </div>
        <button type="submit" className="btn btn-primary" style={{ width: '100%', marginTop: '0.5rem', padding: '0.7rem' }} disabled={loading}>
          <UserPlus size={18} />
          <span>{loading ? 'Submitting...' : 'Create Account'}</span>
        </button>
      </form>

      <p style={{ textAlign: 'center', fontSize: '0.8rem', color: '#64748b', marginTop: '1.25rem' }}>
        Already registered? <Link to="/login" style={{ color: '#0284c7', fontWeight: 600 }}>Sign In</Link>
      </p>
    </div>
  );
}
