import React, { useState, useEffect } from 'react';
import {
  ShieldCheck,
  Search,
  Filter,
  RefreshCw,
  AlertCircle,
  Clock,
  User,
  Key,
  FileText,
  Cpu,
  CheckCircle2
} from 'lucide-react';
import { api } from '../services/api';

const ACTIONS = [
  'LOGIN',
  'LOGOUT',
  'CREATE_NOTE',
  'UPDATE_NOTE',
  'DELETE_NOTE',
  'RUN_AI_ANALYSIS',
  'REVIEW_ICD_CODE',
  'SUBMIT_FEEDBACK',
  'CREATE_PATIENT',
  'CREATE_USER'
];

export default function AuditLogs() {
  const [logs, setLogs] = useState([]);
  const [search, setSearch] = useState('');
  const [action, setAction] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchLogs = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getAuditLogs({ search, action });
      setLogs(res.audit_logs || []);
    } catch (err) {
      setError(err.message || 'Failed to load audit logs.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, [action]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    fetchLogs();
  };

  const getActionBadge = (act) => {
    switch (act) {
      case 'LOGIN':
      case 'LOGOUT':
        return <span className="badge badge-info">{act}</span>;
      case 'RUN_AI_ANALYSIS':
        return <span className="badge" style={{ background: '#faf5ff', color: '#6b21a8', border: '1px solid #e9d5ff' }}>AI INFERENCE</span>;
      case 'REVIEW_ICD_CODE':
      case 'SUBMIT_FEEDBACK':
        return <span className="badge badge-success">{act}</span>;
      case 'CREATE_NOTE':
      case 'UPDATE_NOTE':
        return <span className="badge badge-neutral">{act}</span>;
      case 'DELETE_NOTE':
        return <span className="badge badge-danger">{act}</span>;
      default:
        return <span className="badge badge-neutral">{act}</span>;
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2>System Security &amp; Clinical Audit Logs</h2>
          <p style={{ fontSize: '0.875rem', color: '#64748b' }}>
            Immutable compliance event trail tracking logins, patient creations, note modifications, AI inference runs, and clinician code sign-offs.
          </p>
        </div>

        <button className="btn btn-secondary btn-sm" onClick={fetchLogs} title="Refresh logs">
          <RefreshCw size={15} />
          <span>Refresh Logs</span>
        </button>
      </div>

      {/* Filters */}
      <div className="card" style={{ padding: '0.85rem 1.25rem' }}>
        <form onSubmit={handleSearchSubmit} style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', alignItems: 'center' }}>
          <div style={{ position: 'relative', flex: 1, minWidth: '220px' }}>
            <Search size={15} style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: '#94a3b8' }} />
            <input
              type="text"
              className="form-input"
              style={{ paddingLeft: '32px' }}
              placeholder="Search by user email, entity, or details..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <div style={{ width: '200px' }}>
            <select className="form-select" value={action} onChange={(e) => setAction(e.target.value)}>
              <option value="">All Event Actions</option>
              {ACTIONS.map((a) => (
                <option key={a} value={a}>{a}</option>
              ))}
            </select>
          </div>

          <button type="submit" className="btn btn-secondary">
            <Filter size={15} />
            <span>Filter</span>
          </button>
        </form>
      </div>

      {error && (
        <div className="toast-error">
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      {/* Audit Log Table */}
      <div className="card">
        <div className="table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th>Event ID</th>
                <th>Timestamp</th>
                <th>User Account</th>
                <th>Action Category</th>
                <th>Target Resource</th>
                <th>Audit Event Details</th>
                <th>Client IP</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="7" style={{ textAlign: 'center', padding: '3rem' }}>
                    <RefreshCw size={24} className="spin" style={{ color: '#0284c7', margin: '0 auto' }} />
                    <p style={{ marginTop: '0.5rem', color: '#64748b' }}>Querying audit database records...</p>
                  </td>
                </tr>
              ) : logs.length === 0 ? (
                <tr>
                  <td colSpan="7" style={{ textAlign: 'center', padding: '2.5rem', color: '#94a3b8' }}>
                    No audit records found matching criteria.
                  </td>
                </tr>
              ) : (
                logs.map((log) => (
                  <tr key={log.id}>
                    <td><code>#{log.id}</code></td>
                    <td style={{ fontSize: '0.8rem', color: '#64748b', whiteSpace: 'nowrap' }}>
                      <Clock size={12} style={{ display: 'inline', marginRight: '4px' }} />
                      {log.timestamp ? new Date(log.timestamp).toLocaleString() : 'N/A'}
                    </td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                        <User size={13} style={{ color: '#0284c7' }} />
                        <span style={{ fontWeight: 600 }}>{log.user_email || 'System'}</span>
                      </div>
                    </td>
                    <td>{getActionBadge(log.action)}</td>
                    <td>
                      {log.entity_type ? (
                        <span style={{ fontSize: '0.8rem', color: '#475569' }}>
                          <code>{log.entity_type}</code> #{log.entity_id}
                        </span>
                      ) : (
                        <span style={{ color: '#94a3b8' }}>—</span>
                      )}
                    </td>
                    <td style={{ fontSize: '0.825rem', color: '#334155' }}>
                      {log.details || 'Action completed'}
                    </td>
                    <td>
                      <code style={{ fontSize: '0.75rem' }}>{log.ip_address || '127.0.0.1'}</code>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
