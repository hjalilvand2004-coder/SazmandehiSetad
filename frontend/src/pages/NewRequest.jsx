import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import { Panel, Field, ErrMsg } from '../components.jsx'

const EMPTY_POS = {
  org_title: '', job_title: '', position_type: 'EXPERT', count: 1,
  education: '', field: '', min_experience: 0, age_range: '',
  classification_code: '', notes: '',
}

export function NewRequestPage() {
  const navigate = useNavigate()
  const [subject, setSubject] = useState('')
  const [description, setDescription] = useState('')
  const [structure, setStructure] = useState(20)
  const [separations, setSeparations] = useState(0)
  const [sepDetail, setSepDetail] = useState('')
  const [positions, setPositions] = useState([{ ...EMPTY_POS }])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  function setPos(i, key, val) {
    setPositions((ps) => ps.map((p, idx) => (idx === i ? { ...p, [key]: val } : p)))
  }

  async function submit(e) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      const d = await api.post('/requests', {
        subject, description,
        structure_size: Number(structure),
        separations_count: Number(separations),
        separations_detail: sepDetail,
        positions: positions.map((p) => ({ ...p, count: Number(p.count), min_experience: Number(p.min_experience) })),
      })
      navigate(`/requests/${d.id}`)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit}>
      <Panel
        title="گام ۱ — ثبت مکاتبه درخواست جذب (شرکت)"
        icon="📝"
        note="مشخص نمودن عناوین سازمانی/مشاغل نیازمند جذب نیرو و پیشنهاد شرایط احراز بر اساس طبقه‌بندی مشاغل شرکت؛ همراه با مشخصات نفرات قطع همکاری کرده یا مجوز جذب اخذ شده."
      >
        <ErrMsg text={error} />
        <div className="grid cols-2">
          <Field label="موضوع مکاتبه">
            <input type="text" value={subject} onChange={(e) => setSubject(e.target.value)} required placeholder="درخواست جذب نیرو برای مشاغل کارشناسی و بالاتر" />
          </Field>
          <Field label="ساختار مصوب حوزه ستادی (نفر)" hint="مبنای محاسبه سقف جایگزینی ۷۰٪">
            <input type="number" min="1" value={structure} onChange={(e) => setStructure(e.target.value)} required />
          </Field>
        </div>
        <div className="grid cols-2">
          <Field label="تعداد نفرات قطع همکاری کرده (نفر)">
            <input type="number" min="0" value={separations} onChange={(e) => setSeparations(e.target.value)} />
          </Field>
          <Field label="شرح نفرات قطع همکاری / مجوز جذب اخذ شده">
            <input type="text" value={sepDetail} onChange={(e) => setSepDetail(e.target.value)} placeholder="مثلاً: ۲ نفر بازنشستگی، ۱ نفر استعفا (کد پرسنلی...)" />
          </Field>
        </div>
        <Field label="شرح درخواست">
          <textarea value={description} onChange={(e) => setDescription(e.target.value)} />
        </Field>
      </Panel>

      <Panel title="پست‌های سازمانی و شرایط احراز" icon="📋">
        {positions.map((p, i) => (
          <div key={i} style={{ borderBottom: '1px dashed var(--line)', paddingBottom: 14, marginBottom: 14 }}>
            <div className="grid cols-3">
              <Field label="عنوان سازمانی">
                <input type="text" value={p.org_title} onChange={(e) => setPos(i, 'org_title', e.target.value)} required />
              </Field>
              <Field label="عنوان شغل">
                <input type="text" value={p.job_title} onChange={(e) => setPos(i, 'job_title', e.target.value)} required />
              </Field>
              <Field label="نوع شغل" hint="قواعد ویژه مشاغل کارگری در بخشنامه اعمال می‌شود">
                <select value={p.position_type} onChange={(e) => setPos(i, 'position_type', e.target.value)}>
                  <option value="EXPERT">کارشناسی و بالاتر</option>
                  <option value="WORKER">کارگری</option>
                </select>
              </Field>
            </div>
            <div className="grid cols-3">
              <Field label="تعداد (نفر)">
                <input type="number" min="1" value={p.count} onChange={(e) => setPos(i, 'count', e.target.value)} required />
              </Field>
              <Field label="مدرک تحصیلی">
                <input type="text" value={p.education} onChange={(e) => setPos(i, 'education', e.target.value)} />
              </Field>
              <Field label="رشته تحصیلی">
                <input type="text" value={p.field} onChange={(e) => setPos(i, 'field', e.target.value)} />
              </Field>
            </div>
            <div className="grid cols-4">
              <Field label="حداقل سابقه (سال)">
                <input type="number" min="0" value={p.min_experience} onChange={(e) => setPos(i, 'min_experience', e.target.value)} />
              </Field>
              <Field label="محدوده سنی">
                <input type="text" value={p.age_range} onChange={(e) => setPos(i, 'age_range', e.target.value)} placeholder="مثلاً حداکثر ۴۵ سال" />
              </Field>
              <Field label="کد طبقه‌بندی مشاغل">
                <input type="text" value={p.classification_code} onChange={(e) => setPos(i, 'classification_code', e.target.value)} />
              </Field>
              <Field label="سایر شرایط">
                <input type="text" value={p.notes} onChange={(e) => setPos(i, 'notes', e.target.value)} />
              </Field>
            </div>
            {positions.length > 1 && (
              <button type="button" className="btn sm danger" onClick={() => setPositions((ps) => ps.filter((_, idx) => idx !== i))}>
                حذف این پست
              </button>
            )}
          </div>
        ))}
        <button type="button" className="btn secondary sm" onClick={() => setPositions((ps) => [...ps, { ...EMPTY_POS }])}>
          + افزودن پست سازمانی
        </button>
        <div style={{ marginTop: 16 }}>
          <button className="btn" disabled={busy}>{busy ? 'در حال ثبت...' : 'ثبت درخواست'}</button>
        </div>
      </Panel>
    </form>
  )
}
