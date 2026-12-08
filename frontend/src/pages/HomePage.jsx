import React, { useState, useEffect } from 'react';
import { 
  Activity, 
  Server, 
  Database, 
  Brain, 
  ShieldAlert, 
  CheckCircle2, 
  AlertCircle, 
  RefreshCw,
  Cpu
} from 'lucide-react';
import { api } from '../services/api';

export default function HomePage() {
  const [healthStatus, setHealthStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [lastChecked, setLastChecked] = useState(null);

  const fetchHealth = async () => {
    setLoading(true);
    try {
      const data = await api.checkHealth();
      setHealthStatus({ success: true, data });
    } catch (err) {
      setHealthStatus({ success: false, error: err.message });
    }
    setLastChecked(new Date().toLocaleTimeString());
    setLoading(false);
  };

  useEffect(() => {
    fetchHealth();
  }, []);

  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header">
        <div className="header-badge">
          <ShieldAlert size={16} /> Clinical Decision-Support Platform
        </div>
        <h1 className="header-title">
          Clinical Documentation &amp; ICD-10 Coding Assistant
        </h1>
        <p className="header-subtitle">
          Intelligent Clinical Note Processing, Entity Extraction &amp; ICD-10 Coding Assistance
        </p>
      </header>

      {/* Disclaimer Alert */}
      <div className="disclaimer-banner">
        <strong>Clinical Safety Notice:</strong> This platform provides AI-assisted clinical documentation and coding decision support. It is <strong>NOT</strong> a diagnostic system. All coding suggestions and extracted entities require clinical review and validation by qualified healthcare professionals. This environment uses synthetic patient data only.
      </div>

      {/* Main Grid */}
      <main className="dashboard-grid">
        {/* Backend Status Card */}
        <div className="card status-card">
          <div className="card-header">
            <div className="card-title">
              <Server size={20} className="icon-blue" />
              Backend API Status
            </div>
            <button 
              className="refresh-btn" 
              onClick={fetchHealth} 
              disabled={loading}
              title="Refresh Health Status"
            >
              <RefreshCw size={16} className={loading ? 'spin' : ''} />
              <span>{loading ? 'Checking...' : 'Refresh'}</span>
            </button>
          </div>

          <div className="card-body">
            {loading && !healthStatus ? (
              <div className="status-loading">
                <RefreshCw size={24} className="spin icon-muted" />
                <p>Connecting to Flask backend via Vite proxy (/api/health)...</p>
              </div>
            ) : healthStatus?.success ? (
              <div className="status-content">
                <div className="status-badge success">
                  <CheckCircle2 size={18} />
                  <span>Service Operational (HTTP 200)</span>
                </div>
                <div className="status-details">
                  <div className="detail-row">
                    <span className="label">Service Name:</span>
                    <span className="value">{healthStatus.data.service}</span>
                  </div>
                  <div className="detail-row">
                    <span className="label">Status:</span>
                    <span className="value status-highlight">{healthStatus.data.status}</span>
                  </div>
                  <div className="detail-row">
                    <span className="label">Environment:</span>
                    <span className="value badge-pill">{healthStatus.data.environment}</span>
                  </div>
                  <div className="detail-row">
                    <span className="label">API Version:</span>
                    <span className="value">{healthStatus.data.version}</span>
                  </div>
                  <div className="detail-row">
                    <span className="label">Server Timestamp:</span>
                    <span className="value timestamp">{healthStatus.data.timestamp}</span>
                  </div>
                </div>
              </div>
            ) : (
              <div className="status-content">
                <div className="status-badge error">
                  <AlertCircle size={18} />
                  <span>Backend Offline / Unreachable</span>
                </div>
                <p className="error-message">
                  {healthStatus?.error || 'Could not establish connection to the Flask server.'}
                </p>
                <div className="troubleshoot-hint">
                  <strong>Troubleshooting:</strong>
                  <ul>
                    <li>Ensure backend is running: <code>.\backend\venv\Scripts\python.exe backend/run.py</code></li>
                    <li>Verify Vite dev proxy target in <code>vite.config.js</code> points to <code>http://127.0.0.1:5000</code>.</li>
                  </ul>
                </div>
              </div>
            )}
            {lastChecked && (
              <div className="last-checked">
                Last checked from client: {lastChecked}
              </div>
            )}
          </div>
        </div>

        {/* Architecture Foundation Summary Card */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">
              <Cpu size={20} className="icon-purple" />
              Stage 1 Foundation &amp; Subsystems
            </div>
          </div>
          <div className="card-body">
            <div className="subsystem-list">
              <div className="subsystem-item">
                <div className="subsystem-icon icon-blue">
                  <Activity size={18} />
                </div>
                <div className="subsystem-info">
                  <h4>Frontend Client</h4>
                  <p>React 19 + Vite with React Router, Recharts, and Lucide React.</p>
                </div>
                <span className="subsystem-status active">Ready</span>
              </div>

              <div className="subsystem-item">
                <div className="subsystem-icon icon-green">
                  <Server size={18} />
                </div>
                <div className="subsystem-info">
                  <h4>Flask REST Backend</h4>
                  <p>Application factory, configuration management, and /api/health endpoint.</p>
                </div>
                <span className="subsystem-status active">Configured</span>
              </div>

              <div className="subsystem-item">
                <div className="subsystem-icon icon-amber">
                  <Database size={18} />
                </div>
                <div className="subsystem-info">
                  <h4>PostgreSQL Engine</h4>
                  <p>Containerized via Docker Compose (Port 5433). Ready for Stage 2 schema.</p>
                </div>
                <span className="subsystem-status planned">Dockerized</span>
              </div>

              <div className="subsystem-item">
                <div className="subsystem-icon icon-purple">
                  <Brain size={18} />
                </div>
                <div className="subsystem-info">
                  <h4>ML &amp; NLP Pipeline</h4>
                  <p>Isolated workspace for preprocessing, classification, NER, and negation.</p>
                </div>
                <span className="subsystem-status planned">Stage 2+</span>
              </div>
            </div>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="app-footer">
        Clinical Documentation &amp; ICD-10 Coding Assistant • Decision-Support Platform
      </footer>
    </div>
  );
}
