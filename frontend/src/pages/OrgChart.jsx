// ساختار و تشکیلات — نمودار سازمانی گرافیکی با مودال‌های شکیل برای ویرایش/حذف/زیرمجموعه/پست سازمانی
import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { Panel, ErrMsg, OkMsg, Field, Modal, ConfirmModal } from '../components.jsx'
import { faNum } from '../jalali.js'

const UNIT_TYPES = [
  { v: 'COMPANY', l: 'شرکت' },
  { v: 'DEPUTY', l: 'معاونت' },
  { v: 'DEPARTMENT', l: 'اداره / مدیریت' },
  { v: 'UNIT', l: 'واحد / گروه کاری' },
  { v: 'OFFICE', l: 'دفتر / ایستگاه' },
]
const EMPTY_POS = { title: '', job_class: '', position_type: 'EXPERT', count: '', notes: '' }

export default function OrgChart({ user }) {
  const [roots, setRoots] = useState([])
  const [companies, setCompanies] = useState([])
  const [orgFilter, setOrgFilter] = useState('')
  const [canEdit, setCanEdit] = useState(false)
  const [empsVisible, setEmpsVisible] = useState(false)
  const [selected, setSelected] = useState(null)
  const [zoom, setZoom] = useState(1)
  const [error, setError] = useState('')
  const [okMsg, setOkMsg] = useState('')

  // مودال‌ها
  const [modal, setModal] = useState(null)
  // انواع مودال: {type:'unit-new', parentId|null} | {type:'unit-edit', unit} | {type:'unit-del', unit}
  //             {type:'pos-new', unit} | {type:'pos-del', position}

  function loadTree(org = orgFilter) {
    api.get(`/org/tree${org ? `?org_name=${encodeURIComponent(org)}` : ''}`)
      .then((d) => {
        setRoots(d.roots)
        setCanEdit(d.can_edit)
        setEmpsVisible(d.employees_visible)
      })
      .catch((e) => setError(e.message))
  }
  useEffect(() => {
    api.get('/org/companies').then(setCompanies).catch(() => {})
    loadTree('')
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function selectUnit(id) {
    setOkMsg('')
    api.get(`/org/units/${id}`).then(setSelected).catch((e) => setError(e.message))
  }

  function refresh() {
    loadTree()
    if (selected && selected.id) api.get(`/org/units/${selected.id}`).then(setSelected).catch(() => {})
  }

  function act(fn, doneMsg, after) {
    setError('')
    setOkMsg('')
    return fn.then((d) => { setOkMsg(doneMsg || d.message || 'ثبت شد'); refresh(); after?.() })
      .catch((e) => { setError(e.message) })
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h2>🏢 ساختار و تشکیلات سازمانی</h2>
          <div className="sub">
            {empsVisible ? 'روی هر واحد کلیک کنید؛ با آیکن‌های روی گره‌ها زیرمجموعه بسازید، ویرایش یا حذف کنید'
              : 'نمای ساختاری تشکیلات — اطلاعات شخصی نیروها برای نقش شما نمایش داده نمی‌شود'}
          </div>
        </div>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <button className="btn secondary sm" onClick={() => setZoom((z) => Math.max(0.6, z - 0.1))}>➖</button>
          <span style={{ fontSize: 12, color: 'var(--text-3)' }}>{faNum(Math.round(zoom * 100))}٪</span>
          <button className="btn secondary sm" onClick={() => setZoom((z) => Math.min(1.4, z + 0.1))}>➕</button>
          {['COMPANY', 'GROUP', 'HQ_HR', 'ADMIN'].includes(user.role) && (
            <Link className="btn sm" to="/hr">منابع انسانی ←</Link>
          )}
        </div>
      </div>

      <ErrMsg text={error} />
      <OkMsg text={okMsg} />

      <div className="card">
        <div className="org-toolbar">
          {user.role !== 'COMPANY' && (
            <div className="field" style={{ marginBottom: 0, minWidth: 200 }}>
              <label>شرکت</label>
              <select value={orgFilter} onChange={(e) => { setOrgFilter(e.target.value); loadTree(e.target.value) }}>
                <option value="">همه شرکت‌ها</option>
                {companies.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
          )}
          {canEdit && user.role !== 'COMPANY' && (
            <button className="btn sm" style={{ alignSelf: 'flex-end' }} onClick={() => setModal({ type: 'unit-new', parentId: null, parentName: null })}>
              ➕ واحد ریشه جدید
            </button>
          )}
          <span className="access-hint" style={{ marginInlineStart: 'auto' }}>
            {canEdit ? 'امکان تعریف و ویرایش تشکیلات فعال است' : 'دسترسی شما فقط مشاهده‌ای است'}
          </span>
        </div>

        {roots.length === 0 ? (
          <div className="empty">هنوز ساختار تشکیلاتی تعریف نشده است</div>
        ) : (
          <div className="org-scroll">
            <div style={{ transform: `scale(${zoom})`, transformOrigin: 'top center', transition: 'transform .2s' }}>
              <div className="org-tree">
                {roots.map((root) => (
                  <ul key={root.id} style={{ padding: 0 }}>
                    <li style={{ paddingTop: 0 }}>
                      <OrgNode node={root} selectedId={selected?.id} onSelect={selectUnit}
                        canEdit={canEdit} onAction={(m) => setModal(m)} />
                    </li>
                  </ul>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      {selected && selected.id ? (
        <div className="org-detail" style={{ marginTop: 16 }}>
          <UnitDetail unit={selected} canEdit={selected.can_edit} empsVisible={empsVisible}
            openModal={setModal} user={user} />
        </div>
      ) : null}

      {/* ---------- مودال‌ها ---------- */}
      {modal?.type === 'unit-new' && (
        <UnitModal title="تعریف زیرمجموعه سازمانی" icon="🏗️"
          subtitle={modal.parentName ? `ایجاد واحد جدید زیر «${modal.parentName}»` : 'ایجاد ریشه جدید در تشکیلات (شرکت/واحد مستقل)'}
          onClose={() => setModal(null)}
          onSubmit={(form) => act(api.post('/org/units', {
            parent_id: modal.parentId,
            name: form.name, code: form.code, unit_type: form.unit_type,
            authorized_headcount: Number(form.authorized_headcount) || 0,
          }), 'زیرمجموعه سازمانی با موفقیت ایجاد شد').then(() => setModal(null))} />
      )}

      {modal?.type === 'unit-edit' && (
        <UnitModal title="ویرایش واحد سازمانی" icon="✏️"
          subtitle={`${modal.unit.name} — ${modal.unit.unit_type_label}`}
          initial={modal.unit}
          onClose={() => setModal(null)}
          onSubmit={(form) => act(api.patch(`/org/units/${modal.unit.id}`, {
            name: form.name, code: form.code, unit_type: form.unit_type,
            authorized_headcount: Number(form.authorized_headcount) || 0,
          }), 'ویرایش واحد ثبت شد').then(() => setModal(null))} />
      )}

      {modal?.type === 'unit-del' && (
        <ConfirmModal title="حذف واحد سازمانی" icon="🗑️" danger
          message={`واحد «${modal.unit.name}» حذف خواهد شد.\n• حذف فقط زمانی ممکن است که واحد زیرمجموعه، نیروی انسانی یا پست سازمانی نداشته باشد.\n• این عملیات بازگشت‌پذیر نیست.`}
          confirmLabel="حذف واحد" onClose={() => setModal(null)}
          onConfirm={() => act(api.del(`/org/units/${modal.unit.id}`), 'واحد حذف شد').then(() => setSelected(null))} />
      )}

      {modal?.type === 'pos-new' && (
        <PositionModal unit={modal.unit} onClose={() => setModal(null)}
          onSubmit={(form) => act(api.post(`/org/units/${modal.unit.id}/positions`, {
            title: form.title, job_class: form.job_class, position_type: form.position_type,
            count: Number(form.count) || 1, notes: form.notes,
          }), 'پست سازمانی مصوب ثبت شد').then(() => setModal(null))} />
      )}

      {modal?.type === 'pos-del' && (
        <ConfirmModal title="حذف پست سازمانی" icon="🗑️" danger
          message={`پست «${modal.position.title}» با ${faNum(modal.position.count)} شغل حذف خواهد شد.\nاگر به این پست نیروی انسانی اختصاص یافته باشد، حذف رد می‌شود.`}
          confirmLabel="حذف پست" onClose={() => setModal(null)}
          onConfirm={() => act(api.del(`/org/positions/${modal.position.id}`), 'پست سازمانی حذف شد')} />
      )}
    </>
  )
}

/* ---------- گره نمودار با آیکن‌های اقدام ---------- */
function OrgNode({ node, selectedId, onSelect, canEdit, onAction }) {
  const s = node.stats
  const isCompany = node.unit_type === 'COMPANY'
  const stop = (e, m) => { e.stopPropagation(); e.preventDefault(); onAction(m) }
  return (
    <>
      <div className={`org-node${selectedId === node.id ? ' selected' : ''}${isCompany ? ' root-node' : ''}`}
        onClick={() => onSelect(node.id)} role="button" tabIndex={0}
        onKeyDown={(e) => e.key === 'Enter' && onSelect(node.id)}>
        {canEdit && (
          <div className="org-node-actions">
            <button className="org-act add" title="افزودن زیرمجموعه" aria-label="افزودن زیرمجموعه"
              onClick={(e) => stop(e, { type: 'unit-new', parentId: node.id, parentName: node.name })}>➕</button>
            <button className="org-act edit" title="ویرایش واحد" aria-label="ویرایش واحد"
              onClick={(e) => stop(e, { type: 'unit-edit', unit: node })}>✏️</button>
            <button className="org-act del" title="حذف واحد" aria-label="حذف واحد"
              onClick={(e) => stop(e, { type: 'unit-del', unit: node })}>🗑️</button>
          </div>
        )}
        <div className="o-name">{node.name}</div>
        {node.code ? <div className="o-code">کد: {node.code}</div> : null}
        <div className="o-chips">
          <span className="o-chip">{s.employees_active} / {faNum(s.authorized)} نفر</span>
          {s.vacancy > 0 ? <span className="o-chip warn">کمبود {faNum(s.vacancy)}</span> : <span className="o-chip ok">تکمیل ظرفیت</span>}
          {node.positions?.length ? <span className="o-chip">{faNum(node.positions.length)} عنوان شغلی</span> : null}
        </div>
      </div>
      {node.children?.length ? (
        <ul>
          {node.children.map((c) => (
            <li key={c.id}><OrgNode node={c} selectedId={selectedId} onSelect={onSelect} canEdit={canEdit} onAction={onAction} /></li>
          ))}
        </ul>
      ) : null}
    </>
  )
}

/* ---------- جزئیات واحد ---------- */
function UnitDetail({ unit, canEdit, empsVisible, openModal, user }) {
  const s = unit.stats
  return (
    <Panel title={`جزئیات واحد: ${unit.name}`} icon="🗂️">
      <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 10, alignItems: 'center' }}>
        <div className="meta-grid" style={{ flex: 1 }}>
          <div className="meta-item"><div className="k">نوع واحد</div><div className="v">{unit.unit_type_label}</div></div>
          <div className="meta-item"><div className="k">کد واحد</div><div className="v">{unit.code || '—'}</div></div>
          <div className="meta-item"><div className="k">ظرفیت مصوب</div><div className="v">{faNum(s.authorized)} نفر</div></div>
          <div className="meta-item"><div className="k">شاغل فعال</div><div className="v">{faNum(s.employees_active)} نفر</div></div>
          <div className="meta-item"><div className="k">کمبود نیرو</div><div className="v" style={{ color: s.vacancy ? 'var(--warning)' : 'var(--success)' }}>{faNum(s.vacancy)} نفر</div></div>
          <div className="meta-item"><div className="k">نرخ پرشدن</div><div className="v">{faNum(s.fill_pct)}٪</div></div>
        </div>
        {canEdit && (
          <div style={{ display: 'grid', gap: 8 }}>
            <button className="btn" onClick={() => openModal({ type: 'pos-new', unit })}>📌 افزودن پست سازمانی</button>
            <button className="btn secondary" onClick={() => openModal({ type: 'unit-new', parentId: unit.id, parentName: unit.name })}>🏗️ افزودن زیرمجموعه</button>
            {s.vacancy > 0 && <Link className="btn green" to="/requests/new">ثبت درخواست جذب برای این کمبود ↩</Link>}
          </div>
        )}
      </div>

      <hr className="hr-line" />
      <h4 style={{ margin: '0 0 10px' }}>📌 پست‌های سازمانی مصوب</h4>
      {unit.positions.length === 0 ? <div className="empty">پست سازمانی ثبت نشده است</div> : (
        <table className="mini-table">
          <thead><tr><th>عنوان پست</th><th>طبقه شغلی</th><th>نوع</th><th>تعداد پست</th>{canEdit ? <th></th> : null}</tr></thead>
          <tbody>
            {unit.positions.map((p) => (
              <tr key={p.id}>
                <td><b>{p.title}</b></td><td>{p.job_class || '—'}</td>
                <td><span className={`badge ${p.position_type === 'EXPERT' ? 'b-indigo' : 'b-slate'}`}>{p.position_type === 'EXPERT' ? 'کارشناسی' : 'کارگری'}</span></td>
                <td>{faNum(p.count)}</td>
                {canEdit ? (
                  <td><button className="org-act del" title="حذف پست" style={{ opacity: 1 }}
                    onClick={() => openModal({ type: 'pos-del', position: p })}>🗑️</button></td>
                ) : null}
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {empsVisible ? (
        <>
          <hr className="hr-line" />
          <h4 style={{ margin: '0 0 10px' }}>👥 نیروی انسانی این واحد ({faNum(unit.employees?.length || 0)})</h4>
          {!unit.employees?.length ? <div className="empty">نیرویی در این واحد ثبت نشده است</div> : (
            <table className="mini-table">
              <thead><tr><th>نام و نام خانوادگی</th><th>کد پرسنلی</th><th>سمت / پست</th><th>نوع استخدام</th><th>وضعیت</th></tr></thead>
              <tbody>
                {unit.employees.map((e) => (
                  <tr key={e.id}>
                    <td><b>{e.full_name}</b></td>
                    <td>{e.personnel_code}</td>
                    <td>{e.position_title || e.job_title || '—'}</td>
                    <td>{e.employment_type_label}</td>
                    <td><span className={`badge ${e.status === 'ACTIVE' ? 'b-green' : e.status === 'LEAVE' ? 'b-amber' : 'b-red'}`}>{e.status_label}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          {['COMPANY', 'GROUP', 'HQ_HR', 'ADMIN'].includes(user.role) && (
            <div className="access-hint">ثبت و ویرایش کامل نیروها از صفحه <Link to="/hr">منابع انسانی</Link> انجام می‌شود.</div>
          )}
        </>
      ) : null}
    </Panel>
  )
}

/* ---------- مودال واحد (ایجاد/ویرایش) ---------- */
function UnitModal({ title, icon, subtitle, initial, onClose, onSubmit }) {
  const [form, setForm] = useState({
    name: initial?.name || '', code: initial?.code || '',
    unit_type: initial?.unit_type || 'DEPARTMENT',
    authorized_headcount: initial?.authorized_headcount ?? '',
  })
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  function submit() {
    if (!form.name.trim()) { setErr('نام واحد الزامی است'); return }
    setBusy(true); setErr('')
    onSubmit(form).finally(() => setBusy(false))
  }
  return (
    <Modal title={title} icon={icon} subtitle={subtitle} onClose={onClose}
      footer={
        <>
          <button className="btn secondary" onClick={onClose}>انصراف</button>
          <button className="btn" onClick={submit} disabled={busy}>{busy ? <span className="spin" /> : initial ? '💾 ذخیره تغییرات' : '➕ ایجاد واحد'}</button>
        </>
      }>
      <ErrMsg text={err} />
      <div className="grid cols-2">
        <Field label="نام واحد *"><input value={form.name} autoFocus onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="مثلاً اداره پشتیبانی فنی" /></Field>
        <Field label="کد واحد"><input value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="ORG-140" /></Field>
        <Field label="نوع واحد *">
          <select value={form.unit_type} onChange={(e) => setForm({ ...form, unit_type: e.target.value })}>
            {UNIT_TYPES.map((t) => <option key={t.v} value={t.v}>{t.l}</option>)}
          </select>
        </Field>
        <Field label="ظرفیت پست مصوب (نفر)" hint="تعداد پست‌های سازمانی مصوب این واحد — مبنای محاسبه کمبود نیرو">
          <input type="number" min="0" value={form.authorized_headcount} onChange={(e) => setForm({ ...form, authorized_headcount: e.target.value })} placeholder="مثلاً 12" />
        </Field>
      </div>
    </Modal>
  )
}

/* ---------- مودال پست سازمانی ---------- */
function PositionModal({ unit, onClose, onSubmit }) {
  const [form, setForm] = useState({ ...EMPTY_POS })
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  function submit() {
    if (!form.title.trim()) { setErr('عنوان پست سازمانی الزامی است'); return }
    setBusy(true); setErr('')
    onSubmit(form).finally(() => setBusy(false))
  }
  return (
    <Modal title="افزودن پست سازمانی مصوب" icon="📌" wide
      subtitle={`واحد: ${unit.name} — ظرفیت فعلی: ${faNum(unit.stats.authorized)} نفر`}
      onClose={onClose}
      footer={
        <>
          <button className="btn secondary" onClick={onClose}>انصراف</button>
          <button className="btn" onClick={submit} disabled={busy}>{busy ? <span className="spin" /> : '📌 ثبت پست سازمانی'}</button>
        </>
      }>
      <ErrMsg text={err} />
      <div className="grid cols-2">
        <Field label="عنوان پست سازمانی *"><input value={form.title} autoFocus onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="مثلاً کارشناس برق قدرت" /></Field>
        <Field label="کد طبقه‌بندی شغلی" hint="بر اساس طبقه‌بندی مشاغل شرکت"><input value={form.job_class} onChange={(e) => setForm({ ...form, job_class: e.target.value })} placeholder="EX-ELC-204" /></Field>
        <Field label="نوع شغل *">
          <select value={form.position_type} onChange={(e) => setForm({ ...form, position_type: e.target.value })}>
            <option value="EXPERT">کارشناسی و بالاتر</option>
            <option value="WORKER">کارگری</option>
          </select>
        </Field>
        <Field label="تعداد پست *" hint="تعداد شغل مصوب در این عنوان"><input type="number" min="1" value={form.count} onChange={(e) => setForm({ ...form, count: e.target.value })} placeholder="مثلاً 2" /></Field>
      </div>
      <Field label="ملاحظات"><textarea value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} placeholder="شرایط احراز، مدارک یا توضیحات تکمیلی..." /></Field>
    </Modal>
  )
}
