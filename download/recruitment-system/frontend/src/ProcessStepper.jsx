// نوار شماتیک گردش کار — نمایش وضعیت/شمارش پرونده‌ها در هر مرحله
import React from 'react'

export const STAGES = [
  { s: 'DRAFT', t: 'ثبت درخواست', i: '📝' },
  { s: 'SUBMITTED', t: 'ارسال به گروه', i: '📤' },
  { s: 'HQ_REVIEW', t: 'بررسی ستاد', i: '🏛️' },
  { s: 'PERMITTED', t: 'صدور مجوز', i: '🪪' },
  { s: 'TCG_IN_PROGRESS', t: 'کارمندیابی', i: '🧪' },
  { s: 'TCG_RESULTS', t: 'اعلام نتایج', i: '🏁' },
  { s: 'COMMITTEE_FINAL', t: 'کمیته مرحله ۲', i: '🏛️' },
  { s: 'SECURITY_IN_PROGRESS', t: 'حراست', i: '🛡️' },
  { s: 'SELECTION_IN_PROGRESS', t: 'گزینش', i: '🔍' },
  { s: 'DOCS_SUBMITTED', t: 'مستندات نهایی', i: '📨' },
  { s: 'FINALIZED', t: 'قرار رسمی', i: '✍️' },
]

const REJECT_PREFIX = 'REJECTED'
export function stageIndex(status) {
  if (status === 'CLOSED') return 0
  const i = STAGES.findIndex((x) => x.s === status)
  return i >= 0 ? i : 0
}
export function isRejected(status) {
  return status.startsWith(REJECT_PREFIX)
}

/** خط گام‌ها با شمارش پرونده‌های هر مرحله — برای کارتابل و لیست درخواست‌ها */
export function ProcessCountsBar({ counts, total, onSelect, selected }) {
  const sum = total ?? Object.values(counts || {}).reduce((a, b) => a + (b || 0), 0)
  return (
    <div className="ps-wrap">
      <div className="ps-head">
        <span className="ps-title">🗺️ شماتیک گردش کار ۱۱ گامی</span>
        <span className="ps-total">{(sum || 0).toLocaleString('fa-IR')} پرونده در جریان</span>
      </div>
      <div className="ps-track">
        {STAGES.map((st, i) => {
          const c = (counts || {})[st.s] || 0
          const active = selected === st.s
          return (
            <div
              key={st.s}
              className={'ps-step' + (c > 0 ? ' has' : '') + (active ? ' active' : '')}
              onClick={() => onSelect && onSelect(st.s)}
              title={`${st.t}${c ? ` — ${c.toLocaleString('fa-IR')} پرونده` : ''}`}
            >
              <span className="ps-dot"><span>{st.i}</span></span>
              <span className="ps-label">{st.t}</span>
              {c > 0 ? <span className="ps-count">{c.toLocaleString('fa-IR')}</span> : null}
            </div>
          )
        })}
      </div>
    </div>
  )
}

/** وضعیت یک پرونده در گردش کار — برای صفحه جزئیات */
export function ProcessStepper({ status }) {
  const idx = stageIndex(status)
  const rejected = isRejected(status)
  const pct = Math.round((idx / (STAGES.length - 1)) * 100)
  return (
    <div className="ps-wrap">
      <div className="ps-head">
        <span className="ps-title">🗺️ جایگاه پرونده در گردش کار</span>
        {rejected
          ? <span className="ps-badge ps-badge-red">⛔ رد شده در مرحله «{STAGES[idx]?.t}»</span>
          : status === 'CLOSED'
            ? <span className="ps-badge">🔒 بسته‌شده بدون نتیجه</span>
            : <span className="ps-badge ps-badge-green">مرحله فعلی: {STAGES[idx]?.t}</span>}
      </div>
      <div className="ps-line"><div className="ps-fill" style={{ width: `${pct}%` }} /></div>
      <div className="ps-track">
        {STAGES.map((st, i) => (
          <div key={st.s} className={'ps-step' + (i < idx ? ' done' : '') + (i === idx && !rejected ? ' active' : '') + (i === idx && rejected ? ' rejected' : '')}>
            <span className="ps-dot">{i < idx ? '✓' : <span>{st.i}</span>}</span>
            <span className="ps-label">{st.t}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
