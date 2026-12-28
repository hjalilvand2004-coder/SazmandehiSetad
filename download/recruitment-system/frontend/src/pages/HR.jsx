// منابع انسانی — مودال ثبت/ویرایش نیرو، سه نمای کارت/جدول/نموداری، تحلیل استاندارد و واکشی کارسنجی
import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { Panel, Field, ErrMsg, OkMsg, Modal, ConfirmModal } from '../components.jsx'
import { faNum } from '../jalali.js'
import { BarChart, HBarChart, StackedChart, AreaChart } from '../charts.jsx'
import HoldingsManager from './HoldingsManager.jsx'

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
  const [units, setUnits] = useState([])
  const [companies, setCompanies] = useState([])
  const [orgFilter, setOrgFilter] = useState('')
  const [rows, setRows] = useState([])
  const [error, setError] = useState('')
  const [okMsg, setOkMsg] = useState('')
  const [view, setView] = useState('cards')
  const [modal, setModal] = useState(null) // {mode:'new'} | {mode:'edit', row} | {mode:'del', row}
  const [fStatus, setFStatus] = useState('')
  const [fEmploy, setFEmploy] = useState('')
  const [q, setQ] = useState('')
  const canEdit = ['COMPANY', 'HQ_HR', 'ADMIN'].includes(user.role)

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

  function refetch() { loadAll(orgFilter) }

  // ---------- واکشی کارسنجی ----------
  const [karsanji, setKarsanji] = useState(null)
  const [kBusy, setKBusy] = useState(false)
  function fetchKarsanji() {
    setKBusy(true); setError(''); setOkMsg('')
    api.get('/org/karsanji-sync')
      .then((d) => { setKarsanji(d); setOkMsg('داده کمبود نیرو از سامانه کارسنجی واکشی شد') })
      .catch((e) => setError(e.message))
      .finally(() => setKBusy(false))
  }

  // ---------- نمای نموداری: توزیع وضعیت به‌تفکیک واحد ----------
  function buildStack() {
    const byUnit = {}
    for (const r of rows) {
      const k = r.org_unit_name || 'بدون واحد'
      byUnit[k] = byUnit[k] || [0, 0, 0]
      const idx = r.status === 'ACTIVE' ? 0 : r.status === 'LEAVE' ? 1 : 2
      byUnit[k][idx] += 1
    }
    return Object.entries(byUnit).sort((a, b) => (b[1][0] - a[1][0])).slice(0, 12)
      .map(([label, values]) => ({ label, values }))
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h2>👥 منابع انسانی</h2>
          <div className="sub">مدیریت نیروی انسانی تشکیلات — فرم اطلاعات در مودال، سه نمای کارت / جدول / نموداری</div>
        </div>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
          <button className="btn secondary sm" onClick={fetchKarsanji} disabled={kBusy}>
            {kBusy ? <span className="spin" /> : '🔄'} واکشی از سامانه کارسنجی
          </button>
          <Link className="btn sm secondary" to="/org">نمودار تشکیلاتی ←</Link>
          {canEdit && <button className="btn" onClick={() => setModal({ mode: 'new' })}>＋ افزودن منابع انسانی</button>}
        </div>
      </div>

      <HoldingsManager user={user} />
      <ErrMsg text={error} />
      <OkMsg text={okMsg} />

      {karsanji && (
        <div className="card">
          <div className="karsanji-panel">
            <div>
              <b style={{ color: 'var(--accent)' }}>📡 نتیجه واکشی کارسنجی</b>
              <div className="karsanji-result">
                منبع: {karsanji.source} | زمان همگام‌سازی: {faNum(karsanji.synced_at.slice(0, 10))}
                {karsanji.orgs.map((o) => (
                  <span key={o.org_name} style={{ display: 'block' }}>
                    <b>{o.org_name}</b>: {faNum(o.active)}/{faNum(o.authorized)} شاغل ({faNum(o.fill_pct)}٪) —
                    {' '}کمبود <b style={{ color: o.vacancy ? 'var(--warning)' : 'var(--success)' }}>{faNum(o.vacancy)}</b> نفر
                    {o.units.length ? ` (پرکمبودترین: ${o.units[0].unit} با ${faNum(o.units[0].vacancy)} نفر)` : ' (بدون کمبود)'}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {summary ? (
        <>
          <div className="kpi-strip">
            {summary.orgs.map((o) => (
              <div className="kpi" key={o.org_name}>
                <div className="num">{faNum(o.fill_pct)}٪</div>
                <div className="lbl">پرشدن ظرفیت — {o.org_name}</div>
                <div style={{ fontSize: 11, color: 'var(--text-3)' }}>{faNum(o.active)} از {faNum(o.authorized)} پست مصوب — کمبود {faNum(o.vacancy)}</div>
              </div>
            ))}
          </div>
          <div className="grid cols-2">
            <Panel title="توزیع وضعیت نیرو به‌تفکیک واحد" icon="📊" note="شاغل / مرخصی / قطع همکاری — نمای انباشته">
              <StackedChart data={buildStack()} legend={['شاغل', 'مرخصی', 'قطع همکاری']} />
            </Panel>
            <Panel title="نیروی انسانی به‌تفکیک واحد (۱۰ واحد نخست)" icon="📶">
              <HBarChart data={(summary.units || []).slice(0, 10).map((u) => ({ label: u.unit, value: u.employees_active }))} unit=" نفر" />
            </Panel>
          </div>
          <div className="grid cols-2" style={{ marginTop: 0 }}>
            <Panel title="نرخ پرشدن ظرفیت واحدها" icon="🎯">
              <HBarChart data={(summary.units || []).filter((u) => u.authorized > 0).slice(0, 10)
                .map((u) => ({ label: u.unit, value: u.fill_pct, sub: `${faNum(u.employees_active)}/${faNum(u.authorized)}` }))} unit="٪" />
            </Panel>
            <Panel title="روند جذب نیرو به‌تفکیک سال (شمسی)" icon="📈">
              <AreaChart data={(summary.hire_trend || []).map((t) => ({ label: t.label, value: t.value }))} />
            </Panel>
          </div>
          <div className="grid cols-2" style={{ marginTop: 0 }}>
            <Panel title="ترکیب نوع استخدام" icon="🧩">
              <HBarChart data={(summary.employment_dist || []).map((d) => ({ label: d.label, value: d.value }))} unit=" نفر" />
            </Panel>
            <Panel title="پست‌های سازمانی به‌تفکیک نوع شغل" icon="🧱">
              <BarChart data={(summary.post_type_dist || []).map((d) => ({ label: d.label, value: d.value }))} />
            </Panel>
          </div>
        </>
      ) : null}

      <Panel title={`فهرست منابع انسانی (${faNum(rows.length)})`} icon="📋"
        note={
          <div className="view-switch" style={{ display: 'inline-flex' }}>
            {[['cards', '🗂 کارت'], ['table', '📋 جدول'], ['chart', '📊 نموداری']].map(([v, l]) => (
              <button key={v} className={view === v ? 'on' : ''} onClick={() => setView(v)}>{l}</button>
            ))}
          </div>
        }>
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
          <>
            {view === 'cards' && (
              <div className="emp-cards">
                {rows.map((r) => (
                  <div className="emp-card" key={r.id}>
                    {canEdit && (
                      <div className="e-actions">
                        <button className="org-act edit" title="ویرایش" onClick={() => setModal({ mode: 'edit', row: r })}>✏️</button>
                        <button className="org-act del" title="حذف" onClick={() => setModal({ mode: 'del', row: r })}>🗑️</button>
                      </div>
                    )}
                    <div className="e-top">
                      <div className="e-avatar">{(r.full_name || '?').trim().charAt(0)}</div>
                      <div>
                        <div className="e-name">{r.full_name}</div>
                        <div className="e-code">کد پرسنلی: {r.personnel_code || '—'}</div>
                      </div>
                    </div>
                    <div className="e-badges">
                      <span className={`badge ${r.status === 'ACTIVE' ? 'b-green' : r.status === 'LEAVE' ? 'b-amber' : 'b-red'}`}>{r.status_label}</span>
                      <span className="badge b-blue">{r.employment_type_label}</span>
                    </div>
                    <div className="e-meta">
                      <span>🏢 <b>{r.org_unit_name || '—'}</b></span>
                      <span>💼 {r.position_title || r.job_title || '—'}</span>
                      <span>📅 استخدام: {r.hire_date || '—'}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {view === 'table' && (
              <div className="tbl-wrap">
                <table className="tbl">
                  <thead><tr><th>نام و نام خانوادگی</th><th>کد پرسنلی</th><th>واحد</th><th>پست</th><th>نوع استخدام</th><th>وضعیت</th><th>تاریخ استخدام</th>{canEdit ? <th></th> : null}</tr></thead>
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
                        {canEdit ? (
                          <td className="row-actions">
                            <button className="btn secondary sm" onClick={() => setModal({ mode: 'edit', row: r })}>ویرایش</button>
                            <button className="btn danger sm" onClick={() => setModal({ mode: 'del', row: r })}>حذف</button>
                          </td>
                        ) : null}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {view === 'chart' && (
              <div style={{ display: 'grid', gap: 16 }}>
                <Panel title="ترکیب وضعیت نیرو در هر واحد" icon="📊">
                  <StackedChart data={buildStack()} legend={['شاغل', 'مرخصی', 'قطع همکاری']} />
                </Panel>
                <Panel title="مقایسه شمار نیروی واحدها" icon="📶">
                  <HBarChart data={(summary?.units || []).slice(0, 14).map((u) => ({ label: `${u.unit}`, value: u.employees_active }))} unit=" نفر" />
                </Panel>
                <Panel title="روند استخدام سالانه" icon="📈">
                  <AreaChart data={(summary?.hire_trend || []).map((t) => ({ label: t.label, value: t.value }))} height={190} />
                </Panel>
              </div>
            )}
          </>
        )}
      </Panel>

      {/* ---------- مودال‌های منابع انسانی ---------- */}
      {modal?.mode === 'del' ? (
        <ConfirmModal title="حذف نیروی انسانی" icon="🗑️" danger
          message={`رکورد «${modal.row.full_name}» (کد پرسنلی ${modal.row.personnel_code || '—'}) از منابع انسانی حذف خواهد شد.\nاین عملیات بازگشت‌پذیر نیست.`}
          confirmLabel="حذف رکورد"
          onClose={() => setModal(null)}
          onConfirm={() => {
            api.del(`/org/employees/${modal.row.id}`)
              .then(() => { setOkMsg('رکورد حذف شد'); refetch() })
              .catch((e) => setError(e.message))
          }} />
      ) : modal ? (
        <EmployeeModal
          mode={modal.mode}
          row={modal.row}
          units={units}
          onClose={() => setModal(null)}
          onSaved={(msg) => { setOkMsg(msg); setModal(null); refetch() }}
        />
      ) : null}
    </>
  )
}

/* ---------- مودال ثبت/ویرایش نیروی انسانی ---------- */
function EmployeeModal({ mode, row, units, onClose, onSaved }) {
  const isEdit = mode === 'edit'
  const [form, setForm] = useState(isEdit ? {
    full_name: row.full_name, national_id: row.national_id, personnel_code: row.personnel_code,
    org_unit_id: row.org_unit_id || '', org_position_id: row.org_position_id || '',
    employment_type: row.employment_type, status: row.status, job_title: row.job_title,
    education: row.education, hire_date: row.hire_date,
  } : { ...EMPTY })
  const [unitPos, setUnitPos] = useState([])
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')

  useEffect(() => {
    if (form.org_unit_id) {
      api.get(`/org/units/${form.org_unit_id}`).then((d) => setUnitPos(d.positions || [])).catch(() => setUnitPos([]))
    } else setUnitPos([])
  }, [form.org_unit_id])

  function submit() {
    if (!form.full_name.trim()) { setErr('نام و نام خانوادگی الزامی است'); return }
    setBusy(true); setErr('')
    const body = {
      ...form,
      org_unit_id: form.org_unit_id ? Number(form.org_unit_id) : null,
      org_position_id: form.org_position_id ? Number(form.org_position_id) : null,
    }
    const call = isEdit ? api.patch(`/org/employees/${row.id}`, body) : api.post('/org/employees', body)
    call.then((d) => onSaved(isEdit ? 'ویرایش نیرو ثبت شد' : (d.message || 'نیروی جدید ثبت شد')))
      .catch((e) => setErr(e.message))
      .finally(() => setBusy(false))
  }

  return (
    <Modal title={isEdit ? `ویرایش اطلاعات نیرو: ${row.full_name}` : 'ثبت منابع انسانی جدید'} icon={isEdit ? '✏️' : '👤'} wide
      subtitle="اطلاعات نیروی انسانی در تشکیلات سازمانی — فیلدهای ستاره‌دار الزامی هستند"
      onClose={onClose}
      footer={
        <>
          <button className="btn secondary" onClick={onClose}>انصراف</button>
          <button className="btn" onClick={submit} disabled={busy}>{busy ? <span className="spin" /> : isEdit ? '💾 ذخیره تغییرات' : '👤 ثبت نیرو'}</button>
        </>
      }>
      <ErrMsg text={err} />
      <div className="grid cols-2">
        <Field label="نام و نام خانوادگی *"><input value={form.full_name} autoFocus onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="مثلاً علی محمدی" /></Field>
        <Field label="کد ملی"><input value={form.national_id} onChange={(e) => setForm({ ...form, national_id: e.target.value })} placeholder="۰۰۱۲۳۴۵۶۷۸" /></Field>
        <Field label="کد پرسنلی"><input value={form.personnel_code} onChange={(e) => setForm({ ...form, personnel_code: e.target.value })} placeholder="۱۱۲۳۴" /></Field>
        <Field label="واحد تشکیلاتی" hint="از ساختار تشکیلاتی سامانه">
          <select value={form.org_unit_id} onChange={(e) => setForm({ ...form, org_unit_id: e.target.value, org_position_id: '' })}>
            <option value="">— انتخاب واحد —</option>
            {units.map((u) => <option key={u.id} value={u.id}>{u.label}</option>)}
          </select>
        </Field>
        <Field label="پست سازمانی">
          <select value={form.org_position_id} onChange={(e) => setForm({ ...form, org_position_id: e.target.value })}>
            <option value="">— بدون پست مشخص —</option>
            {unitPos.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}
          </select>
        </Field>
        <Field label="نوع استخدام *">
          <select value={form.employment_type} onChange={(e) => setForm({ ...form, employment_type: e.target.value })}>
            {EMPLOYMENT.map((t) => <option key={t.v} value={t.v}>{t.l}</option>)}
          </select>
        </Field>
        <Field label="وضعیت *">
          <select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
            {STATUSES.map((t) => <option key={t.v} value={t.v}>{t.l}</option>)}
          </select>
        </Field>
        <Field label="تاریخ استخدام (شمسی)"><input value={form.hire_date} onChange={(e) => setForm({ ...form, hire_date: e.target.value })} placeholder="۱۴۰۲/۰۵/۰۱" /></Field>
        <Field label="تحصیلات"><input value={form.education} onChange={(e) => setForm({ ...form, education: e.target.value })} placeholder="کارشناسی مهندسی برق" /></Field>
        <Field label="سمت / عنوان شغلی"><input value={form.job_title} onChange={(e) => setForm({ ...form, job_title: e.target.value })} placeholder="در صورت خالی بودن از پست سازمانی گرفته می‌شود" /></Field>
      </div>
    </Modal>
  )
}
