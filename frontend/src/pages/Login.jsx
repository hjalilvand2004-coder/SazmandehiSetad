import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, saveAuth } from '../api.js'
import ThemeToggle from '../ThemeToggle.jsx'
import { MobileAppButton } from '../MobileApp.jsx'

const DEMO = [
  { u: 'company', label: 'شرکت', icon: '🏢' },
  { u: 'group', label: 'گروه (کمیته)', icon: '🏛️' },
  { u: 'hqhr', label: 'منابع انسانی ستاد', icon: '🔑' },
  { u: 'tcg', label: 'TCG', icon: '🤝' },
  { u: 'security', label: 'حراست', icon: '🛡️' },
  { u: 'selection', label: 'گزینش', icon: '🔍' },
  { u: 'admin', label: 'مدیر سامانه', icon: '⚙️' },
]

export default function Login({ onLogin }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(e) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      const d = await api.post('/auth/login', { username: username.trim(), password })
      saveAuth(d.token, d.user)
      onLogin(d.user)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login-page">
      <div className="login-topbar">
        <Link to="/home">→ صفحه اصلی سامانه</Link>
        <ThemeToggle />
      </div>
      <div className="login-card">
        <div className="login-side">
          <div style={{ fontSize: 30 }}>🧑‍💼</div>
          <h1>سامانه هوشمند مدیریت فرآیند جذب کارکنان</h1>
          <p>شرح الزامات و اقدامات فرآیند جذب کارکنان برای مشاغل کارشناسی و بالاتر مطابق بخشنامه مربوطه</p>
          <ul>
            <li>گردش کار ۱۱ گامی از شرکت تا صدور قرار رسمی</li>
            <li>کنترل سقف جایگزینی ۷۰٪ ساختار مصوب حوزه‌های ستادی</li>
            <li>مهلت یک‌هفته‌ای تعیین تکلیف درخواست توسط هلدینگ</li>
            <li>ممنوعیت فراخوان/سنجش بدون مجوز یا لیست تایید شده</li>
            <li>قاعده تست شخصیت مشاغل کارگری (۳ برابر ظرفیت)</li>
          </ul>
        </div>
        <form className="login-form" onSubmit={submit}>
          <h2>ورود به سامانه</h2>
          <p style={{ color: 'var(--text-3)', fontSize: 12.5, marginTop: 2 }}>نقش خود را انتخاب یا اطلاعات کاربری را وارد کنید</p>
          <div className="field">
            <label>نام کاربری</label>
            <input type="text" value={username} onChange={(e) => setUsername(e.target.value)} placeholder="مثلاً company" autoFocus />
          </div>
          <div className="field">
            <label>رمز عبور</label>
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="رمز نمونه: 123456" />
          </div>
          {error ? <div className="msg-err">{error}</div> : null}
          <button className="btn" style={{ width: '100%' }} disabled={busy || !username || !password}>
            {busy ? 'در حال ورود...' : 'ورود'}
          </button>
          <div style={{ marginTop: 18, fontSize: 12.5, fontWeight: 700, color: 'var(--text-2)' }}>حساب‌های نمونه (رمز همه: ۱۲۳۴۵۶)</div>
          <div className="demo-accounts">
            {DEMO.map((d) => (
              <button
                type="button"
                key={d.u}
                onClick={() => {
                  setUsername(d.u)
                  setPassword('123456')
                }}
              >
                <div style={{ fontSize: 17 }}>{d.icon}</div>
                {d.label}
              </button>
            ))}
          </div>
          <div className="login-back-row">
            <Link to="/home">بازگشت به صفحه اصلی سامانه</Link>
            <MobileAppButton label="دانلود اپلیکیشن اندروید" className="ma-login-link" />
          </div>
        </form>
      </div>
    </div>
  )
}
