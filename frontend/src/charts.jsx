// کتابخانه نمودار سبک SVG/DOM — کاملاً آفلاین، هماهنگ با تم Aurora (شب/روز)
import React from 'react'
import { faNum } from './jalali.js'

export const PALETTE = ['#a78bfa', '#f472b6', '#38bdf8', '#34d399', '#fbbf24', '#f87171', '#c084fc', '#2dd4bf']

/* ---------- نمودار ستونی عمودی (SVG) ---------- */
export function BarChart({ data, height = 230, color = PALETTE[0] }) {
  if (!data?.length) return <div className="empty">داده‌ای برای نمایش وجود ندارد</div>
  const max = Math.max(...data.map((d) => d.value), 1)
  const W = Math.max(data.length * 74, 280)
  const H = height
  const padB = 46, padT = 18, barArea = H - padB - padT
  const bw = Math.min(46, (W - 20) / data.length - 14)
  return (
    <div style={{ overflowX: 'auto' }}>
      <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', minWidth: W, color: 'var(--text-3)' }} role="img">
        {data.map((d, i) => {
          const h = Math.max((d.value / max) * barArea, d.value ? 4 : 0)
          const x = 14 + i * ((W - 28) / data.length) + (((W - 28) / data.length) - bw) / 2
          const y = H - padB - h
          const gcolor = PALETTE[i % PALETTE.length] || color
          return (
            <g key={i}>
              <title>{`${d.label}: ${faNum(d.value)}`}</title>
              <rect x={x} y={y} width={bw} height={h} rx={7} fill={gcolor} opacity="0.92">
                {d.value ? <animate attributeName="height" from="0" to={h} dur="0.5s" fill="freeze" /> : null}
              </rect>
              <text x={x + bw / 2} y={y - 6} textAnchor="middle" fontSize="12" fontWeight="700" fill="currentColor">
                {faNum(d.value)}
              </text>
              <text x={x + bw / 2} y={H - padB + 16} textAnchor="middle" fontSize="10.5" fill="currentColor">
                {d.label.length > 14 ? d.label.slice(0, 13) + '…' : d.label}
              </text>
              {d.sub ? (
                <text x={x + bw / 2} y={H - padB + 31} textAnchor="middle" fontSize="9.5" fill="currentColor" opacity="0.75">
                  {d.sub}
                </text>
              ) : null}
            </g>
          )
        })}
      </svg>
    </div>
  )
}

/* ---------- نمودار میله‌ای افقی (RTL طبیعی) ---------- */
export function HBarChart({ data, unit = '' }) {
  if (!data?.length) return <div className="empty">داده‌ای برای نمایش وجود ندارد</div>
  const max = Math.max(...data.map((d) => d.value), 1)
  return (
    <div className="hbarchart">
      {data.map((d, i) => (
        <div className="hbar-row" key={i} title={`${d.label}: ${faNum(d.value)}${unit}`}>
          <div className="hbar-label">{d.label}</div>
          <div className="hbar-track">
            <div className="hbar-fill" style={{
              width: `${Math.max((d.value / max) * 100, d.value ? 3 : 0)}%`,
              background: `linear-gradient(90deg, ${PALETTE[i % PALETTE.length]}, ${PALETTE[(i + 1) % PALETTE.length]})`,
            }} />
          </div>
          <div className="hbar-val">{faNum(d.value)}{unit}</div>
        </div>
      ))}
    </div>
  )
}

/* ---------- نمودار دونات (SVG) ---------- */
export function DonutChart({ data, size = 180, thickness = 26, centerLabel = 'مجموع' }) {
  const total = data?.reduce((s, d) => s + d.value, 0) || 0
  if (!total) return <div className="empty">داده‌ای برای نمایش وجود ندارد</div>
  const r = (size - thickness) / 2
  const c = 2 * Math.PI * r
  let acc = 0
  return (
    <div style={{ display: 'flex', gap: 18, alignItems: 'center', flexWrap: 'wrap', justifyContent: 'center' }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" style={{ transform: 'rotate(-90deg)' }}>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--glass-border)" strokeWidth={thickness} />
        {data.filter((d) => d.value > 0).map((d, i) => {
          const frac = d.value / total
          const dash = `${frac * c} ${c - frac * c}`
          const offset = -acc * c
          acc += frac
          return (
            <circle key={i} cx={size / 2} cy={size / 2} r={r} fill="none"
              stroke={d.color || PALETTE[i % PALETTE.length]} strokeWidth={thickness}
              strokeDasharray={dash} strokeDashoffset={offset} strokeLinecap="butt">
              <title>{`${d.label}: ${faNum(d.value)}`}</title>
            </circle>
          )
        })}
        <text x={size / 2} y={size / 2} textAnchor="middle" dominantBaseline="central"
          fontSize="21" fontWeight="800" fill="currentColor" style={{ color: 'var(--text-1)', transform: 'rotate(90deg)', transformOrigin: 'center' }}>
          {faNum(total)}
        </text>
      </svg>
      <div className="chart-legend">
        {data.map((d, i) => (
          <div key={i}>
            <span className="dot" style={{ background: d.color || PALETTE[i % PALETTE.length] }} />
            {d.label}: <b style={{ color: 'var(--text-1)' }}>{faNum(d.value)}</b>
            <span style={{ opacity: 0.7 }}> ({faNum(Math.round((d.value * 100) / total))}٪)</span>
          </div>
        ))}
      </div>
    </div>
  )
}

/* ---------- قیف جذب ---------- */
export function FunnelChart({ steps }) {
  if (!steps?.length) return <div className="empty">داده‌ای برای نمایش وجود ندارد</div>
  const max = Math.max(...steps.map((s) => s.count), 1)
  return (
    <div className="funnel">
      {steps.map((s, i) => (
        <div className="funnel-row" key={i}>
          <div className="funnel-num">{faNum(i + 1)}</div>
          <div className="funnel-label">{s.label}</div>
          <div className="hbar-track" style={{ flex: 1 }}>
            <div className="hbar-fill" style={{
              width: `${Math.max((s.count / max) * 100, s.count ? 4 : 0)}%`,
              background: 'linear-gradient(90deg, var(--accent), var(--accent-2))',
            }} />
          </div>
          <div className="funnel-val">
            <b>{faNum(s.count)}</b>
            {i > 0 && <span className="badge b-purple" style={{ marginInlineStart: 8 }}>{faNum(s.from_prev_pct)}٪</span>}
          </div>
        </div>
      ))}
    </div>
  )
}

/* ---------- حلقه درصدی ---------- */
export function RingPct({ pct, size = 92, color = PALETTE[0], label = '' }) {
  const r = (size - 12) / 2
  const c = 2 * Math.PI * r
  const dash = `${(Math.min(pct, 100) / 100) * c} ${c}`
  return (
    <div style={{ display: 'inline-flex', flexDirection: 'column', alignItems: 'center', gap: 4, color: 'var(--text-2)' }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} style={{ transform: 'rotate(-90deg)' }}>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--glass-border)" strokeWidth="10" />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth="10"
          strokeDasharray={dash} strokeLinecap="round" />
        <text x={size / 2} y={size / 2} textAnchor="middle" dominantBaseline="central" fontSize="16" fontWeight="800"
          fill="currentColor" style={{ color: 'var(--text-1)', transform: 'rotate(90deg)', transformOrigin: 'center' }}>
          {faNum(pct)}٪
        </text>
      </svg>
      {label ? <span style={{ fontSize: 11 }}>{label}</span> : null}
    </div>
  )
}
