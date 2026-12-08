import React from 'react';
import { Outlet } from 'react-router-dom';
import { Activity, ShieldAlert } from 'lucide-react';
import './AuthLayout.css';

export default function AuthLayout() {
  return (
    <div className="auth-shell">
      <div className="auth-card-container">
        <div className="auth-brand">
          <div className="auth-logo">
            <Activity size={28} className="auth-brand-icon" />
          </div>
          <h2>Clinical Documentation</h2>
          <p className="auth-brand-sub">&amp; ICD-10 Coding Assistant</p>
        </div>

        <div className="auth-disclaimer-banner">
          <ShieldAlert size={16} />
          <span>Clinical Decision-Support Platform</span>
        </div>
        <div style={{ textAlign: 'center', fontSize: '0.75rem', color: '#64748b', marginTop: '-0.75rem', marginBottom: '0.5rem' }}>
          Uses synthetic patient data only.
        </div>

        <div className="auth-content">
          <Outlet />
        </div>

        <div className="auth-footer">
          Clinical Documentation &amp; ICD-10 Coding Assistant
        </div>
      </div>
    </div>
  );
}
