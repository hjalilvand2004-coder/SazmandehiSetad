// گزارش‌های مدیریتی — ۶ گزارش با نمودار، تعریف شاخص، فیلترها و دریل‌دان چندلایه (تا ۳ لایه)
import React, { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Panel, OkMsg, ErrMsg, Timeline } from '../components.jsx'
import { fmtDateTime, faNum } from '../jalali.js'
import { BarChart, HBarChart, DonutChart, FunnelChart, RingPct } from '../charts.jsx'

const PERIODS = [
  { v: '', l: 'کل بازه زمانی' },
  { v: '30', l: '۳۰ روز اخیر' },
  { v: '90', l: '۹۰ روز اخیر' },
  { v: '180', l: '۶ ماه اخیر' },
]

const POSITION_TYPES = [{ v: '', l: 'همه شغل‌ها' }, { v: 'EXPERT', l: 'کارشناسی و بالاتر' }, { v: 'WORKER', l: 'کارگری' }]

export default function Reports({ user }) {
  const [catalog, setCatalog] = useState([])
  const [current, setCurrent] = useState('')
  const [period, setPeriod] = useState('')
  const [org, setOrg] = useState('')
  const [positionType, setPositionType] = useState('')
  const [companies, setCompanies] = useState([])
  const [holding, setHolding] = useState('')
  const [holdingsList, setHoldingsList] = useState([])
  const [holdingMap, setHoldingMap] = useState({})
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  // دریل‌دان: لایه ۲ (تفکیک انتخابی) و لایه ۳ (جزئیات پرونده)
  const [drill, setDrill] = useState(null)
  const [layer3, setLayer3] = useState(null)

  useEffect(() => {
    api.get('/reports').then((c) => {
      setCatalog(c)
      if (c.length) setCurrent(c[0].id)
    }).catch((e) => setError(e.message))
    api.get('/org/companies').then(setCompanies).catch(() => {})
    api.get('/org/holdings').then((d) => setHoldingsList(d.holdings || [])).catch(() => {})
    api.get('/org/holding-map').then(setHoldingMap).catch(() => {})
  }, [])

  useEffect(() => {
    if (!current) return
    setBusy(true)
    setError('')
    setData(null)
    setDrill(null)
    setLayer3(null)
    api.get(`/reports/${current}${queryStr()}`)
      .then((d) => { setData(d); setBusy(false) })
      .catch((e) => { setError(e.message); setBusy(false) })
  }, [current, period, org, positionType, holding])

  function queryStr(extra = {}) {
    const params = []
    if (holding) params.push(`holding=${encodeURIComponent(holding)}`)
    if (org) params.push(`org=${encodeURIComponent(org)}`)
    if (positionType) params.push(`position_type=${positionType}`)
    if (period) {
      const to = new Date().toISOString().slice(0, 10)
      const from = new Date(Date.now() - Number(period) * 86400000).toISOString().slice(0, 10)
      params.push(`from_date=${from}`, `to_date=${to}`)
    }
    for (const [k, v] of Object.entries(extra)) if (v) params.push(`${k}=${encodeURIComponent(v)}`)
    return params.length ? '?' + params.join('&') : ''
  }

  function openDrill(key, value) {
    setDrill({ key, value })
    setLayer3(null)
  }
  function openLayer3(requestId) {
    setLayer3(requestId)
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h2>📊 گزارش‌های مدیریتی و تحلیلی</h2>
          <div className="sub">چندلایه: روی نمودارها و ردیف‌ها کلیک کنید تا جزئیات بیشتر (لایه ۲ و ۳) باز شود — {user.role_label}</div>
        </div>
      </div>

      {catalog.length === 0 && !error ? <div className="empty">گزارشی برای نقش شما تعریف نشده است</div> : null}
      <ErrMsg text={error} />

      <div className="card">
        <div className="filter-bar">
          <div className="field">
            <label>گزارش</label>
            <select value={current} onChange={(e) => setCurrent(e.target.value)}>
              {catalog.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
            </select>
          </div>
          <div className="field">
            <label>بازه زمانی</label>
            <select value={period} onChange={(e) => setPeriod(e.target.value)}>
              {PERIODS.map((p) => <option key={p.v} value={p.v}>{p.l}</option>)}
            </select>
          </div>
          {user.role !== 'COMPANY' && holdingsList.length > 0 && (
            <div className="field">
              <label>هلدینگ</label>
              <select value={holding} onChange={(e) => setHolding(e.target.value)}>
                <option value="">همه هلدینگ‌ها</option>
                {holdingsList.map((h) => <option key={h.id} value={h.name}>{h.name}</option>)}
              </select>
            </div>
          )}
          {user.role !== 'COMPANY' && (
            <div className="field">
              <label>شرکت</label>
              <select value={org} onChange={(e) => setOrg(e.target.value)}>
                <option value="">همه شرکت‌ها</option>
                {companies.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
          )}
          <div className="field">
            <label>نوع شغل</label>
            <select value={positionType} onChange={(e) => setPositionType(e.target.value)}>
              {POSITION_TYPES.map((p) => <option key={p.v} value={p.v}>{p.l}</option>)}
            </select>
          </div>
        </div>
        {data && (
          <div className="report-meta">
            <div className="def"><b>تعریف شاخص:</b> {data.definition}</div>
            <div><b>بازه زمانی:</b> {data.period.label}</div>
            <div><b>فیلترهای اعمال‌شده:</b> {Object.entries(data.filters_applied || {}).map(([k, v]) => `${k}: ${v}`).join(' | ')}</div>
            <div><b>آخرین به‌روزرسانی:</b> {fmtDateTime(data.generated_at)}</div>
            <div><b>منبع داده:</b> {data.data_source}</div>
          </div>
        )}
      </div>

      {busy ? <div className="empty">در حال محاسبه گزارش...</div> : null}
      {data && <ReportBody id={data.id} data={data.data} onDrill={openDrill} />}

      {drill && data && (
        <DrillPanel rid={data.id} drill={drill} queryStr={queryStr} onClose={() => setDrill(null)}
          onLayer3={openLayer3} layer3={layer3} clearLayer3={() => setLayer3(null)} />
      )}
    </>
  )
}

/* ================= لایه ۲ و ۳: پنل دریل‌دان ================= */
function DrillPanel({ rid, drill, queryStr, onClose, onLayer3, layer3, clearLayer3 }) {
  const [d, setD] = useState(null)
  const [err, setErr] = useState('')
  const [reqDetail, setReqDetail] = useState(null)
  useEffect(() => {
    setD(null); setErr('')
    api.get(`/reports/${rid}/drill?key=${encodeURIComponent(drill.key)}&value=${encodeURIComponent(drill.value)}${queryStr()}`)
      .then(setD)
      .catch((e) => setErr(e.message))
  }, [rid, drill])

  useEffect(() => {
    if (!layer3) { setReqDetail(null); return }
    setReqDetail(null)
    api.get(`/requests/${layer3}`).then(setReqDetail).catch((e) => setErr(e.message))
  }, [layer3])

  return (
    <div className="drill-panel">
      <div className="card">
        <div className="drill-crumb">
          <span className="crumb">لایه ۱ — نمای کلی گزارش</span>
          <span className="crumb cur">لایه ۲ — {d?.title || 'در حال واکشی...'}</span>
          {layer3 ? <span className="crumb cur">لایه ۳ — جزئیات پرونده</span> : null}
          {layer3 ? <button className="btn secondary sm" onClick={clearLayer3}>بازگشت به لایه ۲</button> : null}
          <button className="btn secondary sm" style={{ marginInlineStart: 'auto' }} onClick={onClose}>✕ بستن تفکیک</button>
        </div>
        <ErrMsg text={err} />
        {d ? (
          d.rows.length === 0 ? <div className="empty">موردی برای این تفکیک یافت نشد</div> : (
            <div className="tbl-wrap">
              <table className="tbl">
                <thead><tr>
                  {Object.values(d.columns).map((c, i) => <th key={i}>{c}</th>)}
                  <th></th>
                </tr></thead>
                <tbody>
                  {d.rows.map((r, i) => (
                    <tr key={i} className={r.request_id ? 'clickable' : ''}
                      onClick={r.request_id ? () => onLayer3(r.request_id) : undefined}>
                      {Object.keys(d.columns).map((k, j) => (
                        <td key={j}>{typeof r[k] === 'number' ? faNum(r[k]) : (r[k] ?? '—')}</td>
                      ))}
                      <td>{r.request_id ? <span className="badge b-purple">مشاهده پرونده ←</span> : null}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        ) : !err ? <div className="empty"><span className="spin" /> در حال واکشی تفکیک...</div> : null}
        {d ? <div className="access-hint">آخرین به‌روزرسانی تفکیک: {fmtDateTime(d.generated_at)} — {Object.entries(d.filters_applied || {}).map(([k, v]) => `${k}: ${v}`).join(' | ')}</div> : null}

        {reqDetail ? (
          <>
            <hr className="hr-line" />
            <h4 style={{ margin: '0 0 10px' }}>🧾 لایه ۳ — جزئیات پرونده {reqDetail.request_no}</h4>
            <div className="meta-grid" style={{ marginBottom: 10 }}>
              <div className="meta-item"><div className="k">موضوع</div><div className="v">{reqDetail.subject}</div></div>
              <div className="meta-item"><div className="k">شرکت / هلدینگ</div><div className="v">{reqDetail.company_org}{holdingMap[reqDetail.company_org] ? <span className="holding-badge">🏢 {holdingMap[reqDetail.company_org]}</span> : null}</div></div>
              <div className="meta-item"><div className="k">وضعیت فعلی</div><div className="v">{reqDetail.status_label}</div></div>
              <div className="meta-item"><div className="k">ساختار مصوب</div><div className="v">{faNum(reqDetail.structure_size)} نفر</div></div>
            </div>
            <Timeline logs={reqDetail.logs} />
            <div className="access-hint">
              <a href={`#/requests/${reqDetail.id}`} style={{ color: 'var(--accent)' }}>مشاهده صفحه کامل پرونده ←</a>
            </div>
          </>
        ) : null}
      </div>
    </div>
  )
}

/* چیپ قابل کلیک برای دریل‌دان سریع */
function DrillChip({ label, value, hint, onClick }) {
  return (
    <button className="kpi clickable-kpi" onClick={onClick}
      style={{ cursor: 'pointer', textAlign: 'start', border: '1.5px solid var(--glass-border)' }}
      title={hint || 'برای مشاهده جزئیات کلیک کنید'}>
      <div className="num">{value}</div>
      <div className="lbl">{label} {hint ? '⤵' : ''}</div>
    </button>
  )
}

function ReportBody({ id, data, onDrill }) {
  if (!data) return null
  if (id === 'stage_dwell') return <StageDwell data={data} onDrill={onDrill} />
  if (id === 'decision_deadline') return <DecisionDeadline data={data} onDrill={onDrill} />
  if (id === 'capacity') return <Capacity data={data} onDrill={onDrill} />
  if (id === 'funnel') return <Funnel data={data} onDrill={onDrill} />
  if (id === 'pending_checks') return <PendingChecks data={data} onDrill={onDrill} />
  if (id === 'integrations') return <Integrations data={data} onDrill={onDrill} />
  return null
}

/* ---------- ۱) توقف پرونده‌ها ---------- */
function StageDwell({ data, onDrill }) {
  const open = data.stages.filter((s) => s.open_count > 0)
  return (
    <>
      <div className="kpi-strip">
        <div className="kpi"><div className="num">{faNum(data.total_requests)}</div><div className="lbl">کل پرونده‌ها</div></div>
        <div className="kpi"><div className="num">{faNum(data.stages.reduce((s, x) => s + x.open_count, 0))}</div><div className="lbl">پرونده‌های در جریان</div></div>
      </div>
      <div className="grid cols-2" style={{ marginTop: 14 }}>
        <Panel title="تعداد پرونده متوقف در هر مرحله — کلیک = تفکیک مرحله ⤵" icon="⏸️">
          <HBarChart data={open.map((s) => ({ label: s.label, value: s.open_count, status: s.status }))}
            unit=" پرونده" onSelect={(d) => onDrill('stage', d.status)} />
        </Panel>
        <Panel title="میانگین مدت توقف فعلی به تفکیک مرحله (روز)" icon="⏱️">
          <BarChart data={open.map((s) => ({ label: s.label, value: s.open_avg_days, sub: 'روز' }))} />
        </Panel>
      </div>
      <Panel title="جدول تفصیلی مراحل — کلیک روی ردیف مرحله = تفکیک ⤵" icon="📋" note="ستون‌های تاریخی از تاریخچه گردش کار محاسبه می‌شوند (پرونده‌هایی که از آن مرحله عبور کرده‌اند).">
        <div className="tbl-wrap">
          <table className="tbl">
            <thead><tr><th>مرحله</th><th>متوقف فعلی</th><th>میانگین توقف فعلی (روز)</th><th>گذر تاریخی</th><th>میانگین تاریخی (روز)</th><th>حداکثر (روز)</th></tr></thead>
            <tbody>
              {data.stages.filter((s) => s.open_count || s.hist_count).map((s) => (
                <tr key={s.status} className={s.open_count ? 'clickable' : ''} onClick={s.open_count ? () => onDrill('stage', s.status) : undefined}>
                  <td>{s.label}</td>
                  <td><span className="badge b-purple">{faNum(s.open_count)}</span></td>
                  <td>{faNum(s.open_avg_days)}</td>
                  <td><span className="badge b-gray">{faNum(s.hist_count)}</span></td>
                  <td>{faNum(s.hist_avg_days)}</td>
                  <td>{faNum(s.hist_max_days)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
      <Panel title="به تفکیک شرکت / هلدینگ — کلیک روی شرکت = توزیع مراحل ⤵" icon="🏢">
        <div className="tbl-wrap">
          <table className="tbl">
            <thead><tr><th>شرکت</th><th>پرونده‌ها</th><th>متوقف فعلی</th><th>میانگین توقف (روز)</th><th>توزیع مراحل</th></tr></thead>
            <tbody>
              {data.companies.map((c) => (
                <tr key={c.company} className="clickable" onClick={() => onDrill('company', c.company)}>
                  <td><b>{c.company}</b></td>
                  <td>{faNum(c.requests)}</td>
                  <td><span className="badge b-amber">{faNum(c.open_total)}</span></td>
                  <td>{faNum(c.open_avg_days)}</td>
                  <td>{c.stages.map((s) => <span key={s.status} className="badge b-gray" style={{ marginInlineEnd: 4 }}>{s.label}: {faNum(s.count)}</span>)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </>
  )
}

/* ---------- ۲) مهلت تعیین‌تکلیف ---------- */
function DecisionDeadline({ data, onDrill }) {
  return (
    <>
      <div className="kpi-strip">
        <div className="kpi"><div className="num">{faNum(data.on_time_pct)}٪</div><div className="lbl">تعیین‌تکلیف در مهلت {faNum(data.deadline_days)} روزه</div></div>
        <DrillChip label="تعیین‌تکلیف‌شده در مهلت" value={faNum(data.on_time)} hint="لایه ۲" onClick={() => onDrill('bucket', 'on_time')} />
        <DrillChip label="خارج از مهلت" value={faNum(data.late)} hint="لایه ۲" onClick={() => onDrill('bucket', 'late')} />
        <DrillChip label="عودت به شرکت" value={faNum(data.returned_total)} hint="لایه ۲" onClick={() => onDrill('bucket', 'returned')} />
        <DrillChip label="در انتظار تعیین تکلیف" value={faNum(data.pending_total)} hint="لایه ۲" onClick={() => onDrill('bucket', 'pending')} />
        <div className="kpi"><div className="num">{faNum(data.avg_days)}</div><div className="lbl">میانگین زمان تصمیم (روز)</div></div>
      </div>
      <div className="grid cols-2" style={{ marginTop: 14 }}>
        <Panel title="ترکیب تعیین‌تکلیف‌ها" icon="🥧">
          <DonutChart data={[
            { label: 'در مهلت مصوب', value: data.on_time },
            { label: 'خارج از مهلت', value: data.late },
            { label: 'در انتظار', value: data.pending_total },
          ]} />
          <div className="access-hint">برای تفکیک از چیپ‌های بالا استفاده کنید ⤵</div>
        </Panel>
        <Panel title="به تفکیک شرکت" icon="🏢">
          <div className="tbl-wrap">
            <table className="tbl">
              <thead><tr><th>شرکت</th><th>تعیین‌تکلیف‌شده</th><th>در مهلت</th><th>خارج از مهلت</th><th>در انتظار</th></tr></thead>
              <tbody>
                {data.by_company.map((c) => (
                  <tr key={c.company}><td><b>{c.company}</b></td><td>{faNum(c.decided)}</td>
                    <td><span className="badge b-green">{faNum(c.on_time)}</span></td>
                    <td><span className="badge b-red">{faNum(c.late)}</span></td>
                    <td>{faNum(c.pending)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      </div>
      {data.pending_overdue.length > 0 && (
        <Panel title="⚠️ پرونده‌های معوق (پایان‌یافته مهلت، بدون تعیین تکلیف)" icon="🚨" note="بر اساس بخشنامه، تأخیر به معنای تأیید خودکار نیست.">
          <div className="tbl-wrap">
            <table className="tbl">
              <thead><tr><th>شماره</th><th>شرکت</th><th>موضوع</th><th>روزهای تأخیر</th></tr></thead>
              <tbody>
                {data.pending_overdue.map((o, i) => (
                  <tr key={i}><td>{o.request_no}</td><td>{o.company}</td><td>{o.subject}</td>
                    <td><span className="badge b-red">{faNum(o.days_over)} روز تأخیر</span></td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}
    </>
  )
}

/* ---------- ۳) ظرفیت ردیف‌های شغلی ---------- */
function Capacity({ data, onDrill }) {
  const rows = data.rows || []
  const byJob = {}
  for (const r of rows) {
    const k = r.job_title
    byJob[k] = byJob[k] || { approved: 0, hired: 0, requested: 0 }
    byJob[k].approved += r.approved
    byJob[k].hired += r.hired
    byJob[k].requested += r.requested
  }
  return (
    <>
      <div className="kpi-strip">
        <div className="kpi"><div className="num">{faNum(data.totals.requested)}</div><div className="lbl">درخواستی شرکت‌ها</div></div>
        <div className="kpi"><div className="num">{faNum(data.totals.approved)}</div><div className="lbl">ظرفیت مجاز (مجوز)</div></div>
        <div className="kpi"><div className="num">{faNum(data.totals.hired)}</div><div className="lbl">مصرف‌شده (قرار رسمی)</div></div>
        <div className="kpi"><div className="num">{faNum(data.totals.remaining)}</div><div className="lbl">باقی‌مانده</div></div>
      </div>
      <div className="grid cols-2" style={{ marginTop: 14 }}>
        <Panel title="ظرفیت مجاز به تفکیک عنوان شغلی — کلیک = تفکیک درخواست‌ها ⤵" icon="📶">
          <HBarChart data={Object.entries(byJob).map(([k, v]) => ({ label: k, value: v.approved, job: k }))}
            unit=" نفر" onSelect={(d) => onDrill('job', d.job)} />
        </Panel>
        <Panel title="مصرف‌شده به تفکیک عنوان شغلی — کلیک = تفکیک ⤵" icon="✅">
          <HBarChart data={Object.entries(byJob).map(([k, v]) => ({ label: k, value: v.hired, job: k }))}
            unit=" نفر" onSelect={(d) => onDrill('job', d.job)} />
        </Panel>
      </div>
      <Panel title="جدول تفصیلی ردیف‌های شغلی" icon="📋">
        <div className="tbl-wrap">
          <table className="tbl">
            <thead><tr><th>ردیف شغلی</th><th>نوع</th><th>شرکت / درخواست</th><th>درخواستی</th><th>مجاز</th><th>مصرف‌شده</th><th>باقی‌مانده</th><th>مصرف</th><th>وضعیت درخواست</th></tr></thead>
            <tbody>
              {rows.map((r, i) => (
                <tr key={i}>
                  <td><b>{r.job_title}</b></td>
                  <td><span className={`badge ${r.position_type === 'EXPERT' ? 'b-indigo' : 'b-slate'}`}>{r.position_type === 'EXPERT' ? 'کارشناسی' : 'کارگری'}</span></td>
                  <td>{r.company}<div style={{ fontSize: 11, color: 'var(--text-3)' }}>{r.request_no}</div></td>
                  <td>{faNum(r.requested)}</td>
                  <td>{faNum(r.approved)}</td>
                  <td>{faNum(r.hired)}</td>
                  <td><span className="badge b-teal">{faNum(r.remaining)}</span></td>
                  <td><span className="badge b-purple">{faNum(r.utilization_pct)}٪</span></td>
                  <td>{r.status_label}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </>
  )
}

/* ---------- ۴) قیف جذب ---------- */
function Funnel({ data, onDrill }) {
  return (
    <>
      <div className="kpi-strip">
        <div className="kpi"><div className="num">{faNum(data.total_applicants)}</div><div className="lbl">کل ثبت‌نام‌ها</div></div>
        <div className="kpi"><div className="num">{faNum(data.conversion_pct)}٪</div><div className="lbl">نرخ تبدیل تا قرار رسمی</div></div>
      </div>
      <div className="grid cols-2" style={{ marginTop: 14 }}>
        <Panel title="قیف جذب — کلیک روی هر پله = فهرست متقاضیان ⤵" icon="🔻" note="درصد روی هر پله: نسبت به پله قبل">
          <FunnelChart steps={data.steps} onSelect={(s) => onDrill('step', s.status)} />
        </Panel>
        <Panel title="ترکیب نهایی متقاضیان" icon="🥧">
          <DonutChart data={[
            ...data.steps.filter((s) => s.count > 0).slice(-3).map((s) => ({ label: s.label, value: s.count })),
            ...data.rejected.filter((r) => r.count > 0).map((r) => ({ label: r.label, value: r.count })),
          ]} />
          <hr className="hr-line" />
          <div>
            {data.rejected.map((r) => (
              <div key={r.label} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12.5, marginBottom: 6 }}>
                <span style={{ color: 'var(--text-2)' }}>{r.label}</span>
                <b style={{ color: 'var(--danger)' }}>{faNum(r.count)}</b>
              </div>
            ))}
          </div>
        </Panel>
      </div>
    </>
  )
}

/* ---------- ۵) منتظر حراست/گزینش ---------- */
function PendingChecks({ data, onDrill }) {
  return (
    <>
      <div className="kpi-strip">
        <DrillChip label="منتظر بررسی حراست" value={faNum(data.awaiting_security)} hint="تفکیک پرونده‌ها" onClick={() => onDrill('queue', 'security')} />
        <DrillChip label="منتظر بررسی گزینش" value={faNum(data.awaiting_selection)} hint="تفکیک پرونده‌ها" onClick={() => onDrill('queue', 'selection')} />
        <div className="kpi"><div className="num">{faNum(data.security_in_progress_requests)}</div><div className="lbl">پرونده در مرحله حراست</div></div>
        <div className="kpi"><div className="num">{faNum(data.selection_in_progress_requests)}</div><div className="lbl">پرونده در مرحله گزینش</div></div>
      </div>
      <div className="grid cols-2" style={{ marginTop: 14 }}>
        <Panel title="توزیع صف‌های بررسی" icon="🥧">
          <DonutChart data={[
            { label: 'در صف حراست', value: data.awaiting_security },
            { label: 'در صف گزینش', value: data.awaiting_selection },
          ]} />
          <div className="access-hint">برای تفکیک پرونده‌ای از چیپ‌های بالا استفاده کنید ⤵</div>
        </Panel>
        <Panel title="به تفکیک شرکت (فقط شمارش تجمیعی)" icon="🏢">
          <div className="tbl-wrap">
            <table className="tbl">
              <thead><tr><th>شرکت</th><th>منتظر حراست</th><th>منتظر گزینش</th></tr></thead>
              <tbody>
                {data.by_company.map((c, i) => (
                  <tr key={i}><td><b>{c.company}</b></td><td><span className="badge b-orange">{faNum(c.awaiting_security)}</span></td>
                    <td><span className="badge b-cyan">{faNum(c.awaiting_selection)}</span></td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="msg-warn" style={{ marginTop: 10 }}>{data.confidentiality_note}</div>
        </Panel>
      </div>
    </>
  )
}

/* ---------- ۶) مغایرت‌ها و راهکاران ---------- */
function Integrations({ data, onDrill }) {
  const ex = data.exchange_summary
  return (
    <>
      <div className="grid cols-2">
        <Panel title="وضعیت تبادل با سامانه منابع انسانی مقصد (راهکاران)" icon="🔄">
          <div style={{ display: 'flex', gap: 22, alignItems: 'center', flexWrap: 'wrap' }}>
            <RingPct pct={Math.round(((ex.SUCCESS || 0) * 100) / Math.max(data.exchange_total, 1))} label="نرخ موفقیت تبادل" color="#34d399" />
            <DonutChart data={[
              { label: 'موفق', value: ex.SUCCESS || 0 },
              { label: 'ناموفق', value: ex.FAILED || 0 },
              { label: 'در انتظار', value: ex.PENDING || 0 },
            ]} size={150} />
          </div>
          <div className="access-hint">{data.reference_note}</div>
        </Panel>
        <Panel title="کنترل‌های مغایرت‌یابی — کلیک = فهرست پرونده‌های دارای مغایرت ⤵" icon="🧮">
          <div className="tbl-wrap">
            <table className="tbl">
              <thead><tr><th>کد</th><th>مغایرت</th><th>تعداد</th><th>نمونه پرونده‌ها</th></tr></thead>
              <tbody>
                {data.discrepancies.map((d) => (
                  <tr key={d.code} className={d.count ? 'clickable' : ''} onClick={d.count ? () => onDrill('discrepancy', d.code) : undefined}>
                    <td><b>{d.code}</b></td>
                    <td><b>{d.label}</b><div style={{ fontSize: 11, color: 'var(--text-3)' }}>{d.description}</div></td>
                    <td><span className={`badge ${d.count ? (d.severity === 'high' ? 'b-red' : 'b-amber') : 'b-green'}`}>{faNum(d.count)}</span></td>
                    <td style={{ fontSize: 11 }}>{d.examples?.join('، ') || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      </div>
      <Panel title="فهرست تبادل‌های ناموفق نیازمند رسیدگی" icon="⚠️" note="پس از رفع علت، ارسال مجدد بدون ایجاد رکورد تکراری انجام شود.">
        {data.failed_exchanges.length === 0 ? (
          <div className="empty">تبادل ناموفقی ثبت نشده است</div>
        ) : (
          <div className="tbl-wrap">
            <table className="tbl">
              <thead><tr><th>درخواست</th><th>نوع تراکنش</th><th>خطا</th><th>تلاش‌ها</th><th>آخرین تلاش</th></tr></thead>
              <tbody>
                {data.failed_exchanges.map((f, i) => (
                  <tr key={i}>
                    <td>{f.request_no}</td><td>{f.kind}</td>
                    <td style={{ color: 'var(--danger)' }}>{f.error_text}</td>
                    <td>{faNum(f.attempts)}</td>
                    <td>{f.updated_at ? fmtDateTime(f.updated_at) : '—'}</td>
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
