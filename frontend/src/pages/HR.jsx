// مدیریت نیروی انسانی — فرم اطلاعات، فهرست با فیلتر و گزارش تحلیلی تشکیلات
import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { Panel, ErrMsg, OkMsg, Field } from '../components.jsx'
import { faNum } from '../jalali.js'
import { BarChart, HBarChart, DonutChart } from '../charts.jsx'

const EMPLOYMENT = [
  { v: 'OFFICIAL', l: 'رسمی' },
  { v: 'CONTRACTUAL', l: 'قراردادی' },
  { v: 'PROJECT', l: 'پروژه‌ای' },
  { v: 'TEMPORARY', l: 'موقت / ساعتی' },
]
const STATUSES = [
  { v: 'ACTIVE', l: 'شاغل' },
  { v: 'LEAVE', l: 'مرخصی / مأموریت بلندمدت' },
  { v: 'SEPARATED', l: 'قطع همکاری' },
]

const EMPTY = {
  full_name: '', national_id: '', personnel_code: '', org_unit_id: '', org_position_id: '',
  employment_type: 'OFFICIAL', status: 'ACTIVE', job_title: '', education: '', hire_date: '',
}

export default function HR({ user }) {
  const [summary, setSummary] = useState(null)
  const [units, setUnits] = useState([])   // flat list for form select
  const [companies, setCompanies] = useState([])
  const [orgFilter, setOrgFilter] = useState('')
  const [rows, setRows] = useState([])
  const [error, setError] = useState('')
  const [okMsg, setOkMsg] = useState('')
  const [form, setForm] = useState(EMPTY)
  const [editingId, setEditingId] = useState(null)
  const [fStatus, setFStatus] = useState('')
  const [fEmploy, setFEmploy] = useState('')
  const [q, setQ] = useState('')

  function collect(roots, d = 0, out = []) {
    for (const u of roots || []) {
      out.push({ id: u.id, label: `${'　'.repeat(d)}${u.name}`, org: u.org_name })
      collect(u.children, d + 1, out)
    }
    return out
  }

  function loadAll(org = '') {
    api.get(`/org/tree${org ? `?org_name=${encodeURIComponent(org)}` : ''}`).then((d) => {
      setUnits(collect(d.roots))
    }).catch((e) => setError(e.message))
    api.get(`/org/summary${org ? `?org_name=${encodeURIComponent(org)}` : ''}`).then(setSummary).catch((e) => setError(e.message))
    const p = new URLSearchParams()
    if (org) p.set('org_name', org)
    if (fStatus) p.set('status', fStatus)
    if (fEmploy) p.set('employment_type', fEmploy)
    if (q) p.set('q', q)
    api.get(`/org/employees?${p.toString()}`).then(setRows).catch((e) => setError(e.message))
  }
  useEffect(() => {
    api.get('/org/companies').then(setCompanies).catch(() => {})
    loadAll('')
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function refetch() {
    loadAll(orgFilter)
  }

  function submit() {
    setError(''); setOkMsg('')
    const body = {
      ...form,
      org_unit_id: form.org_unit_id ? Number(form.org_unit_id) : null,
      org_position_id: form.org_position_id ? Number(form.org_position_id) : null,
    }
    const call = editingId ? api.patch(`/org/employees/${editingId}`, body) : api.post('/org/employees', body)
    call.then((d) => {
      setOkMsg(d.message || 'ذخیره شد')
      setForm(EMPTY)
      setEditingId(null)
      refetch()
    }).catch((e) => setError(e.message))
  }

  function editRow(r) {
    setEditingId(r.id)
    setForm({
      full_name: r.full_name, national_id: r.national_id, personnel_code: r.personnel_code,
      org_unit_id: r.org_unit_id || '', org_position_id: r.org_position_id || '',
      employment_type: r.employment_type, status: r.status, job_title: r.job_title,
      education: r.education, hire_date: r.hire_date,
    })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  function deleteRow(r) {
    api.del(`/org/employees/${r.id}`).then(() => { setOkMsg('حذف شد'); refetch() }).catch((e) => setError(e.message))
  }

  const [unitPosCache, setUnitPosCache] = useState({})
  const unitPositions = (uid) => (unitPosCache[uid] || [])
  useEffect(() => {
    if (form.org_unit_id) {
      api.get(`/org/units/${form.org_unit_id}`).then((d) => {
        setUnitPosCache((c) => ({ ...c, [d.id]: d.positions }))
      }).catch(() => {})
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [form.org_unit_id])

  return (
    <>
      <div className="page-head">
        <div>
          <h2>👥 مدیریت نیروی انسانی</h2>
          <div className="sub">فرم اطلاعاتی نیروها، فهرست با فیلتر و گزارش تحلیلی منابع انسانی تشکیلات</div>
        </div>
        <Link className="btn sm secondary" to="/org">نمودار تشکیلاتی ←</Link>
      </div>
      <ErrMsg text={error} />
      <OkMsg text={okMsg} />

      {summary ? (
        <>
          <div className="kpi-strip">
            {summary.orgs.map((o) => (
              <div className="kpi" key={o.org_name}>
                <div className="num">{faNum(o.vacancy)}</div>
                <div className="lbl">کمبود نیرو — {o.org_name}</div>
                <div style={{ fontSize: 11, color: 'var(--text-3)' }}>{faNum(o.active)} از {faNum(o.authorized)} پست مصوب ({faNum(o.fill_pct)}٪)</div>
              </div>
            ))}
          </div>
          <div className="grid cols-2">
            <Panel title="نرخ پرشدن ظرفیت واحدها" icon="📶">
              <HBarChart data={(summary.units || []).filter((u) => u.authorized > 0).slice(0, 10)
                .map((u) => ({ label: u.unit, value: u.fill_pct, sub: `${faNum(u.employees_active)}/${faNum(u.authorized)}` }))} unit="٪" />
            </Panel>
            <Panel title="ترکیب نوع استخدام" icon="🥧">
              <DonutChart data={(summary.employment_dist || []).map((d) => ({ label: d.label, value: d.value }))} />
            </Panel>
          </div>
          <div className="grid cols-2" style={{ marginTop: 0 }}>
            <Panel title="وضعیت نیروها" icon="🥧">
              <DonutChart data={(summary.status_dist || []).map((d) => ({ label: d.label, value: d.value }))} />
            </Panel>
            <Panel title="روند جذب به تفکیک سال (شمسی)" icon="📈">
              <BarChart data={(summary.hire_trend || []).map((t) => ({ label: t.label, value: t.value }))} />
            </Panel>
          </div>
        </>
      ) : null}

      <Panel title="فرم اطلاعات نیروی انسانی" icon="📝" note={editingId ? `در حال ویرایش رکورد شماره ${faNum(editingId)}` : 'برای ثبت نیروی جدید تکمیل کنید'}>
        <div className="grid cols-3">
          <Field label="نام و نام خانوادگی *"><input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></Field>
          <Field label="کد ملی"><input value={form.national_id} onChange={(e) => setForm({ ...form, national_id: e.target.value })} /></Field>
          <Field label="کد پرسنلی"><input value={form.personnel_code} onChange={(e) => setForm({ ...form, personnel_code: e.target.value })} /></Field>
          <Field label="واحد تشکیلاتی">
            <select value={form.org_unit_id} onChange={(e) => setForm({ ...form, org_unit_id: e.target.value, org_position_id: '' })}>
              <option value="">— انتخاب واحد —</option>
              {units.map((u) => <option key={u.id} value={u.id}>{u.label}</option>)}
            </select>
          </Field>
          <Field label="پست سازمانی">
            <select value={form.org_position_id} onChange={(e) => setForm({ ...form, org_position_id: e.target.value })}>
              <option value="">— بدون پست مشخص —</option>
              {(unitPositions(form.org_unit_id) || []).map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}
            </select>
          </Field>
          <Field label="نوع استخدام">
            <select value={form.employment_type} onChange={(e) => setForm({ ...form, employment_type: e.target.value })}>
              {EMPLOYMENT.map((t) => <option key={t.v} value={t.v}>{t.l}</option>)}
            </select>
          </Field>
          <Field label="وضعیت">
            <select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
              {STATUSES.map((t) => <option key={t.v} value={t.v}>{t.l}</option>)}
            </select>
          </Field>
          <Field label="تاریخ استخدام (شمسی)"><input value={form.hire_date} onChange={(e) => setForm({ ...form, hire_date: e.target.value })} placeholder="۱۴۰۲/۰۵/۰۱" /></Field>
          <Field label="تحصیلات"><input value={form.education} onChange={(e) => setForm({ ...form, education: e.target.value })} /></Field>
        </div>
        <div style={{ display: 'flex', gap: 10, marginTop: 12 }}>
          <button className="btn" onClick={submit}>{editingId ? '💾 ذخیره ویرایش' : '➕ ثبت نیروی جدید'}</button>
          {editingId ? <button className="btn secondary" onClick={() => { setEditingId(null); setForm(EMPTY) }}>انصراف</button> : null}
        </div>
      </Panel>

      <Panel title={`فهرست نیروی انسانی (${faNum(rows.length)})`} icon="📋">
        <div className="filter-bar">
          {user.role !== 'COMPANY' && (
            <div className="field">
              <label>شرکت</label>
              <select value={orgFilter} onChange={(e) => { setOrgFilter(e.target.value); loadAll(e.target.value) }}>
                <option value="">همه شرکت‌ها</option>
                {companies.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
          )}
          <div className="field">
            <label>وضعیت</label>
            <select value={fStatus} onChange={(e) => setFStatus(e.target.value)}>
              <option value="">همه</option>
              {STATUSES.map((t) => <option key={t.v} value={t.v}>{t.l}</option>)}
            </select>
          </div>
          <div className="field">
            <label>نوع استخدام</label>
            <select value={fEmploy} onChange={(e) => setFEmploy(e.target.value)}>
              <option value="">همه</option>
              {EMPLOYMENT.map((t) => <option key={t.v} value={t.v}>{t.l}</option>)}
            </select>
          </div>
          <div className="field">
            <label>جست‌وجو</label>
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="نام یا کد پرسنلی" />
          </div>
          <button className="btn secondary sm" onClick={refetch} style={{ alignSelf: 'flex-end' }}>اعمال فیلتر</button>
        </div>
        {rows.length === 0 ? <div className="empty">رکوردی یافت نشد</div> : (
          <div className="tbl-wrap">
            <table className="tbl">
              <thead><tr><th>نام و نام خانوادگی</th><th>کد پرسنلی</th><th>واحد</th><th>پست</th><th>نوع استخدام</th><th>وضعیت</th><th>تاریخ استخدام</th><th></th></tr></thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id}>
                    <td><b>{r.full_name}</b></td>
                    <td>{r.personnel_code}</td>
                    <td>{r.org_unit_name || '—'}</td>
                    <td>{r.position_title || r.job_title || '—'}</td>
                    <td>{r.employment_type_label}</td>
                    <td><span className={`badge ${r.status === 'ACTIVE' ? 'b-green' : r.status === 'LEAVE' ? 'b-amber' : 'b-red'}`}>{r.status_label}</span></td>
                    <td>{r.hire_date || '—'}</td>
                    <td className="row-actions">
                      <button className="btn secondary sm" onClick={() => editRow(r)}>ویرایش</button>
                      <button className="btn danger sm" onClick={() => deleteRow(r)}>حذف</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </>
  )
}
