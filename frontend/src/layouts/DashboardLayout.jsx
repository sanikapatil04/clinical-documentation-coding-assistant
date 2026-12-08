import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate, useLocation } from 'react-router-dom';
import {
  Activity,
  FileText,
  FilePlus,
  Cpu,
  Code2,
  Users,
  CheckSquare,
  BarChart3,
  ShieldCheck,
  UserCheck,
  Settings,
  LogOut,
  Menu,
  X,
  ChevronLeft,
  ChevronRight,
  Bell,
  Search,
  AlertTriangle
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import './DashboardLayout.css';

export default function DashboardLayout() {
  const { user, logout, isAdmin } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [showNotifications, setShowNotifications] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const navItems = [
    { name: 'Overview', path: '/', icon: Activity },
    { name: 'Clinical Notes', path: '/notes', icon: FileText },
    { name: 'New Clinical Note', path: '/notes/new', icon: FilePlus },
    { name: 'AI Analysis', path: '/analysis', icon: Cpu },
    { name: 'Medical Coding', path: '/coding', icon: Code2 },
    { name: 'Patient Records', path: '/patients', icon: Users },
    { name: 'Review & Feedback', path: '/feedback', icon: CheckSquare },
    { name: 'Analytics & Reports', path: '/analytics', icon: BarChart3 },
    { name: 'Audit Logs', path: '/audit-logs', icon: ShieldCheck },
    ...(isAdmin ? [{ name: 'User Management', path: '/users', icon: UserCheck }] : []),
    { name: 'Settings & Profile', path: '/settings', icon: Settings },
  ];

  return (
    <div className={`app-shell ${collapsed ? 'sidebar-collapsed' : ''}`}>
      {/* Mobile Drawer Overlay */}
      {mobileOpen && (
        <div className="mobile-overlay" onClick={() => setMobileOpen(false)} />
      )}

      {/* Sidebar Navigation */}
      <aside className={`app-sidebar ${mobileOpen ? 'mobile-open' : ''}`}>
        <div className="sidebar-brand">
          <div className="brand-logo">
            <Activity size={22} className="brand-icon" />
          </div>
          {!collapsed && (
            <div className="brand-info">
              <span className="brand-title">ClinicalDoc</span>
              <span className="brand-sub">ICD-10 Coding Assistant</span>
            </div>
          )}
          <button
            className="collapse-toggle desktop-only"
            onClick={() => setCollapsed(!collapsed)}
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
          </button>
          <button
            className="mobile-close mobile-only"
            onClick={() => setMobileOpen(false)}
          >
            <X size={20} />
          </button>
        </div>

        <nav className="sidebar-nav">
          <div className="nav-group-label">{!collapsed ? 'CLINICAL WORKFLOW' : '•••'}</div>
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = location.pathname === item.path;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={() => setMobileOpen(false)}
                className={`nav-link ${isActive ? 'active' : ''}`}
                title={collapsed ? item.name : undefined}
              >
                <Icon size={19} className="nav-icon" />
                {!collapsed && <span className="nav-label">{item.name}</span>}
              </NavLink>
            );
          })}
        </nav>

        {/* User Profile / Logout footer */}
        <div className="sidebar-footer">
          <div className="user-profile-preview">
            <div className="user-avatar">
              {(user?.name || 'U').charAt(0).toUpperCase()}
            </div>
            {!collapsed && (
              <div className="user-details">
                <span className="user-name">{user?.name || 'Clinician'}</span>
                <span className="user-role-badge">
                  {user?.role === 'admin' ? 'System Admin' : 'Clinician'}
                </span>
              </div>
            )}
          </div>
          <button
            className="logout-btn"
            onClick={handleLogout}
            title="Sign out of system"
          >
            <LogOut size={18} />
            {!collapsed && <span>Sign Out</span>}
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="main-wrapper">
        {/* Top Header */}
        <header className="top-navbar">
          <div className="navbar-left">
            <button
              className="mobile-menu-btn mobile-only"
              onClick={() => setMobileOpen(true)}
            >
              <Menu size={22} />
            </button>
            <div className="breadcrumbs">
              <span className="breadcrumb-root">Assistant</span>
              <span className="breadcrumb-separator">/</span>
              <span className="breadcrumb-current">
                {navItems.find((n) => n.path === location.pathname)?.name || 'Dashboard'}
              </span>
            </div>
          </div>

          <div className="navbar-right">
            <div className="disclaimer-pill desktop-only">
              <AlertTriangle size={14} />
              <span>Clinical Decision-Support Platform</span>
            </div>

            {/* Notifications Toggle */}
            <div className="notification-wrapper">
              <button
                className="icon-button"
                onClick={() => setShowNotifications(!showNotifications)}
                title="Notifications"
              >
                <Bell size={18} />
                <span className="notification-dot" />
              </button>

              {showNotifications && (
                <div className="notifications-dropdown">
                  <div className="dropdown-header">
                    <h4>Clinical System Alerts</h4>
                    <span className="badge badge-info">2 New</span>
                  </div>
                  <div className="dropdown-body">
                    <div className="notif-item">
                      <div className="notif-dot blue" />
                      <div className="notif-text">
                        <strong>AI Champion Model Loaded</strong>
                        <p>Word+Char TF-IDF (v1.0.0, 79% accuracy) active for department inference.</p>
                        <span className="notif-time">System Ready</span>
                      </div>
                    </div>
                    <div className="notif-item">
                      <div className="notif-dot green" />
                      <div className="notif-text">
                        <strong>ICD-10 Verified Directory</strong>
                        <p>Official 2026 clinical codes available for suggestion mapping.</p>
                        <span className="notif-time">Online</span>
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Current user badge */}
            <div className="nav-user-badge">
              <span className="nav-user-email">{user?.email}</span>
              <span className={`badge ${user?.role === 'admin' ? 'badge-warning' : 'badge-info'}`}>
                {user?.role?.toUpperCase()}
              </span>
            </div>
          </div>
        </header>

        {/* Page Content Body */}
        <main className="content-area">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
