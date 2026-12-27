// ساختار و تشکیلات — نمودار سازمانی گرافیکی با امکان تعریف زیرمجموعه و پست‌های سازمانی
import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { Panel, ErrMsg, OkMsg } from '../components.jsx'
import { faNum } from '../jalali.js'

const UNIT_TYPES = [
  { v: 'COMPANY', l: 'شرکت' },
  { v: 'DEPUTY', l: 'معاونت' },
  { v: 'DEPARTMENT', l: 'اداره / مدیریت' },
  { v: 'UNIT', l: 'واحد / گروه کاری' },
  { v: 'OFFICE', l: 'دفتر / ایستگاه' },
]
const EMPTY_UNIT = { name: '', code: '', unit_type: 'DEPARTMENT', authorized_headcount: '' }
const EMPTY_POS = { title: '', job_class: '', position_type: 'EXPERT', count: '' }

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
  const [unitForm, setUnitForm] = useState(EMPTY_UNIT)
  const [posForm, setPosForm] = useState(EMPTY_POS)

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
    if (selected) api.get(`/org/units/${selected.id}`).then(setSelected).catch(() => {})
  }

  function act(fn, doneMsg) {
    setError('')
    setOkMsg('')
    fn.then((d) => { setOkMsg(doneMsg || d.message || 'ثبت شد'); refresh() })
      .catch((e) => setError(e.message))
  }

  function addSubUnit(parentId) {
    if (!unitForm.name.trim()) { setError('نام واحد الزامی است'); return }
    act(api.post('/org/units', {
      parent_id: parentId,
      name: unitForm.name, code: unitForm.code,
      unit_type: unitForm.unit_type,
      authorized_headcount: Number(unitForm.authorized_headcount) || 0,
    }), 'زیرمجموعه جدید ایجاد شد').then(() => setUnitForm(EMPTY_UNIT))
  }

  function addPosition() {
    if (!selected || !posForm.title.trim()) { setError('عنوان پست الزامی است'); return }
    act(api.post(`/org/units/${selected.id}/positions`, {
      title: posForm.title, job_class: posForm.job_class,
      position_type: posForm.position_type, count: Number(posForm.count) || 1,
    }), 'پست سازمانی ثبت شد').then(() => setPosForm(EMPTY_POS))
  }

  function saveUnitEdit(payload) {
    act(api.patch(`/org/units/${selected.id}`, payload), 'ویرایش واحد ثبت شد')
  }

  function deleteUnit() {
    act(api.del(`/org/units/${selected.id}`), 'واحد حذف شد').then(() => setSelected(null))
  }

  function deletePosition(pid) {
    act(api.del(`/org/positions/${pid}`), 'پست سازمانی حذف شد')
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h2>🏢 ساختار و تشکیلات سازمانی</h2>
          <div className="sub">
            {empsVisible ? 'روی هر واحد کلیک کنید تا جزئیات، پست‌های سازمانی و نیروی انسانی آن نمایش داده شود'
              : 'نمای ساختاری تشکیلات — اطلاعات شخصی نیروها برای نقش شما نمایش داده نمی‌شود'}
          </div>
        </div>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <button className="btn secondary sm" onClick={() => setZoom((z) => Math.max(0.6, z - 0.1))}>➖</button>
          <span style={{ fontSize: 12, color: 'var(--text-3)' }}>{faNum(Math.round(zoom * 100))}٪</span>
          <button className="btn secondary sm" onClick={() => setZoom((z) => Math.min(1.4, z + 0.1))}>➕</button>
          <Link className="btn sm" to="/hr">مدیریت نیروی انسانی ←</Link>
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
            <button className="btn sm" onClick={() => selectUnit('new-root')} style={{ alignSelf: 'flex-end' }}>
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
                      <OrgNode node={root} selectedId={selected?.id} onSelect={selectUnit} />
                    </li>
                  </ul>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      {selected?.id === 'new-root' && canEdit ? (
        <Panel title="تعریف واحد ریشه (شرکت جدید در تشکیلات)" icon="🏗️">
          <UnitForm form={unitForm} setForm={setUnitForm} onSubmit={() => addSubUnit(null)} submitLabel="ایجاد واحد ریشه" />
        </Panel>
      ) : null}

      {selected && selected.id !== 'new-root' ? <UnitDetail unit={selected} canEdit={selected.can_edit} empsVisible={empsVisible}
        unitForm={unitForm} setUnitForm={setUnitForm} onAddSub={() => addSubUnit(selected.id)}
        posForm={posForm} setPosForm={setPosForm} onAddPos={addPosition}
        onSaveEdit={saveUnitEdit} onDeleteUnit={deleteUnit} onDeletePos={deletePosition} user={user} /> : null}
    </>
  )
}

