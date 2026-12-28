import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { StatusBadge, DeadlineChip, Panel } from '../components.jsx'
import { ProcessCountsBar } from '../ProcessStepper.jsx'
import { faNum } from '../jalali.js'

export default function Dashboard({ user }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.get('/dashboard').then(setData).catch((e) => setError(e.message))
  }, [])

  if (error) return <div className="msg-err">{error}</div>
  if (!data) return <div className="empty">در حال بارگذاری داشبورد...</div>

  const kpi = data.kpi || {}
  const cards = [
    { n: kpi.total_requests ?? 0, l: 'کل درخواست‌های جذب', i: '🗂️', c: 'kpi-purple' },
    { n: (data.tasks || []).length, l: 'اقدامات در انتظار شما', i: '⚡', c: 'kpi-pink' },
    { n: (data.overdue || []).length, l: 'تجاوز از مهلت یک‌هفته‌ای', i: '⏳', c: 'kpi-red' },
    { n: kpi.hired_total ?? 0, l: 'قرار رسمی صادرشده', i: '✍️', c: 'kpi-green' },
  ]
  if (kpi.avg_decision_days !== undefined) {
    cards.push({ n: `${faNum(kpi.avg_decision_days)} روز`, l: 'میانگین زمان تعیین تکلیف هلدینگ' })
  }

  return (
    <>
      <div className="card">
        <div className="section-title">
          <h3 style={{ margin: 0 }}>👋 خوش آمدید، {user.full_name}</h3>
          <span className="step-chip">نقش: {user.role_label}</span>
        </div>
        <div className="grid cols-4">
          {cards.map((c, i) => (
            <div className={`kpi ${c.c}`} key={i}>
              <div className="kpi-ic">{c.i}</div>
              <div className="num">{c.n}</div>
              <div className="lbl">{c.l}</div>
            </div>
          ))}
        </div>
      </div>

      <ProcessCountsBar
        counts={(data.status_counts || []).reduce((m, x) => ({ ...m, [x.status]: x.count }), {})}
        total={kpi.total_requests ?? 0}
      />

      <Panel title="کارتابل اقدامات شما" icon="🗂️">
        {data.tasks.length === 0 ? (
          <div className="empty">در حال حاضر اقدام در انتظاری برای نقش شما وجود ندارد</div>
        ) : (
          <div className="tbl-wrap">
            <table className="tbl">
              <thead>
                <tr>
                  <th>شماره درخواست</th>
                  <th>شرکت</th>
                  <th>موضوع</th>
                  <th>وضعیت</th>
                  <th>اقدام مورد نیاز</th>
                  <th>مهلت</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {data.tasks.map((t) => (
                  <tr key={t.id}>
                    <td><Link to={`/requests/${t.id}`}>{t.request_no}</Link></td>
                    <td>{t.company_org}</td>
                    <td style={{ maxWidth: 240 }}>{t.subject}</td>
                    <td><StatusBadge status={t.status} label={t.status_label} /></td>
                    <td style={{ fontWeight: 700 }}>{t.action}</td>
                    <td><DeadlineChip item={t} /></td>
                    <td><Link className="btn sm secondary" to={`/requests/${t.id}`}>مشاهده</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>

      {(data.overdue || []).length > 0 && (
        <Panel title="⚠️ درخواست‌های خارج از مهلت یک‌هفته‌ای تعیین تکلیف" note="طبق بخشنامه، هلدینگ باید حداکثر ظرف یک هفته درخواست شرکت را تعیین تکلیف کند.">
          <div className="tbl-wrap">
            <table className="tbl">
              <thead><tr><th>شماره</th><th>شرکت</th><th>موضوع</th><th>مهلت</th><th></th></tr></thead>
              <tbody>
                {data.overdue.map((t) => (
                  <tr key={t.id}>
                    <td><Link to={`/requests/${t.id}`}>{t.request_no}</Link></td>
                    <td>{t.company_org}</td>
                    <td>{t.subject}</td>
                    <td><DeadlineChip item={t} /></td>
                    <td><Link className="btn sm secondary" to={`/requests/${t.id}`}>بررسی</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      )}

      <Panel title="وضعیت درخواست‌ها" icon="📊">
        {data.status_counts.length === 0 ? (
          <div className="empty">هنوز درخواستی ثبت نشده است</div>
        ) : (
          <div className="row-actions">
            {data.status_counts.map((s) => (
              <span key={s.status} className="badge b-blue" style={{ fontSize: 12.5 }}>
                {s.label}: {faNum(s.count)}
              </span>
            ))}
          </div>
        )}
      </Panel>
    </>
  )
}
