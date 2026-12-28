import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { StatusBadge, DeadlineChip } from '../components.jsx'
import { ProcessCountsBar } from '../ProcessStepper.jsx'
import { faNum, fmtDate } from '../jalali.js'

const FILTERS = [
  { key: 'all', label: 'همه' },
  { key: 'active', label: 'در جریان' },
  { key: 'terminal', label: 'پایان‌یافته' },
  { key: 'overdue', label: 'خارج از مهلت' },
]

const TERMINAL = ['FINALIZED', 'CLOSED', 'REJECTED_BY_GROUP', 'REJECTED_BY_HQ']

export default function Requests() {
  const [items, setItems] = useState(null)
  const [error, setError] = useState('')
  const [filter, setFilter] = useState('all')

  useEffect(() => {
    api.get('/requests').then(setItems).catch((e) => setError(e.message))
  }, [])

  if (error) return <div className="msg-err">{error}</div>
  if (!items) return <div className="empty">در حال بارگذاری...</div>

  let shown = items
  if (filter === 'active') shown = items.filter((r) => !TERMINAL.includes(r.status))
  if (filter === 'terminal') shown = items.filter((r) => TERMINAL.includes(r.status))
  if (filter === 'overdue') shown = items.filter((r) => r.overdue)

  return (
    <div className="card">
      <div className="section-title">
        <h3 style={{ margin: 0 }}>درخواست‌های جذب نیرو</h3>
        <Link className="btn sm" to="/requests/new">+ ثبت درخواست جدید (شرکت)</Link>
      </div>
      <ProcessCountsBar
        counts={items.reduce((m, r) => ({ ...m, [r.status]: (m[r.status] || 0) + 1 }), {})}
        total={items.length}
      />
      <div className="filters">
        {FILTERS.map((f) => (
          <button key={f.key} className={filter === f.key ? 'active' : ''} onClick={() => setFilter(f.key)}>
            {f.label} ({faNum(
              f.key === 'all' ? items.length
              : f.key === 'active' ? items.filter((r) => !TERMINAL.includes(r.status)).length
              : f.key === 'terminal' ? items.filter((r) => TERMINAL.includes(r.status)).length
              : items.filter((r) => r.overdue).length
            )})
          </button>
        ))}
      </div>
      {shown.length === 0 ? (
        <div className="empty">درخواستی یافت نشد</div>
      ) : (
        <div className="tbl-wrap">
          <table className="tbl">
            <thead>
              <tr>
                <th>شماره</th>
                <th>شرکت</th>
                <th>موضوع</th>
                <th>پست‌ها</th>
                <th>ظرفیت</th>
                <th>مجوز جذب</th>
                <th>استخدام‌شده</th>
                <th>وضعیت</th>
                <th>مهلت هلدینگ</th>
                <th>تاریخ ثبت</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {shown.map((r) => (
                <tr key={r.id} style={r.overdue ? { background: '#fff8f7' } : undefined}>
                  <td><Link to={`/requests/${r.id}`}><b>{r.request_no}</b></Link></td>
                  <td>{r.company_org}</td>
                  <td style={{ maxWidth: 220 }}>{r.subject}</td>
                  <td>{faNum(r.positions_count)}</td>
                  <td>{faNum(r.requested_sum)} نفر</td>
                  <td>{r.permit_no || '—'}</td>
                  <td>{faNum(r.hired_count)}</td>
                  <td><StatusBadge status={r.status} label={r.status_label} /></td>
                  <td><DeadlineChip item={r} /></td>
                  <td>{fmtDate(r.created_at)}</td>
                  <td><Link className="btn sm secondary" to={`/requests/${r.id}`}>جزئیات</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