function OrgNode({ node, selectedId, onSelect }) {
  const s = node.stats
  const isCompany = node.unit_type === 'COMPANY'
  return (
    <>
      <div className={`org-node${selectedId === node.id ? ' selected' : ''}${isCompany ? ' root-node' : ''}`}
        onClick={() => onSelect(node.id)} role="button" tabIndex={0}
        onKeyDown={(e) => e.key === 'Enter' && onSelect(node.id)}>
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
            <li key={c.id}><OrgNode node={c} selectedId={selectedId} onSelect={onSelect} /></li>
          ))}
        </ul>
      ) : null}
    </>
  )
}

function UnitDetail({ unit, canEdit, empsVisible, unitForm, setUnitForm, onAddSub, posForm, setPosForm, onAddPos, onSaveEdit, onDeleteUnit, onDeletePos, user }) {
  const s = unit.stats
  return (
    <div className="org-detail" style={{ marginTop: 16 }}>
      <Panel title={`جزئیات واحد: ${unit.name}`} icon="🗂️">
        <div className="grid-head">
          <div className="meta-grid" style={{ flex: 1 }}>
            <div className="meta-item"><div className="k">نوع واحد</div><div className="v">{unit.unit_type_label}</div></div>
            <div className="meta-item"><div className="k">کد واحد</div><div className="v">{unit.code || '—'}</div></div>
            <div className="meta-item"><div className="k">ظرفیت مصوب</div><div className="v">{faNum(s.authorized)} نفر</div></div>
            <div className="meta-item"><div className="k">شاغل فعال</div><div className="v">{faNum(s.employees_active)} نفر</div></div>
            <div className="meta-item"><div className="k">کمبود نیرو</div><div className="v" style={{ color: s.vacancy ? 'var(--warning)' : 'var(--success)' }}>{faNum(s.vacancy)} نفر</div></div>
            <div className="meta-item"><div className="k">نرخ پرشدن</div><div className="v">{faNum(s.fill_pct)}٪</div></div>
          </div>
          {s.vacancy > 0 && canEdit ? (
            <Link className="btn green" to="/requests/new">ثبت درخواست جذب برای این کمبود ↩</Link>
          ) : null}
        </div>

        <hr className="hr-line" />
        <h4 style={{ margin: '0 0 10px' }}>📌 پست‌های سازمانی مصوب</h4>
        {unit.positions.length === 0 ? <div className="empty">پست سازمانی ثبت نشده است</div> : (
          <table className="mini-table">
            <thead><tr><th>عنوان پست</th><th>طبقه شغلی</th><th>نوع</th><th>تعداد پست</th><th></th></tr></thead>
            <tbody>
              {unit.positions.map((p) => (
                <tr key={p.id}>
                  <td><b>{p.title}</b></td><td>{p.job_class || '—'}</td>
                  <td><span className={`badge ${p.position_type === 'EXPERT' ? 'b-indigo' : 'b-slate'}`}>{p.position_type === 'EXPERT' ? 'کارشناسی' : 'کارگری'}</span></td>
                  <td>{faNum(p.count)}</td>
                  <td>{canEdit ? <button className="btn danger sm" onClick={() => onDeletePos(p.id)}>حذف</button> : null}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {canEdit ? (
          <div className="inline-form" style={{ marginTop: 12 }}>
            <div className="field"><label>عنوان پست جدید</label><input value={posForm.title} onChange={(e) => setPosForm({ ...posForm, title: e.target.value })} placeholder="مثلاً کارشناس برق قدرت" /></div>
            <div className="field"><label>طبقه شغلی</label><input value={posForm.job_class} onChange={(e) => setPosForm({ ...posForm, job_class: e.target.value })} placeholder="EX-ELC-204" /></div>
            <div className="field"><label>نوع</label>
              <select value={posForm.position_type} onChange={(e) => setPosForm({ ...posForm, position_type: e.target.value })}>
                <option value="EXPERT">کارشناسی و بالاتر</option><option value="WORKER">کارگری</option>
              </select>
            </div>
            <div className="field"><label>تعداد</label><input type="number" min="1" value={posForm.count} onChange={(e) => setPosForm({ ...posForm, count: e.target.value })} /></div>
            <button className="btn sm" onClick={onAddPos}>➕ افزودن پست</button>
          </div>
        ) : null}

        {canEdit ? (
          <>
            <hr className="hr-line" />
            <h4 style={{ margin: '0 0 10px' }}>✏️ ویرایش مشخصات واحد</h4>
            <UnitEditForm unit={unit} onSave={onSaveEdit} />
          </>
        ) : null}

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
            <div className="access-hint">ثبت و ویرایش کامل نیروها از صفحه <Link to="/hr">مدیریت نیروی انسانی</Link> انجام می‌شود.</div>
          </>
        ) : null}

        {canEdit ? (
          <>
            <hr className="hr-line" />
            <h4 style={{ margin: '0 0 10px' }}>🏗️ تعریف زیرمجموعه زیر این واحد</h4>
            <UnitForm form={unitForm} setForm={setUnitForm} onSubmit={onAddSub} submitLabel="ایجاد زیرمجموعه" />
            <hr className="hr-line" />
            <button className="btn danger sm" onClick={onDeleteUnit}>🗑️ حذف این واحد</button>
          </>
        ) : null}
      </Panel>
    </div>
  )
}

function UnitEditForm({ unit, onSave }) {
  const [edit, setEdit] = useState({
    name: unit.name, code: unit.code, unit_type: unit.unit_type,
    authorized_headcount: unit.authorized_headcount,
  })
  return (
    <div className="inline-form">
      <div className="field"><label>نام واحد</label><input value={edit.name} onChange={(e) => setEdit({ ...edit, name: e.target.value })} /></div>
      <div className="field"><label>کد واحد</label><input value={edit.code} onChange={(e) => setEdit({ ...edit, code: e.target.value })} /></div>
      <div className="field"><label>نوع واحد</label>
        <select value={edit.unit_type} onChange={(e) => setEdit({ ...edit, unit_type: e.target.value })}>
          {UNIT_TYPES.map((t) => <option key={t.v} value={t.v}>{t.l}</option>)}
        </select>
      </div>
      <div className="field"><label>ظرفیت پست مصوب</label><input type="number" min="0" value={edit.authorized_headcount} onChange={(e) => setEdit({ ...edit, authorized_headcount: e.target.value })} /></div>
      <button className="btn sm" onClick={() => onSave({ ...edit, authorized_headcount: Number(edit.authorized_headcount) || 0 })}>💾 ذخیره ویرایش</button>
    </div>
  )
}

function UnitForm({ form, setForm, onSubmit, submitLabel }) {
  return (
    <div className="inline-form">
      <div className="field"><label>نام واحد *</label><input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="مثلاً اداره پشتیبانی فنی" /></div>
      <div className="field"><label>کد واحد</label><input value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} placeholder="ORG-140" /></div>
      <div className="field"><label>نوع واحد</label>
        <select value={form.unit_type} onChange={(e) => setForm({ ...form, unit_type: e.target.value })}>
          {UNIT_TYPES.map((t) => <option key={t.v} value={t.v}>{t.l}</option>)}
        </select>
      </div>
      <div className="field"><label>ظرفیت پست مصوب</label><input type="number" min="0" value={form.authorized_headcount} onChange={(e) => setForm({ ...form, authorized_headcount: e.target.value })} /></div>
      <button className="btn sm" onClick={onSubmit}>➕ {submitLabel}</button>
    </div>
  )
}
