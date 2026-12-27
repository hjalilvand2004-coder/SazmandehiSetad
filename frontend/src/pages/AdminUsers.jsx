// مدیریت کاربران سامانه — تعریف کاربر در نقش‌ها و سطح دسترسی (فقط مدیر سامانه)
import React, { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Panel, Field, ErrMsg, OkMsg } from '../components.jsx'
import { faNum } from '../jalali.js'

const EMPTY = { username: '', password: '', full_name: '', role: 'COMPANY', org_name: '' }

export default function AdminUsers({ user }) {
  const [rows, setRows] = useState([])
  const [roles, setRoles] = useState([])
  const [form, setForm] = useState(EMPTY)
  const [editingId, setEditingId] = useState(null)
  const [error, setError] = useState('')
  const [okMsg, setOkMsg] = useState('')

  function load() {
    api.get('/admin/users').then(setRows).catch((e) => setError(e.message))
    api.get('/admin/users/roles').then(setRoles).catch(() => {})
  }
  useEffect(load, [])

  function submit() {
    setError(''); setOkMsg('')
    if (editingId) {
      const body = { full_name: form.full_name, role: form.role, org_name: form.org_name }
      if (form.password) body.password = form.password
      api.patch(`/admin/users/${editingId}`, body)
        .then((d) => { setOkMsg('ویرایش کاربر ثبت شد'); setForm(EMPTY); setEditingId(null); load() })
        .catch((e) => setError(e.message))
    } else {
      api.post('/admin/users', form)
        .then(() => { setOkMsg('کاربر جدید ایجاد شد و می‌تواند وارد سامانه شود'); setForm(EMPTY); load() })
        .catch((e) => setError(e.message))
    }
  }

  function toggleActive(u) {
    api.patch(`/admin/users/${u.id}`, { is_active: !u.is_active })
      .then(() => load())
      .catch((e) => setError(e.message))
  }

  function resetPassword(u) {
    const pass = prompt(`رمز عبور جدید برای «${u.username}» (حداقل ۶ کاراکتر):`)
    if (!pass) return
    api.patch(`/admin/users/${u.id}`, { password: pass })
      .then(() => setOkMsg(`رمز عبور «${u.username}» تغییر یافت`))
      .catch((e) => setError(e.message))
  }

  function editRow(u) {
    setEditingId(u.id)
    setForm({ username: u.username, password: '', full_name: u.full_name, role: u.role, org_name: u.org_name })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h2>🔐 مدیریت کاربران سامانه</h2>
          <div className="sub">تعریف کاربر در نقش‌های سامانه + سطح دسترسی سازمانی — فقط مدیر سامانه</div>
        </div>
      </div>
      <ErrMsg text={error} />
      <OkMsg text={okMsg} />

      <Panel title={editingId ? `ویرایش کاربر: ${form.username}` : 'ایجاد کاربر جدید'} icon="👤"
        note="سطح دسترسی هر کاربر در بک‌اند بر اساس نقش + سازمان (org_name) کنترل می‌شود؛ مثلاً نقش «شرکت» فقط پرونده‌های شرکت خودش را می‌بیند.">
        <div className="grid cols-3">
          <Field label="نام کاربری *" hint={editingId ? 'نام کاربری قابل تغییر نیست' : 'حداقل ۳ کاراکتر — انگلیسی'}>
            <input value={form.username} disabled={!!editingId}
              onChange={(e) => setForm({ ...form, username: e.target.value })} placeholder="مثلاً company2" />
          </Field>
          <Field label={editingId ? 'رمز جدید (اختیاری)' : 'رمز عبور *'} hint="حداقل ۶ کاراکتر">
            <input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="••••••" />
          </Field>
          <Field label="نام و نام خانوادگی *"><input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></Field>
          <Field label="نقش *" hint="اقدامات مجاز هر نقش مطابق بخشنامه در بک‌اند کنترل می‌شود">
            <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
              {roles.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
            </select>
          </Field>
          <Field label="سازمان (سطح دسترسی)" hint="مثلاً «شرکت زیرمجموعه نمونه» — برای نقش شرکت/گروه معیار محدودسازی است">
            <input value={form.org_name} onChange={(e) => setForm({ ...form, org_name: e.target.value })} list="org-list" />
            <datalist id="org-list">
              <option value="شرکت زیرمجموعه نمونه" />
              <option value="شرکت پتروشیمی زیرمجموعه" />
              <option value="هلدینگ" />
              <option value="گروه مشاوران تدبیر" />
            </datalist>
          </Field>
        </div>
        <div style={{ display: 'flex', gap: 10, marginTop: 12 }}>
          <button className="btn" onClick={submit}>{editingId ? '💾 ذخیره ویرایش' : '➕ ایجاد کاربر'}</button>
          {editingId ? <button className="btn secondary" onClick={() => { setEditingId(null); setForm(EMPTY) }}>انصراف</button> : null}
        </div>
      </Panel>

      <Panel title={`کاربران سامانه (${faNum(rows.length)})`} icon="🗂️">
        <div className="tbl-wrap">
          <table className="tbl">
            <thead><tr><th>نام کاربری</th><th>نام و نام خانوادگی</th><th>نقش</th><th>سازمان</th><th>وضعیت</th><th>اقدامات</th></tr></thead>
            <tbody>
              {rows.map((u) => (
                <tr key={u.id} className={u.is_active ? '' : 'user-row-inactive'}>
                  <td><b>{u.username}</b>{u.id === user.id ? <span className="badge b-purple" style={{ marginInlineStart: 6 }}>شما</span> : null}</td>
                  <td>{u.full_name}</td>
                  <td><span className="badge b-blue">{u.role_label}</span></td>
                  <td>{u.org_name || '—'}</td>
                  <td><span className={`badge ${u.is_active ? 'b-green' : 'b-red'}`}>{u.is_active ? 'فعال' : 'غیرفعال'}</span></td>
                  <td className="row-actions">
                    <button className="btn secondary sm" onClick={() => editRow(u)}>ویرایش</button>
                    <button className="btn secondary sm" onClick={() => resetPassword(u)}>تغییر رمز</button>
                    <button className={`${u.is_active ? 'btn danger' : 'btn green'} sm`} disabled={u.id === user.id}
                      onClick={() => toggleActive(u)}>{u.is_active ? 'غیرفعال‌سازی' : 'فعال‌سازی'}</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="access-hint">
          🔒 محافظت‌ها: غیرفعال‌سازی یا تغییر نقش حساب خودتان مجاز نیست؛ کاربر غیرفعال در ورود بعدی بلاک می‌شود؛
          رمزها با PBKDF2 هش می‌شوند و هیچ‌وقت به‌صورت متن آشکار ذخیره نمی‌شوند.
        </div>
      </Panel>
    </>
  )
}
