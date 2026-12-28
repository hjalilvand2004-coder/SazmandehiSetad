// مدیریت هلدینگ‌ها و شرکت‌های زیرمجموعه — فقط HQ_HR / ADMIN
import React, { useEffect, useState } from 'react'
import { api } from '../api.js'
import { ErrMsg, OkMsg } from '../components.jsx'

export default function HoldingsManager({ user }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [ok, setOk] = useState('')
  const [name, setName] = useState('')
  const [kind, setKind] = useState('HOLDING')
  const [parent, setParent] = useState('')
  const [assignCo, setAssignCo] = useState('')
  const [assignTo, setAssignTo] = useState('')

  const canEdit = data?.can_edit

  function load() {
    api.get('/org/holdings').then(setData).catch((e) => setError(e.message))
  }
  useEffect(load, [])

  async function add() {
    setError(''); setOk('')
    try {
      await api.post('/org/holdings', { name, kind, parent_id: kind === 'COMPANY' ? Number(parent) || null : null })
      setOk(`${kind === 'HOLDING' ? 'هلدینگ' : 'شرکت'} «${name}» ثبت شد`)
      setName(''); setParent('')
      load()
    } catch (e) { setError(e.message) }
  }

  async function assign() {
    setError(''); setOk('')
    try {
      const co = (data?.unassigned || []).find((c) => c.id === Number(assignCo)) || (data?.holdings || []).flatMap((h) => h.companies).find((c) => c.id === Number(assignCo))
      if (!co) return
      await api.put(`/org/holdings/${co.id}`, { parent_id: Number(assignTo) || null })
      setOk(`شرکت «${co.name}» به هلدینگ منتسب شد`)
      load()
    } catch (e) { setError(e.message) }
  }

  async function rename(cid, current) {
    const nn = window.prompt('نام جدید:', current)
    if (!nn || nn === current) return
    try { await api.put(`/org/holdings/${cid}`, { name: nn }); load() } catch (e) { setError(e.message) }
  }

  async function move(cid, currentParent) {
    const hid = window.prompt('شناسه هلدینگ مقصد (خالی = بدون هلدینگ):', currentParent || '')
    if (hid === null) return
    try { await api.put(`/org/holdings/${cid}`, { parent_id: Number(hid) || null }); load() } catch (e) { setError(e.message) }
  }

  async function remove(cid) {
    if (!window.confirm('حذف شود؟')) return
    try { await api.del(`/org/holdings/${cid}`); load() } catch (e) { setError(e.message) }
  }

  const allCompanies = [
    ...(data?.holdings || []).flatMap((h) => h.companies),
    ...(data?.unassigned || []),
  ]

  return (
    <div className="card holdings-box">
      <div className="section-title">
        <h3 style={{ margin: 0 }}>🏢 هلدینگ‌ها و شرکت‌های زیرمجموعه</h3>
        {canEdit && <span className="step-chip">دسترسی ویرایش ✓</span>}
      </div>
      <div className="sub" style={{ fontSize: 12, color: 'var(--text-3)', marginBottom: 10 }}>
        هر شرکت زیرمجموعه یک هلدینگ است؛ گزارش‌های مدیریتی از این ساختار برای فیلتر و شناسایی هلدینگ مادر استفاده می‌کنند.
      </div>
      <ErrMsg text={error} />
      {ok ? <OkMsg text={ok} /> : null}

      {(data?.holdings || []).map((h) => (
        <div className="hold-row" key={h.id}>
          <span className="hold-name">🏛️ {h.name}</span>
          {canEdit && <button className="btn sm secondary" onClick={() => rename(h.id, h.name)}>✏️ تغییر نام</button>}
          {canEdit && <button className="btn sm secondary" style={{ color: '#ef4444' }} onClick={() => remove(h.id)}>🗑️</button>}
          <div className="hold-companies">
            {h.companies.length === 0 ? <span className="hold-co" style={{ opacity: 0.6 }}>شرکتی ثبت نشده</span> : null}
            {h.companies.map((c) => (
              <span className="hold-co" key={c.id}>
                🏭 {c.name}
                {canEdit && <span className="x" title="جدا از هلدینگ" onClick={() => move(c.id, h.id)}>✕</span>}
                {canEdit && <span style={{ cursor: 'pointer' }} title="تغییر نام" onClick={() => rename(c.id, c.name)}>✏️</span>}
                {user.role === 'ADMIN' && <span className="x" title="حذف شرکت" onClick={() => remove(c.id)}>🗑️</span>}
              </span>
            ))}
          </div>
        </div>
      ))}

      {(data?.unassigned || []).length > 0 && (
        <div className="hold-row">
          <span className="hold-name" style={{ color: '#b45309' }}>⚠️ شرکت‌های بدون هلدینگ</span>
          <div className="hold-companies">
            {data.unassigned.map((c) => (
              <span className="hold-co" key={c.id}>
                🏭 {c.name}
                {canEdit && <span style={{ cursor: 'pointer' }} title="انتساب به هلدینگ" onClick={() => move(c.id, null)}>↩️</span>}
                {user.role === 'ADMIN' && <span className="x" title="حذف" onClick={() => remove(c.id)}>🗑️</span>}
              </span>
            ))}
          </div>
        </div>
      )}

      {canEdit && (
        <>
          <div className="filter-bar" style={{ marginTop: 12 }}>
            <div className="field">
              <label>نوع</label>
              <select value={kind} onChange={(e) => setKind(e.target.value)}>
                <option value="HOLDING">هلدینگ جدید</option>
                <option value="COMPANY">شرکت زیرمجموعه</option>
              </select>
            </div>
            <div className="field">
              <label>نام</label>
              <input value={name} onChange={(e) => setName(e.target.value)} placeholder="مثلا هلدینگ فناوری اطلاعات" />
            </div>
            {kind === 'COMPANY' && (
              <div className="field">
                <label>هلدینگ مادر</label>
                <select value={parent} onChange={(e) => setParent(e.target.value)}>
                  <option value="">— بدون هلدینگ —</option>
                  {(data?.holdings || []).map((h) => <option key={h.id} value={h.id}>{h.name}</option>)}
                </select>
              </div>
            )}
            <button className="btn" disabled={!name.trim()} onClick={add}>+ ثبت در ساختار</button>
          </div>

          {allCompanies.length > 0 && (
            <div className="filter-bar">
              <div className="field">
                <label>انتساب سریع شرکت به هلدینگ</label>
                <select value={assignCo} onChange={(e) => setAssignCo(e.target.value)}>
                  <option value="">— شرکت —</option>
                  {allCompanies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </div>
              <div className="field">
                <label>هلدینگ</label>
                <select value={assignTo} onChange={(e) => setAssignTo(e.target.value)}>
                  <option value="">— بدون هلدینگ —</option>
                  {(data?.holdings || []).map((h) => <option key={h.id} value={h.id}>{h.name}</option>)}
                </select>
              </div>
              <button className="btn secondary" disabled={!assignCo} onClick={assign}>انتساب</button>
            </div>
          )}
        </>
      )}
    </div>
  )
}
