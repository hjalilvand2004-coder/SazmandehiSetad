// Role-specific action panels — one panel per workflow step of the circular.
import React, { useState } from 'react'
import { api } from './api.js'
import { Panel, Field, OkMsg, ErrMsg, ApplicantBadge } from './components.jsx'
import { faNum } from './jalali.js'

function useAction(request, url, onDone) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [okMsg, setOkMsg] = useState('')
  async function run(body) {
    setBusy(true)
    setError('')
    setOkMsg('')
    try {
      const d = await api.post(`/requests/${request.id}${url}`, body || {})
      setOkMsg('با موفقیت ثبت شد')
      onDone && onDone(d)
      return d
    } catch (e) {
      setError(e.message)
      return null
    } finally {
      setBusy(false)
    }
  }
  return { run, busy, error, okMsg, setError }
}

/* ---------- گام ۱: ارسال مکاتبه به گروه ---------- */
export function SubmitPanel({ request, onDone }) {
  const { run, busy, error, okMsg } = useAction(request, '/submit', onDone)
  return (
    <Panel title="گام ۱ — ارسال مکاتبه به گروه (کمیته جذب)" icon="📨"
      note="پس از ارسال، مهلت تعیین تکلیف هلدینگ (حداکثر یک هفته) آغاز می‌شود.">
      <ErrMsg text={error} /><OkMsg text={okMsg} />
      <button className="btn" disabled={busy} onClick={() => run()}>ارسال برای کمیته جذب گروه</button>
    </Panel>
  )
}

/* ---------- گام ۲: کمیته جذب مرحله ۱ ---------- */
export function CommitteeReviewPanel({ request, onDone }) {
  const [form, setForm] = useState({
    meeting_date: '', hq_representative_name: '', hq_representative_present: false,
    counts_match_confirmed: true, mismatch_justification: '', decision: 'APPROVED', comment: '', delay_reason: '',
  })
  const { run, busy, error, okMsg } = useAction(request, '/committee-review', onDone)
  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }))
  const overCap = !request.within_cap
  return (
    <Panel title="گام ۲ — برگزاری کمیته جذب و بررسی درخواست" icon="🧾"
      note="برگزاری کمیته باید با حضور نماینده ستاد صورت گیرد؛ سقف جایگزینی حداکثر ۷۰٪ ساختار مصوب کنترل می‌شود.">
      <div className="meta-grid" style={{ marginBottom: 14 }}>
        <div className="meta-item"><div className="k">جمع ظرفیت درخواستی</div><div className="v">{faNum(request.requested_sum)} نفر</div></div>
        <div className="meta-item"><div className="k">سقف مجاز (۷۰٪ ساختار {faNum(request.structure_size)} نفر)</div><div className="v">{faNum(request.cap_max)} نفر</div></div>
        <div className="meta-item"><div className="k">نفرات قطع همکاری</div><div className="v">{faNum(request.separations_count)} نفر</div></div>
      </div>
      {overCap && <div className="msg-err">سقف جایگزینی نقض شده است: درخواست {faNum(request.requested_sum)} نفر، بیش از حداکثر {faNum(request.cap_max)} نفر مجاز. تایید این درخواست توسط سامانه ممنوع است.</div>}
      <div className="grid cols-2">
        <Field label="تاریخ جلسه (شمسی)"><input type="text" value={form.meeting_date} onChange={(e) => set('meeting_date', e.target.value)} placeholder="مثلاً ۱۴۰۵/۱۰/۰۵" /></Field>
        <Field label="نام نماینده ستاد حاضر در جلسه"><input type="text" value={form.hq_representative_name} onChange={(e) => set('hq_representative_name', e.target.value)} /></Field>
      </div>
      <label className="checkbox-row">
        <input type="checkbox" checked={form.hq_representative_present} onChange={(e) => set('hq_representative_present', e.target.checked)} />
        نماینده ستاد در جلسه حضور داشته است (الزام بخشنامه)
      </label>
      <label className="checkbox-row">
        <input type="checkbox" checked={form.counts_match_confirmed} onChange={(e) => set('counts_match_confirmed', e.target.checked)} />
        تعداد درخواست‌های جذب با تعداد نفرات قطع همکاری‌شده در واحد مربوطه تطبیق دارد (گام ۱-۲)
      </label>
      {!form.counts_match_confirmed && (
        <Field label="علت عدم تطبیق تعداد (الزامی)">
          <textarea value={form.mismatch_justification} onChange={(e) => set('mismatch_justification', e.target.value)} />
        </Field>
      )}
      <div className="grid cols-2">
        <Field label="تصمیم کمیته">
          <select value={form.decision} onChange={(e) => set('decision', e.target.value)}>
            <option value="APPROVED">تایید و ارجاع به منابع انسانی ستاد</option>
            <option value="REJECTED">رد درخواست</option>
          </select>
        </Field>
        <Field label="شرح نظر کارشناسی / دلایل"><textarea value={form.comment} onChange={(e) => set('comment', e.target.value)} /></Field>
      </div>
      <Field label="دلیل تأخیر (فقط اگر از مهلت یک‌هفته‌ای گذشته باشد)"><input type="text" value={form.delay_reason} onChange={(e) => set('delay_reason', e.target.value)} /></Field>
      <ErrMsg text={error} /><OkMsg text={okMsg} />
      <button className="btn" disabled={busy || overCap} onClick={() => run(form)}>ثبت نتیجه کمیته جذب</button>
    </Panel>
  )
}

