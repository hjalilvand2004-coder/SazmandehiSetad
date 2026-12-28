// Shared UI components: badges, panels, timeline, tables.
import React from 'react'
import { fmtDateTime, faNum, deadlineInfo } from './jalali.js'

const STATUS_COLORS = {
  DRAFT: 'b-gray',
  SUBMITTED: 'b-amber',
  HQ_REVIEW: 'b-blue',
  PERMITTED: 'b-teal',
  TCG_IN_PROGRESS: 'b-indigo',
  TCG_RESULTS: 'b-purple',
  COMMITTEE_FINAL: 'b-cyan',
  SECURITY_IN_PROGRESS: 'b-orange',
  SELECTION_IN_PROGRESS: 'b-lime',
  DOCS_SUBMITTED: 'b-sky',
  FINALIZED: 'b-green',
  CLOSED: 'b-slate',
  REJECTED_BY_GROUP: 'b-red',
  REJECTED_BY_HQ: 'b-red',
}

const APPLICANT_COLORS = {
  REGISTERED: 'b-gray',
  SELECTED: 'b-blue',
  COMMITTEE_APPROVED: 'b-cyan',
  COMMITTEE_REJECTED: 'b-red',
  SECURITY_CLEARED: 'b-teal',
  SECURITY_REJECTED: 'b-red',
  SELECTION_CLEARED: 'b-green',
  SELECTION_REJECTED: 'b-red',
  HIRED: 'b-green',
}

export function StatusBadge({ status, label }) {
  return <span className={`badge ${STATUS_COLORS[status] || 'b-gray'}`}>{label}</span>
}

export function ApplicantBadge({ status, label }) {
  return <span className={`badge ${APPLICANT_COLORS[status] || 'b-gray'}`}>{label}</span>
}

export function DeadlineChip({ item }) {
  if (!item || !item.deadline) return null
  const info = deadlineInfo(item.deadline)
  if (!info) return null
  const txt = info.overdue
    ? `${faNum(Math.abs(info.days))} روز تأخیر در تعیین تکلیف`
    : `${faNum(info.days)} روز تا مهلت تعیین تکلیف`
  return <span className={`badge ${info.overdue ? 'b-red' : 'b-amber'}`}>⏳ {txt}</span>
}

export function Panel({ title, icon, children, note }) {
  return (
    <div className="card">
      <h3>{icon ? <span>{icon}</span> : null} {title}</h3>
      {note ? <p className="hint" style={{ marginTop: -6, color: 'var(--muted)', fontSize: 12.5 }}>{note}</p> : null}
      {children}
    </div>
  )
}

export function OkMsg({ text }) {
  return text ? <div className="msg-ok">✅ {text}</div> : null
}

export function ErrMsg({ text }) {
  return text ? <div className="msg-err">⚠️ {text}</div> : null
}

export function Field({ label, hint, children }) {
  return (
    <div className="field">
      <label>{label}</label>
      {children}
      {hint ? <span className="hint">{hint}</span> : null}
    </div>
  )
}

export function Timeline({ logs }) {
  if (!logs || !logs.length) return <div className="empty">تاریخچه‌ای ثبت نشده است</div>
  const items = [...logs].reverse()
  return (
    <div className="timeline">
      {items.map((lg) => (
        <div className="tl-item" key={lg.id}>
          <div className="tl-action">{lg.action}</div>
          <div className="tl-meta">
            {lg.actor_role} — {lg.actor_name} | {fmtDateTime(lg.created_at)}
          </div>
          {lg.comment ? <div className="tl-comment">{lg.comment}</div> : null}
        </div>
      ))}
    </div>
  )
}

export function Meta({ k, v }) {
  return (
    <div className="meta-item">
      <div className="k">{k}</div>
      <div className="v">{v}</div>
    </div>
  )
}

/* ---------- مودال شکیل سراسری ---------- */
export function Modal({ title, icon = '📝', subtitle, onClose, children, footer, wide = false, tone = 'primary' }) {
  React.useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose?.()
    document.addEventListener('keydown', onKey)
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = ''
    }
  }, [onClose])
  return (
    <div className="modal-overlay" onMouseDown={(e) => e.target === e.currentTarget && onClose?.()}>
      <div className={`modal-card tone-${tone}${wide ? ' wide' : ''}`} role="dialog" aria-modal="true" aria-label={title}>
        <div className="modal-head">
          <div className="modal-ico">{icon}</div>
          <div className="modal-tt">
            <div className="t">{title}</div>
            {subtitle ? <div className="s">{subtitle}</div> : null}
          </div>
          <button className="modal-close" onClick={onClose} title="بستن (Esc)">✕</button>
        </div>
        <div className="modal-body">{children}</div>
        {footer ? <div className="modal-foot">{footer}</div> : null}
      </div>
    </div>
  )
}

export function ConfirmModal({ title = 'تأیید عملیات', icon = '⚠️', message, confirmLabel = 'تأیید و انجام', danger = false, onConfirm, onClose }) {
  return (
    <Modal title={title} icon={icon} onClose={onClose} tone={danger ? 'danger' : 'primary'}
      footer={
        <>
          <button className="btn secondary" onClick={onClose}>انصراف</button>
          <button className={danger ? 'btn danger' : 'btn'} onClick={() => { onConfirm?.(); onClose?.() }}>{confirmLabel}</button>
        </>
      }>
      <div style={{ fontSize: 13.5, lineHeight: 2.1, color: 'var(--text-1)' }}>{message}</div>
    </Modal>
  )
}
