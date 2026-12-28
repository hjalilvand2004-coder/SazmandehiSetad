import React, { useCallback, useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api } from '../api.js'
import { StatusBadge, ApplicantBadge, DeadlineChip, Panel, Meta, Timeline, ErrMsg } from '../components.jsx'
import { faNum, fmtDateTime } from '../jalali.js'
import { ProcessStepper } from '../ProcessStepper.jsx'
import {
  SubmitPanel, CommitteeReviewPanel, PermitPanel, StartTcgPanel, TcgPanel,
  FinalCommitteePanel, IntroducePanel, CheckPanel, SendDocsPanel, FinalizePanel, ClosePanel,
} from '../panels.jsx'

export default function RequestDetail({ user }) {
  const { id } = useParams()
  const [d, setD] = useState(null)
  const [error, setError] = useState('')

  const load = useCallback(() => {
    api.get(`/requests/${id}`).then(setD).catch((e) => setError(e.message))
  }, [id])
  useEffect(() => { load() }, [load])

  if (error) return <div className="msg-err">{error}</div>
  if (!d) return <div className="empty">در حال بارگذاری...</div>

  const acts = d.allowed_actions || []
  const has = (a) => acts.includes(a)
  const isTcgEditing = has('edit_scores')

  return (
    <>
      {/* --- سرصفحه درخواست --- */}
      <div className="card">
        <div className="section-title">
          <h3 style={{ margin: 0 }}>{d.request_no} — {d.subject}</h3>
          <div className="row-actions">
            <StatusBadge status={d.status} label={d.status_label} />
            <DeadlineChip item={d} />
          </div>
        </div>
        <ProcessStepper status={d.status} />
        <div className="meta-grid">
          <Meta k="شرکت" v={d.company_org} />
          <Meta k="ساختار مصوب حوزه ستادی" v={`${faNum(d.structure_size)} نفر`} />
          <Meta k="نفرات قطع همکاری" v={`${faNum(d.separations_count)} نفر`} />
          <Meta k="جمع ظرفیت درخواستی" v={`${faNum(d.requested_sum)} نفر (سقف مجاز: ${faNum(d.cap_max)})`} />
          <Meta k="تاریخ ثبت" v={fmtDateTime(d.created_at)} />
          {d.submitted_at && <Meta k="تاریخ ارسال به گروه" v={fmtDateTime(d.submitted_at)} />}
          {d.tcg && <Meta k="قرارداد TCG" v={d.tcg.contract_no} />}
          {d.permit && <Meta k="مجوز جذب" v={`${d.permit.permit_no} (${d.permit.issue_date})`} />}
          {d.hired_count > 0 && <Meta k="استخدام‌شده" v={`${faNum(d.hired_count)} نفر`} />}
        </div>
        {d.description && <p style={{ marginBottom: 0, color: '#344054' }}>{d.description}</p>}
      </div>

      {/* --- پنل‌های اقدام مطابق نقش و مرحله --- */}
      {has('submit') && <SubmitPanel request={d} onDone={load} />}
      {has('committee_review') && <CommitteeReviewPanel request={d} onDone={load} />}
      {has('permit') && <PermitPanel request={d} onDone={load} />}
      {has('start_tcg') && <StartTcgPanel request={d} onDone={load} />}
      {has('add_applicants') && <TcgPanel request={d} onDone={load} />}
      {has('final_committee') && <FinalCommitteePanel request={d} onDone={load} />}
      {has('introduce_security') && <IntroducePanel request={d} onDone={load} />}
      {has('security_check') && <CheckPanel request={d} kind="security" onDone={load} />}
      {has('selection_check') && <CheckPanel request={d} kind="selection" onDone={load} />}
      {(has('send_docs') || has('close')) && <SendDocsPanel request={d} onDone={load} />}
      {has('finalize') && <FinalizePanel request={d} onDone={load} />}
      {has('close') && !has('send_docs') && <ClosePanel request={d} onDone={load} />}

      {/* --- پست‌های سازمانی --- */}
      <Panel title="عناوین سازمانی / مشاغل نیازمند جذب و شرایط احراز" icon="📋">
        <div className="tbl-wrap">
          <table className="tbl">
            <thead>
              <tr>
                <th>عنوان سازمانی</th><th>شغل</th><th>نوع</th><th>تعداد</th>
                <th>تحصیلات</th><th>رشته</th><th>سابقه</th><th>سن</th><th>کد طبقه‌بندی</th>
                {d.permit && <th>مجوز</th>}
              </tr>
            </thead>
            <tbody>
              {d.positions.map((p) => {
                const permitItem = d.permit?.items.find((it) => it.position_item_id === p.id)
                return (
                  <tr key={p.id}>
                    <td>{p.org_title}</td>
                    <td><b>{p.job_title}</b></td>
                    <td>{p.position_type_label}</td>
                    <td>{faNum(p.count)}</td>
                    <td>{p.education || '—'}</td>
                    <td>{p.field || '—'}</td>
                    <td>{faNum(p.min_experience)} سال</td>
                    <td>{p.age_range || '—'}</td>
                    <td>{p.classification_code || '—'}</td>
                    {d.permit && <td>{permitItem ? `${faNum(permitItem.approved_count)} نفر` : '—'}</td>}
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
        {d.separations_detail && <p style={{ marginBottom: 0, fontSize: 12.5, color: 'var(--muted)' }}>نفرات قطع همکاری: {d.separations_detail}</p>}
      </Panel>

      {/* --- متقاضیان --- */}
      {d.applicants.length > 0 && (
        <Panel title="متقاضیان و نتایج آزمون‌ها" icon="👥"
          note={isTcgEditing ? 'نمرات (از ۲۰) را ثبت کنید، نفرات برتر را تیک بزنید و ذخیره نمایید.' : undefined}>
          <div className="tbl-wrap">
            <table className="tbl">
              <thead>
                <tr>
                  <th>نام</th><th>شغل هدف</th><th>تحصیلات</th><th>سابقه</th>
                  <th>کتبی</th><th>هوش</th><th>شخصیت</th><th>مصاحبه</th><th>مجموع</th>
                  {isTcgEditing && <th>انتخاب</th>}
                  <th>وضعیت</th><th>حراست</th><th>گزینش</th><th>قرار رسمی</th>
                </tr>
              </thead>
              <tbody>
                {d.applicants.map((a) => (
                  <tr key={a.id}>
                    <td><b>{a.full_name}</b>{a.national_id ? <div style={{ fontSize: 11, color: 'var(--muted)' }}>{a.national_id}</div> : null}</td>
                    <td>{a.position?.job_title}<div style={{ fontSize: 11, color: 'var(--muted)' }}>{a.position?.position_type_label}</div></td>
                    <td>{a.education || '—'}</td>
                    <td>{faNum(a.experience_years)}</td>
                    <ScoreCells a={a} editable={isTcgEditing} onSaved={load} onErr={setError} />
                    <td><b>{a.total_score != null ? faNum(a.total_score) : '—'}</b></td>
                    {isTcgEditing && (
                      <td>
                        <input type="checkbox" checked={a.selected}
                          onChange={(e) => api.put(`/applicants/${a.id}`, { selected: e.target.checked }).then(load).catch((er) => setError(er.message))} />
                      </td>
                    )}
                    <td><ApplicantBadge status={a.status} label={a.status_label} /></td>
                    <td>{a.security_check ? <span className={`badge ${a.security_check.result === 'CLEARED' ? 'b-green' : 'b-red'}`}>{a.security_check.result === 'CLEARED' ? 'تایید' : 'عدم تایید'}</span> : '—'}</td>
                    <td>{a.selection_check ? <span className={`badge ${a.selection_check.result === 'CLEARED' ? 'b-green' : 'b-red'}`}>{a.selection_check.result === 'CLEARED' ? 'تایید' : 'عدم تایید'}</span> : '—'}</td>
                    <td>{a.hiring ? <span style={{ fontSize: 12 }}>{a.hiring.order_no}{a.hiring.start_date ? ` | ${a.hiring.start_date}` : ''}</span> : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {error && <ErrMsg text={error} />}
        </Panel>
      )}

      {/* --- جلسات کمیته --- */}
      {(d.committee_sessions || []).length > 0 && (
        <Panel title="جلسات کمیته جذب" icon="🏛️">
          {d.committee_sessions.map((s) => (
            <div key={s.id} className="meta-grid" style={{ marginBottom: 10 }}>
              <Meta k="مرحله" v={s.stage === 1 ? '۱ — بررسی درخواست' : '۲ — صلاحیت حرفه‌ای'} />
              <Meta k="تاریخ جلسه" v={s.meeting_date || '—'} />
              <Meta k="نماینده ستاد" v={`${s.hq_representative_name || '—'}${s.hq_representative_present ? ' (حاضر)' : ''}`} />
              <Meta k="تصمیم" v={s.decision === 'APPROVED' ? 'تایید' : 'رد'} />
              {s.minutes_no && <Meta k="صورتجلسه" v={s.minutes_no} />}
              <Meta k="سقف کنترل‌شده" v={`${faNum(s.requested_sum)} / ${faNum(s.cap_max)} نفر`} />
              {s.delay_reason && <Meta k="دلیل تأخیر" v={s.delay_reason} />}
              {s.comment && <Meta k="ملاحظات" v={s.comment} />}
            </div>
          ))}
        </Panel>
      )}

      {/* --- تاریخچه --- */}
      <Panel title="تاریخچه گردش کار (گام‌های بخشنامه)" icon="🕓">
        <Timeline logs={d.logs} />
      </Panel>
    </>
  )
}

function ScoreCells({ a, editable, onSaved, onErr }) {
  const keys = ['written', 'iq', 'personality', 'interview']
  function save(k, val) {
    api.put(`/applicants/${a.id}`, { [k]: val === '' ? null : Number(val) }).then(onSaved).catch((e) => onErr(e.message))
  }
  return (
    <>
      {keys.map((k) => (
        <td key={k}>
          {editable ? (
            <input
              className="score-input" type="number" min="0" max="20" step="0.5"
              defaultValue={a[k] ?? ''}
              onBlur={(e) => {
                const v = e.target.value
                if (v !== '' && String(a[k] ?? '') !== v) save(k, v)
              }}
            />
          ) : (a[k] != null ? faNum(a[k]) : '—')}
        </td>
      ))}
    </>
  )
}