/* ---------- گام ۳: صدور مجوز جذب ---------- */
export function PermitPanel({ request, onDone }) {
  const [permitNo, setPermitNo] = useState('')
  const [issueDate, setIssueDate] = useState('')
  const [comment, setComment] = useState('')
  const [counts, setCounts] = useState({})
  const [rejComment, setRejComment] = useState('')
  const a = useAction(request, '/permit', onDone)
  const rej = useAction(request, '/hq-reject', onDone)
  return (
    <Panel title="گام ۳ — بررسی درخواست هلدینگ و صدور مجوز جذب" icon="🔑"
      note="بررسی و تطبیق صحت جایگزینی (ورود و خروج نیروها) با سامانه‌های نرم‌افزاری منابع انسانی؛ سپس صدور مجوز.">
      <div className="tbl-wrap">
        <table className="tbl">
          <thead><tr><th>شغل</th><th>نوع</th><th>درخواست شرکت</th><th>ظرفیت مورد تایید</th></tr></thead>
          <tbody>
            {request.positions.map((p) => (
              <tr key={p.id}>
                <td>{p.job_title}</td>
                <td>{p.position_type_label}</td>
                <td>{faNum(p.count)}</td>
                <td>
                  <input className="score-input" type="number" min="0" max={p.count}
                    value={counts[p.id] ?? p.count}
                    onChange={(e) => setCounts((c) => ({ ...c, [p.id]: Number(e.target.value) }))} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="grid cols-3" style={{ marginTop: 12 }}>
        <Field label="شماره مجوز جذب"><input type="text" value={permitNo} onChange={(e) => setPermitNo(e.target.value)} placeholder="PRM-1405-..." /></Field>
        <Field label="تاریخ صدور (شمسی)"><input type="text" value={issueDate} onChange={(e) => setIssueDate(e.target.value)} /></Field>
        <Field label="ملاحظات"><input type="text" value={comment} onChange={(e) => setComment(e.target.value)} /></Field>
      </div>
      <ErrMsg text={a.error} /><OkMsg text={a.okMsg} />
      <button className="btn green" disabled={a.busy || !permitNo}
        onClick={() => a.run({ permit_no: permitNo, issue_date: issueDate, comment, items: request.positions.map((p) => ({ position_item_id: p.id, approved_count: counts[p.id] ?? p.count })) })}>
        صدور مجوز جذب
      </button>
      <hr style={{ border: 'none', borderTop: '1px dashed var(--line)', margin: '16px 0' }} />
      <Field label="رد درخواست — شرح دلیل"><input type="text" value={rejComment} onChange={(e) => setRejComment(e.target.value)} /></Field>
      <ErrMsg text={rej.error} /><OkMsg text={rej.okMsg} />
      <button className="btn danger" disabled={rej.busy} onClick={() => rej.run({ comment: rejComment })}>عدم صدور مجوز (رد)</button>
    </Panel>
  )
}

/* ---------- گام ۴: ارسال به TCG ---------- */
export function StartTcgPanel({ request, onDone }) {
  const [contractNo, setContractNo] = useState('')
  const { run, busy, error, okMsg } = useAction(request, '/tcg/start', onDone)
  return (
    <Panel title="گام ۴ — ارایه اطلاعات متقاضیان به TCG و انعقاد قرارداد" icon="🤝"
      note={`مجوز جذب شماره ${request.permit?.permit_no || '—'} صادر شده است؛ انعقاد قرارداد با گروه مشاوران تدبیر (TCG) جهت انجام گام‌های کارمندیابی.`}>
      <Field label="شماره قرارداد با TCG"><input type="text" value={contractNo} onChange={(e) => setContractNo(e.target.value)} placeholder="CT-1405-..." /></Field>
      <ErrMsg text={error} /><OkMsg text={okMsg} />
      <button className="btn" disabled={busy || !contractNo} onClick={() => run({ contract_no: contractNo })}>ثبت قرارداد و آغاز کارمندیابی</button>
    </Panel>
  )
}

/* ---------- گام ۵: فراخوان و ثبت متقاضیان ---------- */
const EMPTY_APP = { full_name: '', national_id: '', phone: '', education: '', field: '', experience_years: 0, position_item_id: '' }

export function TcgPanel({ request, onDone }) {
  const [call, setCall] = useState({ call_type: 'LIMITED', call_date: '', call_channels: '' })
  const [newApps, setNewApps] = useState([{ ...EMPTY_APP }])
  const callAct = useAction(request, '/tcg/call', onDone)
  const addAct = useAction(request, `/applicants`, onDone)
  const resAct = useAction(request, '/tcg/submit-results', onDone)
  const set = (k, v) => setCall((c) => ({ ...c, [k]: v }))

  function setNewApp(i, key, val) {
    setNewApps((xs) => xs.map((x, idx) => (idx === i ? { ...x, [key]: val } : x)))
  }

  async function saveApps() {
    const payload = newApps
      .filter((x) => x.full_name && x.position_item_id)
      .map((x) => ({ ...x, position_item_id: Number(x.position_item_id), experience_years: Number(x.experience_years) }))
    if (!payload.length) {
      addAct.setError('حداقل یک متقاضی با نام و شغل هدف باید کامل شود')
      return
    }
    const d = await addAct.run(payload)
    if (d) setNewApps([{ ...EMPTY_APP }])
  }

  return (
    <>
      {!request.tcg?.call_type && (
        <Panel title="گام ۵-۲ — اجرای فراخوان (محدود / نامحدود)" icon="📣"
          note={`مجوز جذب ${request.permit?.permit_no} مبنای فراخوان است؛ فراخوان بدون مجوز ممنوع می‌باشد.`}>
          <div className="grid cols-3">
            <Field label="نوع فراخوان">
              <select value={call.call_type} onChange={(e) => set('call_type', e.target.value)}>
                <option value="LIMITED">محدود</option>
                <option value="UNLIMITED">نامحدود</option>
              </select>
            </Field>
            <Field label="تاریخ فراخوان (شمسی)"><input type="text" value={call.call_date} onChange={(e) => set('call_date', e.target.value)} /></Field>
            <Field label="کانال‌های انتشار"><input type="text" value={call.call_channels} onChange={(e) => set('call_channels', e.target.value)} placeholder="سامانه، روزنامه، ..." /></Field>
          </div>
          <ErrMsg text={callAct.error} /><OkMsg text={callAct.okMsg} />
          <button className="btn" disabled={callAct.busy} onClick={() => callAct.run(call)}>ثبت فراخوان</button>
        </Panel>
      )}

      <Panel title="گام ۵-۱ — شناسایی و ثبت لیست متقاضیان" icon="👥"
        note="بر اساس شرایط احراز (سن، تحصیلات، سوابق و...) و تصمیمات کمیته جذب.">
        <div className="tbl-wrap">
          <table className="tbl">
            <thead><tr><th>نام و نام خانوادگی</th><th>کد ملی</th><th>مدرک</th><th>رشته</th><th>سابقه (سال)</th><th>شغل هدف</th></tr></thead>
            <tbody>
              {newApps.map((x, i) => (
                <tr key={i}>
                  <td><input type="text" value={x.full_name} onChange={(e) => setNewApp(i, 'full_name', e.target.value)} /></td>
                  <td><input type="text" value={x.national_id} onChange={(e) => setNewApp(i, 'national_id', e.target.value)} /></td>
                  <td><input type="text" value={x.education} onChange={(e) => setNewApp(i, 'education', e.target.value)} /></td>
                  <td><input type="text" value={x.field} onChange={(e) => setNewApp(i, 'field', e.target.value)} /></td>
                  <td><input className="score-input" type="number" min="0" value={x.experience_years} onChange={(e) => setNewApp(i, 'experience_years', e.target.value)} /></td>
                  <td>
                    <select value={x.position_item_id} onChange={(e) => setNewApp(i, 'position_item_id', e.target.value)}>
                      <option value="">— انتخاب شغل —</option>
                      {request.positions.map((p) => <option key={p.id} value={p.id}>{p.job_title} ({p.position_type_label})</option>)}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div style={{ marginTop: 10 }} className="row-actions">
          <button type="button" className="btn secondary sm" onClick={() => setNewApps((xs) => [...xs, { ...EMPTY_APP }])}>+ ردیف جدید</button>
          <button className="btn sm" disabled={addAct.busy} onClick={saveApps}>ثبت متقاضیان</button>
        </div>
        <ErrMsg text={addAct.error} /><OkMsg text={addAct.okMsg} />
      </Panel>

      <Panel title="اعلام نتایج نفرات برتر به شرکت" icon="🏁"
        note="پیش از اعلام نتایج، نمرات آزمون‌ها را در جدول متقاضیان ثبت کرده و نفرات برتر را تیک بزنید. برای مشاغل کارگری با معرفی حداقل ۳ برابر ظرفیت، تست شخصیت همه معرفی‌شدگان الزامی است.">
        <ErrMsg text={resAct.error} /><OkMsg text={resAct.okMsg} />
        <button className="btn green" disabled={resAct.busy} onClick={() => resAct.run()}>اعلام نتایج و انتخاب نفرات برتر</button>
      </Panel>
    </>
  )
}

/* ---------- گام ۶: کمیته مرحله ۲ ---------- */
export function FinalCommitteePanel({ request, onDone }) {
  const selected = request.applicants.filter((a) => a.status === 'SELECTED')
  const [form, setForm] = useState({ meeting_date: '', hq_representative_name: '', hq_representative_present: false, comment: '' })
  const [approved, setApproved] = useState(() => new Set(selected.map((a) => a.id)))
  const { run, busy, error, okMsg } = useAction(request, '/final-committee', onDone)
  function toggle(id) {
    setApproved((s) => {
      const n = new Set(s)
      n.has(id) ? n.delete(id) : n.add(id)
      return n
    })
  }
  return (
    <Panel title="گام ۶ — کمیته جذب بررسی صلاحیت حرفه‌ای" icon="🏛️"
      note="تطبیق نهایی اطلاعات قبول‌شدگان با شرایط احراز و اخذ تصمیم نهایی جهت معرفی به حراست و گزینش؛ صورتجلسه به‌صورت سیستمی صادر می‌شود.">
      <div className="grid cols-2">
        <Field label="تاریخ جلسه (شمسی)"><input type="text" value={form.meeting_date} onChange={(e) => setForm((f) => ({ ...f, meeting_date: e.target.value }))} /></Field>
        <Field label="نام نماینده ستاد"><input type="text" value={form.hq_representative_name} onChange={(e) => setForm((f) => ({ ...f, hq_representative_name: e.target.value }))} /></Field>
      </div>
      <label className="checkbox-row">
        <input type="checkbox" checked={form.hq_representative_present} onChange={(e) => setForm((f) => ({ ...f, hq_representative_present: e.target.checked }))} />
        نماینده ستاد در جلسه حضور داشته است (الزام بخشنامه)
      </label>
      <Field label="انتخاب نفرات برتر واجد صلاحیت">
        <div className="tbl-wrap">
          <table className="tbl">
            <thead><tr><th>تایید</th><th>نام</th><th>شغل</th><th>مجموع نمره</th><th>وضعیت</th></tr></thead>
            <tbody>
              {selected.map((a) => (
                <tr key={a.id}>
                  <td><input type="checkbox" checked={approved.has(a.id)} onChange={() => toggle(a.id)} /></td>
                  <td><b>{a.full_name}</b></td>
                  <td>{a.position?.job_title}</td>
                  <td>{a.total_score != null ? faNum(a.total_score) : '—'}</td>
                  <td><ApplicantBadge status={a.status} label={a.status_label} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Field>
      <Field label="شرح نظر کمیته"><textarea value={form.comment} onChange={(e) => setForm((f) => ({ ...f, comment: e.target.value }))} /></Field>
      <ErrMsg text={error} /><OkMsg text={okMsg} />
      <button className="btn" disabled={busy || approved.size === 0}
        onClick={() => run({ ...form, approved_ids: [...approved] })}>
        تایید نهایی و صدور صورتجلسه ({faNum(approved.size)} نفر)
      </button>
    </Panel>
  )
}

/* ---------- گام ۷: معرفی به حراست ---------- */
export function IntroducePanel({ request, onDone }) {
  const { run, busy, error, okMsg } = useAction(request, '/introduce-security', onDone)
  return (
    <Panel title="گام ۷ — معرفی نفرات تایید شده به حراست و گزینش" icon="🛡️"
      note="دریافت صورتجلسه کمیته جذب هلدینگ (مورد تایید نماینده ستاد) و ارسال مکاتبه جهت اخذ تاییدیه صلاحیت.">
      <ErrMsg text={error} /><OkMsg text={okMsg} />
      <button className="btn" disabled={busy} onClick={() => run()}>ارسال مکاتبه به حراست و گزینش</button>
    </Panel>
  )
}

/* ---------- گام ۸ و ۹: سنجش صلاحیت ---------- */
export function CheckPanel({ request, kind, onDone }) {
  const isSec = kind === 'security'
  const pending = request.applicants.filter((a) => a.status === (isSec ? 'COMMITTEE_APPROVED' : 'SECURITY_CLEARED'))
  const [results, setResults] = useState({})
  const [comments, setComments] = useState({})
  const [error, setError] = useState('')
  const [okMsg, setOkMsg] = useState('')

  async function submitOne(id) {
    const r = results[id] || 'CLEARED'
    setError(''); setOkMsg('')
    try {
      await api.post(`/applicants/${id}/${isSec ? 'security' : 'selection'}-check`, {
        result: r, comment: comments[id] || '',
      })
      setOkMsg('نتیجه ثبت شد')
      onDone()
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <Panel
      title={isSec ? 'گام ۸ — سنجش صلاحیت حراستی' : 'گام ۹ — سنجش صلاحیت گزینشی'}
      icon={isSec ? '🛡️' : '🔍'}
      note="انجام فرآیند سنجش صلاحیت بدون وجود لیست تایید شده ممنوع می‌باشد (الزام بخشنامه)."
    >
      {pending.length === 0 ? (
        <div className="empty">موردی برای بررسی وجود ندارد</div>
      ) : (
        <div className="tbl-wrap">
          <table className="tbl">
            <thead><tr><th>نام</th><th>شغل</th><th>نتیجه</th><th>ملاحظات</th><th></th></tr></thead>
            <tbody>
              {pending.map((a) => (
                <tr key={a.id}>
                  <td><b>{a.full_name}</b></td>
                  <td>{a.position?.job_title}</td>
                  <td>
                    <select value={results[a.id] || 'CLEARED'} onChange={(e) => setResults((r) => ({ ...r, [a.id]: e.target.value }))}>
                      <option value="CLEARED">تایید صلاحیت</option>
                      <option value="REJECTED">عدم تایید</option>
                    </select>
                  </td>
                  <td><input type="text" value={comments[a.id] || ''} onChange={(e) => setComments((c) => ({ ...c, [a.id]: e.target.value }))} /></td>
                  <td><button className="btn sm" onClick={() => submitOne(a.id)}>ثبت</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <ErrMsg text={error} /><OkMsg text={okMsg} />
    </Panel>
  )
}

/* ---------- گام ۱۰: ارسال مستندات ---------- */
export function SendDocsPanel({ request, onDone }) {
  const { run, busy, error, okMsg } = useAction(request, '/send-docs', onDone)
  const permitOk = !!request.permit
  const minutesOk = (request.committee_sessions || []).some((s) => s.stage === 2)
  const secOk = request.applicants.every((a) => a.status !== 'COMMITTEE_APPROVED')
  const ready = request.applicants.filter(
    (a) => (a.position?.position_type === 'EXPERT' && a.status === 'SELECTION_CLEARED')
      || (a.position?.position_type === 'WORKER' && ['SECURITY_CLEARED', 'SELECTION_CLEARED', 'HIRED'].includes(a.status))
  )
  const checklist = [
    { ok: permitOk, t: 'مجوز جذب منابع انسانی ستاد' },
    { ok: minutesOk, t: 'صورتجلسه کمیته جذب هلدینگ (تایید نماینده ستاد)' },
    { ok: secOk, t: 'تاییدیه صلاحیت حراستی همه متقاضیان' },
    { ok: ready.length > 0, t: `مستندات آماده ارسال: ${faNum(ready.length)} نفر` },
  ]
  return (
    <Panel title="گام ۱۰ — تجمیع مستندات و ارسال به منابع انسانی ستاد" icon="📦"
      note="مجوز جذب + صورتجلسه کمیته + تاییدیه حراست (+ گزینش برای مشاغل کارشناسی) به‌صورت مکاتبه ارسال می‌شود.">
      <ul style={{ paddingInlineStart: 20, margin: '6px 0 14px' }}>
        {checklist.map((c, i) => (
          <li key={i} style={{ color: c.ok ? 'var(--success)' : 'var(--danger)' }}>{c.ok ? '✅' : '❌'} {c.t}</li>
        ))}
      </ul>
      <ErrMsg text={error} /><OkMsg text={okMsg} />
      <button className="btn" disabled={busy} onClick={() => run()}>ارسال مکاتبه مستندات</button>
    </Panel>
  )
}

/* ---------- گام ۱۱: ثبت نهایی و قرار رسمی ---------- */
export function FinalizePanel({ request, onDone }) {
  const hireable = request.applicants.filter(
    (a) => (a.position?.position_type === 'EXPERT' && a.status === 'SELECTION_CLEARED')
      || (a.position?.position_type === 'WORKER' && a.status === 'SECURITY_CLEARED')
  )
  const [rows, setRows] = useState({})
  const { run, busy, error, okMsg } = useAction(request, '/finalize', onDone)
  function setRow(id, k, v) {
    setRows((r) => ({ ...r, [id]: { ...(r[id] || {}), [k]: v } }))
  }
  const hires = hireable
    .filter((a) => rows[a.id]?.order_no)
    .map((a) => ({ applicant_id: a.id, order_no: rows[a.id].order_no, start_date: rows[a.id].start_date || '', note: rows[a.id].note || '' }))
  return (
    <Panel title="گام ۱۱ — بررسی نهایی، ثبت در سامانه و صدور قرار رسمی" icon="🖋️"
      note="بررسی و تطبیق نهایی تمامی مستندات و مشخصات فرد قبول‌شده با صورتجلسه کمیته جذب؛ سپس ثبت نهایی و صدور مجوز آغاز به کار (قرار رسمی). برای مشاغل کارگری، بکارگیری همزمان با گزینش مجاز است.">
      {hireable.length === 0 ? (
        <div className="empty">متقاضی واجد شرایطی برای ثبت نهایی وجود ندارد</div>
      ) : (
        <div className="tbl-wrap">
          <table className="tbl">
            <thead><tr><th>نام</th><th>شغل</th><th>نوع</th><th>وضعیت</th><th>شماره قرار رسمی</th><th>تاریخ آغاز به کار (شمسی)</th></tr></thead>
            <tbody>
              {hireable.map((a) => (
                <tr key={a.id}>
                  <td><b>{a.full_name}</b></td>
                  <td>{a.position?.job_title}</td>
                  <td>{a.position?.position_type_label}</td>
                  <td><ApplicantBadge status={a.status} label={a.status_label} /></td>
                  <td><input type="text" value={rows[a.id]?.order_no || ''} onChange={(e) => setRow(a.id, 'order_no', e.target.value)} placeholder="GH-1405-..." /></td>
                  <td><input type="text" value={rows[a.id]?.start_date || ''} onChange={(e) => setRow(a.id, 'start_date', e.target.value)} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <ErrMsg text={error} /><OkMsg text={okMsg} />
      <button className="btn green" disabled={busy || hires.length === 0} onClick={() => run({ hires })}>
        ثبت نهایی و صدور قرار رسمی ({faNum(hires.length)} نفر)
      </button>
    </Panel>
  )
}

/* ---------- بستن درخواست ---------- */
export function ClosePanel({ request, onDone }) {
  const [comment, setComment] = useState('')
  const { run, busy, error, okMsg } = useAction(request, `/close?comment=${encodeURIComponent(comment)}`, onDone)
  return (
    <Panel title="بستن درخواست بدون نتیجه" icon="⛔"
      note="وقتی همه متقاضیان در مراحل حراست/گزینش رد شده‌اند، شرکت می‌تواند درخواست را ببندد.">
      <Field label="شرح دلیل"><input type="text" value={comment} onChange={(e) => setComment(e.target.value)} /></Field>
      <ErrMsg text={error} /><OkMsg text={okMsg} />
      <button className="btn danger" disabled={busy} onClick={() => run()}>بستن درخواست</button>
    </Panel>
  )
}
