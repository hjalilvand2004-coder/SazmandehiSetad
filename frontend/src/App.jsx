import React, { useState } from 'react'
import { HashRouter, Routes, Route, NavLink, useNavigate } from 'react-router-dom'
import { api, getStoredUser, getToken, clearAuth } from './api.js'
import Login from './pages/Login.jsx'
import Dashboard from './pages/Dashboard.jsx'
import Requests from './pages/Requests.jsx'
import RequestDetail from './pages/RequestDetail.jsx'
import { NewRequestPage } from './pages/NewRequest.jsx'
import SmartAssistant from './SmartAssistant.jsx'

export default function App() {
  const [user, setUser] = useState(getStoredUser())

  function logout() {
    clearAuth()
    setUser(null)
    window.location.hash = '#/login'
  }

  if (!user || !getToken()) {
    return (
      <Login
        onLogin={(u) => {
          setUser(u)
          window.location.hash = '#/'
        }}
      />
    )
  }

  return (
    <HashRouter>
      <Topbar user={user} logout={logout} />
      <div className="container">
        <Routes>
          <Route path="/" element={<Dashboard user={user} />} />
          <Route path="/requests" element={<Requests user={user} />} />
          <Route path="/requests/new" element={<NewRequestPage />} />
          <Route path="/requests/:id" element={<RequestDetail user={user} />} />
        </Routes>
      </div>
      <SmartAssistant user={user} />
    </HashRouter>
  )
}

function Topbar({ user, logout }) {
  const navigate = useNavigate()
  const initial = (user.full_name || user.username || '?').trim().charAt(0)
  return (
    <header className="topbar">
      <div className="brand">
        <div className="logo">🧑‍💼</div>
        <div>
          سامانه هوشمند جذب کارکنان
          <div style={{ fontSize: 11, fontWeight: 400, color: '#c7d6ff' }}>مشاغل کارشناسی و بالاتر — مطابق بخشنامه</div>
        </div>
      </div>
      <nav>
        <NavLink to="/" end>داشبورد</NavLink>
        <NavLink to="/requests">درخواست‌های جذب</NavLink>
        {user.role === 'COMPANY' && <NavLink to="/requests/new">+ درخواست جدید</NavLink>}
      </nav>
      <div className="spacer" />
      <div className="userbox">
        <div className="who">
          <div className="name">{user.full_name}</div>
          <div className="role">{user.role_label}{user.org_name ? ` | ${user.org_name}` : ''}</div>
        </div>
        <div className="avatar">{initial}</div>
        <button className="btn secondary sm" onClick={logout}>خروج</button>
      </div>
    </header>
  )
}
