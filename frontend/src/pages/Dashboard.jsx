import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  FileText,
  Users,
  Cpu,
  Clock,
  CheckCircle2,
  Calendar,
  ArrowRight,
  TrendingUp,
  RefreshCw,
  PlusCircle,
  AlertCircle
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  Legend
} from 'recharts';
import { api } from '../services/api';

const COLORS = ['#0284c7', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#06b6d4', '#64748b'];

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchDashboardData = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getDashboardAnalytics();
      setData(res);
    } catch (err) {
      setError(err.message || 'Failed to load dashboard metrics');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  if (loading && !data) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '350px', gap: '1rem' }}>
        <RefreshCw size={28} className="spin" style={{ color: '#0284c7' }} />
        <p style={{ color: '#64748b', fontSize: '0.9rem' }}>Loading live clinical analytics from database...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="toast-error" style={{ margin: '1rem 0' }}>
        <AlertCircle size={18} />
        <span>{error}</span>
        <button className="btn btn-secondary btn-sm" onClick={fetchDashboardData} style={{ marginLeft: 'auto' }}>
          Retry
        </button>
      </div>
    );
  }

  const kpis = data?.kpis || {};
  const charts = data?.charts || {};
  const recentNotes = data?.recent_notes || [];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Top Banner & Quick Actions */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2>Operational Overview &amp; Analytics</h2>
          <p style={{ fontSize: '0.875rem', color: '#64748b' }}>
            Live clinical documentation workflow, NLP department classification, and ICD-10 review metrics.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
          <button className="btn btn-secondary btn-sm" onClick={fetchDashboardData} title="Refresh metrics">
            <RefreshCw size={15} />
            <span>Refresh</span>
          </button>
          <Link to="/notes/new" className="btn btn-primary btn-sm">
            <PlusCircle size={16} />
            <span>New Clinical Note</span>
          </Link>
        </div>
      </div>

      {/* KPI Cards Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem' }}>
        <div className="stat-card">
          <div>
            <div className="stat-label">Total Clinical Notes</div>
            <div className="stat-value">{kpis.total_notes ?? 0}</div>
            <div className="stat-subtext">
              <FileText size={12} /> Live database records
            </div>
          </div>
          <div className="stat-icon blue">
            <FileText size={22} />
          </div>
        </div>

        <div className="stat-card">
          <div>
            <div className="stat-label">Patient Records</div>
            <div className="stat-value">{kpis.total_patients ?? 0}</div>
            <div className="stat-subtext">
              <Users size={12} /> Managed cohorts
            </div>
          </div>
          <div className="stat-icon purple">
            <Users size={22} />
          </div>
        </div>

        <div className="stat-card">
          <div>
            <div className="stat-label">AI Analyzed Notes</div>
            <div className="stat-value">{kpis.ai_processed_notes ?? 0}</div>
            <div className="stat-subtext">
              <Cpu size={12} /> Champion model
            </div>
          </div>
          <div className="stat-icon green">
            <Cpu size={22} />
          </div>
        </div>

        <div className="stat-card">
          <div>
            <div className="stat-label">Pending Reviews</div>
            <div className="stat-value" style={{ color: '#d97706' }}>{kpis.pending_reviews ?? 0}</div>
            <div className="stat-subtext">
              <Clock size={12} /> Clinician sign-off
            </div>
          </div>
          <div className="stat-icon amber">
            <Clock size={22} />
          </div>
        </div>

        <div className="stat-card">
          <div>
            <div className="stat-label">Accepted Codes</div>
            <div className="stat-value" style={{ color: '#059669' }}>{kpis.accepted_icd_codes ?? 0}</div>
            <div className="stat-subtext">
              <CheckCircle2 size={12} /> Clinician confirmed
            </div>
          </div>
          <div className="stat-icon green">
            <CheckCircle2 size={22} />
          </div>
        </div>

        <div className="stat-card">
          <div>
            <div className="stat-label">Notes Today</div>
            <div className="stat-value">{kpis.notes_today ?? 0}</div>
            <div className="stat-subtext">
              <Calendar size={12} /> Today's activity
            </div>
          </div>
          <div className="stat-icon blue">
            <Calendar size={22} />
          </div>
        </div>
      </div>

      {/* Visual Analytics Charts Grid */}
      <div className="grid-2-1">
        {/* Department Volume Bar Chart */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">
              <TrendingUp size={18} style={{ color: '#0284c7' }} />
              Clinical Department Note Distribution
            </div>
          </div>
          <div className="card-body">
            {charts.department_distribution && charts.department_distribution.length > 0 ? (
              <div style={{ width: '100%', height: '280px', minWidth: 0 }}>
                <ResponsiveContainer width="100%" height={280}>
                  <BarChart data={charts.department_distribution} margin={{ top: 10, right: 24, left: -12, bottom: 55 }}>
                    <XAxis dataKey="name" angle={-22} textAnchor="end" interval={0} tick={{ fontSize: 11 }} height={60} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#0284c7" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '280px', color: '#94a3b8' }}>
                No department note distributions logged yet.
              </div>
            )}
          </div>
        </div>

        {/* AI & Review Status Doughnut Chart */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">
              <CheckCircle2 size={18} style={{ color: '#10b981' }} />
              Clinician Review Queue Status
            </div>
          </div>
          <div className="card-body">
            {charts.review_status_distribution && charts.review_status_distribution.length > 0 ? (
              <div style={{ width: '100%', height: '280px', minWidth: 0 }}>
                <ResponsiveContainer width="100%" height={280}>
                  <PieChart>
                    <Pie
                      data={charts.review_status_distribution}
                      dataKey="count"
                      nameKey="name"
                      cx="50%"
                      cy="45%"
                      innerRadius={50}
                      outerRadius={80}
                      paddingAngle={3}
                    >
                      {charts.review_status_distribution.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                    <Legend verticalAlign="bottom" height={36} wrapperStyle={{ fontSize: '11px' }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '280px', color: '#94a3b8' }}>
                No review records found.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Recent Notes Table */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <FileText size={18} style={{ color: '#0284c7' }} />
            Recent Clinical Notes &amp; Predictions
          </div>
          <Link to="/notes" className="btn btn-secondary btn-sm">
            <span>View All Notes</span>
            <ArrowRight size={14} />
          </Link>
        </div>
        <div className="table-container">
          <table className="data-table compact-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Patient</th>
                <th>Note Title</th>
                <th>Department</th>
                <th>AI Score</th>
                <th>Review</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {recentNotes.length === 0 ? (
                <tr>
                  <td colSpan="7" style={{ textAlign: 'center', padding: '2rem', color: '#94a3b8' }}>
                    No clinical notes found. Create your first note to begin AI assistance!
                  </td>
                </tr>
              ) : (
                recentNotes.map((note) => (
                  <tr key={note.id}>
                    <td><code>#{note.id}</code></td>
                    <td><strong>{note.patient_name || 'Synthetic Patient'}</strong></td>
                    <td style={{ maxWidth: '145px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }} title={note.title}>
                      {note.title}
                    </td>
                    <td>
                      <span className="badge badge-info" style={{ maxWidth: '145px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', display: 'inline-block' }} title={note.predicted_department || note.department || 'General'}>
                        {note.predicted_department || note.department || 'General'}
                      </span>
                    </td>
                    <td>
                      {note.ai_status === 'completed' && note.prediction_confidence != null ? (
                        <span className="badge badge-success" title="AI classification model score">
                          {Math.round(note.prediction_confidence * 100)}%
                        </span>
                      ) : (
                        <span className="badge badge-neutral">
                          {note.ai_status || 'Unprocessed'}
                        </span>
                      )}
                    </td>
                    <td>
                      <span className={`badge ${note.review_status === 'confirmed' ? 'badge-success' : note.review_status === 'rejected' ? 'badge-danger' : note.review_status === 'corrected' ? 'badge-info' : note.review_status === 'pending_review' ? 'badge-warning' : 'badge-neutral'}`}>
                        {note.review_status}
                      </span>
                    </td>
                    <td>
                      <Link to={`/analysis?noteId=${note.id}`} className="btn btn-secondary btn-sm">
                        <span>Analyze</span>
                      </Link>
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
