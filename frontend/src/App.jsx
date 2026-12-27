import React, { useState } from 'react'
import { HashRouter, Routes, Route, NavLink, Navigate } from 'react-router-dom'
import { getStoredUser, getToken, clearAuth } from './api.js'
import ThemeToggle from './ThemeToggle.jsx'
import Login from './pages/Login.jsx'
import Landing from './pages/Landing.jsx'
import Dashboard from './pages/Dashboard.jsx'
import Requests from './pages/Requests.jsx'
import RequestDetail from './pages/RequestDetail.jsx'
import { NewRequestPage } from './pages/NewRequest.jsx'
import Reports from './pages/Reports.jsx'
import OrgChart from './pages/OrgChart.jsx'
import HR from './pages/HR.jsx'
import AdminUsers from './pages/AdminUsers.jsx'
import SmartAssistant from './SmartAssistant.jsx'

export default function App() {
  const [user, setUser] = useState(getStoredUser())
  const authed = !!(user && getToken())

  function onLogin(u) {
    setUser(u)
    window.location.hash = '#/'
  }

  function logout() {
    clearAuth()
    setUser(null)
    window.location.hash = '#/home'
  }

  return (
    <HashRouter>
      <Routes>
        {/* عمومی: صفحه فرود و لاگین */}
        <Route path="/home" element={<Landing user={user} />} />
        <Route path="/login" element={authed ? <Navigate to="/" replace /> : <Login onLogin={onLogin} />} />

        {/* سامانه (نیازمند ورود) — سایدبار راست دور همه مسیرها */}
        {/* روت «/»: کاربر واردشده → داشبورد؛ بازدیدکننده → صفحه فرود */}
        <Route
          path="/"
          element={
            authed ? (
              <Shell user={user} logout={logout}><Dashboard user={user} /></Shell>
            ) : (
              <Landing user={user} />
            )
          }
        />
        <Route path="/requests" element={<Shell user={user} logout={logout}><Requests user={user} /></Shell>} />
        <Route path="/requests/new" element={<Shell user={user} logout={logout}><NewRequestPage /></Shell>} />
        <Route path="/requests/:id" element={<Shell user={user} logout={logout}><RequestDetail user={user} /></Shell>} />
        <Route path="/reports" element={<Shell user={user} logout={logout}><Reports user={user} /></Shell>} />
        <Route path="/org" element={<Shell user={user} logout={logout}><OrgChart user={user} /></Shell>} />
        <Route path="/hr" element={<Shell user={user} logout={logout}><HR user={user} /></Shell>} />
        <Route path="/admin/users" element={<Shell user={user} logout={logout}><AdminUsers user={user} /></Shell>} />

        <Route path="*" element={<Navigate to={authed ? '/' : '/home'} replace />} />
      </Routes>
    </HashRouter>
  )
}

/* ---------- پوسته سامانه: سایدبار سمت راست (RTL) + محتوا ---------- */
function Shell({ user, logout, children }) {
  if (!user || !getToken()) return <Navigate to="/login" replace />
  const initial = (user.full_name || user.username || '?').trim().charAt(0)
  const cls = ({ isActive }) => 'sidebar-link' + (isActive ? ' active' : '')
  return (
    <div className="admin-layout">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="logo">🧑‍💼</div>
          <div className="brand-text">
            <span className="brand-name">سامانه جذب کارکنان</span>
            <span className="brand-sub">مشاغل کارشناسی و بالاتر</span>
          </div>
        </div>

        <div className="sidebar-section">کارپوشه</div>
        <nav>
          <NavLink to="/" end className={cls}>🏠 داشبورد و کارتابل</NavLink>
          <NavLink to="/requests" end className={cls}>📋 درخواست‌های جذب</NavLink>
          {user.role === 'COMPANY' && <NavLink to="/requests/new" className={cls}>➕ درخواست جدید</NavLink>}
        </nav>

        <div className="sidebar-section">تشکیلات و منابع انسانی</div>
        <nav>
          <NavLink to="/org" className={cls}>🏢 ساختار تشکیلاتی</NavLink>
          {['COMPANY', 'GROUP', 'HQ_HR', 'ADMIN'].includes(user.role) && (
            <NavLink to="/hr" className={cls}>👥 نیروی انسانی</NavLink>
          )}
          <NavLink to="/reports" className={cls}>📊 گزارش‌های مدیریتی</NavLink>
        </nav>

        {user.role === 'ADMIN' && (
          <>
            <div className="sidebar-section">مدیریت سامانه</div>
            <nav>
              <NavLink to="/admin/users" className={cls}>🔐 مدیریت کاربران</NavLink>
            </nav>
          </>
        )}

        <div className="sidebar-section">سامانه</div>
        <a className="sidebar-link hide-mobile" href="#/home">🌐 صفحه اصلی سایت</a>
        <a className="sidebar-link hide-mobile" href="/api/docs" target="_blank" rel="noreferrer">🧩 مستندات API</a>

        <div className="sidebar-footer">
          <div className="sidebar-user">
            <div className="avatar">{initial}</div>
            <div className="who">
              <div className="name">{user.full_name}</div>
              <div className="role">{user.role_label}{user.org_name ? ` | ${user.org_name}` : ''}</div>
            </div>
          </div>
          <ThemeToggle full />
          <button className="btn-logout" onClick={logout}>خروج از حساب</button>
        </div>
      </aside>

      <main className="admin-main">{children}</main>
      <SmartAssistant user={user} />
    </div>
  )
}
