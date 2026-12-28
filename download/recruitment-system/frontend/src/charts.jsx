// کتابخانه نمودار سبک SVG/DOM — کاملاً آفلاین، هماهنگ با تم Aurora (شب/روز)
import React from 'react'
import { faNum } from './jalali.js'

export const PALETTE = ['#a78bfa', '#f472b6', '#38bdf8', '#34d399', '#fbbf24', '#f87171', '#c084fc', '#2dd4bf']

/* ---------- نمودار ستونی عمودی (SVG) — قابل کلیک برای دریل‌دان ---------- */
export function BarChart({ data, height = 230, color = PALETTE[0], onSelect }) {
  if (!data?.length) return <div className="empty">داده‌ای برای نمایش وجود ندارد</div>
  const max = Math.max(...data.map((d) => d.value), 1)
  const W = Math.max(data.length * 74, 280)
  const H = height
  const padB = 46, padT = 18, barArea = H - padB - padT
  const bw = Math.min(46, (W - 20) / data.length - 14)
  return (
    <div style={{ overflowX: 'auto' }}>
      <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', minWidth: W, color: 'var(--text-3)' }} role="img">
        <defs>
          {data.map((_, i) => {
            const gc = PALETTE[i % PALETTE.length] || color
            return (
              <linearGradient key={`bg${i}`} id={`barGrad${i}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={gc} stopOpacity="1" />
                <stop offset="72%" stopColor={gc} stopOpacity="0.8" />
                <stop offset="100%" stopColor={gc} stopOpacity="0.3" />
              </linearGradient>
            )
          })}
        </defs>
        {[0.25, 0.5, 0.75].map((f, gi) => (
          <line key={`gl${gi}`} x1={14} x2={W - 14} y1={H - padB - barArea * f} y2={H - padB - barArea * f}
            stroke="currentColor" opacity="0.14" strokeDasharray="3 7" strokeWidth="1" />
        ))}
        {data.map((d, i) => {
          const h = Math.max((d.value / max) * barArea, d.value ? 4 : 0)
          const x = 14 + i * ((W - 28) / data.length) + (((W - 28) / data.length) - bw) / 2
          const y = H - padB - h
          const gcolor = PALETTE[i % PALETTE.length] || color
          return (
            <g key={i} style={onSelect ? { cursor: 'pointer' } : undefined} onClick={onSelect ? () => onSelect(d) : undefined}>
              <title>{`${d.label}: ${faNum(d.value)}${onSelect ? ' — برای تفکیک کلیک کنید' : ''}`}</title>
              <rect className="bar-rect" x={x} y={y} width={bw} height={h} rx={9}
                fill={`url(#barGrad${i})`} stroke={gcolor} strokeOpacity="0.55" strokeWidth="1">
                {d.value ? <animate attributeName="height" from="0" to={h} dur="0.5s" fill="freeze" /> : null}
              </rect>
              <rect x={x} y={y} width={bw} height="3.5" rx="1.75" fill={gcolor} opacity="0.9" />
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

/* ---------- نمودار میله‌ای افقی (RTL) — قابل کلیک برای دریل‌دان ---------- */
export function HBarChart({ data, unit = '', onSelect }) {
  if (!data?.length) return <div className="empty">داده‌ای برای نمایش وجود ندارد</div>
  const max = Math.max(...data.map((d) => d.value), 1)
  return (
    <div className="hbarchart">
      {data.map((d, i) => (
        <div className={`hbar-row${onSelect ? ' clickable' : ''}`} key={i}
          title={`${d.label}: ${faNum(d.value)}${unit}${onSelect ? ' — برای تفکیک کلیک کنید' : ''}`}
          onClick={onSelect ? () => onSelect(d) : undefined}
          style={onSelect ? { cursor: 'pointer' } : undefined}>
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

/* ---------- نمودار انباشته افقی (توزیع چندبخشی) ---------- */
export function StackedChart({ data, legend, onSelect }) {
  if (!data?.length) return <div className="empty">داده‌ای برای نمایش وجود ندارد</div>
  const colors = ['#34d399', '#fbbf24', '#f87171', '#38bdf8', '#a78bfa', '#f472b6']
  return (
    <div className="stacked-chart">
      {legend ? (
        <div className="stack-legend">
          {legend.map((l, i) => (
            <span key={i}><span className="dot" style={{ background: colors[i % colors.length] }} />{l}</span>
          ))}
        </div>
      ) : null}
      {data.map((row, i) => {
        const total = row.values.reduce((s, v) => s + v, 0) || 1
        return (
          <div className="stack-row" key={i} onClick={onSelect ? () => onSelect(row) : undefined}
            style={onSelect ? { cursor: 'pointer' } : undefined}
            title={`${row.label} — مجموع ${faNum(total)}`}>
            <div className="stack-label">{row.label}</div>
            <div className="stack-track">
              {row.values.map((v, j) => v > 0 ? (
                <div key={j} className="stack-seg" style={{ width: `${(v * 100) / total}%`, background: colors[j % colors.length] }}>
                  {(v * 100) / total >= 14 ? faNum(v) : ''}
                </div>
              ) : null)}
            </div>
            <div className="stack-total">{faNum(total)}</div>
          </div>
        )
      })}
    </div>
  )
}

/* ---------- نمودار سطحی (Area) برای روند زمانی ---------- */
export function AreaChart({ data, height = 210, color = PALETTE[0] }) {
  if (!data?.length) return <div className="empty">داده‌ای برای نمایش وجود ندارد</div>
  const W = Math.max(data.length * 84, 300), H = height
  const padB = 40, padT = 16, padS = 16
  const max = Math.max(...data.map((d) => d.value), 1)
  const step = (W - padS * 2) / Math.max(data.length - 1, 1)
  const pts = data.map((d, i) => [padS + i * step, H - padB - (d.value / max) * (H - padB - padT)])
  const line = pts.map((p, i) => `${i ? 'L' : 'M'}${p[0]},${p[1]}`).join(' ')
  const area = `${line} L${pts[pts.length - 1][0]},${H - padB} L${pts[0][0]},${H - padB} Z`
  return (
    <div className="area-wrap">
      <svg className="area-chart" viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', minWidth: W, color: 'var(--text-3)' }} role="img">
        <defs>
          <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity="0.45" />
            <stop offset="100%" stopColor={color} stopOpacity="0.02" />
          </linearGradient>
        </defs>
        <path d={area} fill="url(#areaGrad)" />
        <path d={line} fill="none" stroke={color} strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
        {pts.map((p, i) => (
          <g key={i}>
            <circle cx={p[0]} cy={p[1]} r="4.5" fill={color} stroke="var(--glass-strong)" strokeWidth="2">
              <title>{`${data[i].label}: ${faNum(data[i].value)}`}</title>
            </circle>
            <text x={p[0]} y={H - padB + 18} textAnchor="middle" fontSize="10.5" fill="currentColor">{data[i].label}</text>
            <text x={p[0]} y={p[1] - 11} textAnchor="middle" fontSize="11" fontWeight="700" fill="currentColor">{faNum(data[i].value)}</text>
          </g>
        ))}
      </svg>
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
            <circle key={i} className="donut-seg" cx={size / 2} cy={size / 2} r={r} fill="none"
              stroke={d.color || PALETTE[i % PALETTE.length]} strokeWidth={thickness}
              strokeDasharray={dash} strokeDashoffset={offset} strokeLinecap="butt"
              style={{ '--th': `${thickness}px`, transition: 'stroke-width 0.18s' }}>
              <title>{`${d.label}: ${faNum(d.value)}`}</title>
              {d.value ? <animate attributeName="stroke-dasharray" from={`0 ${c}`} to={dash} dur="0.8s" fill="freeze" /> : null}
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

/* ---------- قیف جذب — پله‌ها قابل کلیک برای دریل‌دان ---------- */
export function FunnelChart({ steps, onSelect }) {
  if (!steps?.length) return <div className="empty">داده‌ای برای نمایش وجود ندارد</div>
  const max = Math.max(...steps.map((s) => s.count), 1)
  return (
    <div className="funnel">
      {steps.map((s, i) => (
        <div className={`funnel-row${onSelect ? ' clickable' : ''}`} key={i}
          onClick={onSelect ? () => onSelect(s) : undefined}
          style={onSelect ? { cursor: 'pointer' } : undefined}
          title={`${s.label}: ${faNum(s.count)}${onSelect ? ' — برای تفکیک کلیک کنید' : ''}`}>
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
        <defs>
          <linearGradient id={`ringG${color.replace('#', '')}`} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor={color} />
            <stop offset="100%" stopColor={PALETTE[(PALETTE.indexOf(color) + 1) % PALETTE.length] || '#f472b6'} />
          </linearGradient>
        </defs>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--glass-border)" strokeWidth="10" />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={`url(#ringG${color.replace('#', '')})`} strokeWidth="10"
          strokeDasharray={dash} strokeLinecap="round">
          <animate attributeName="stroke-dasharray" from={`0 ${c}`} to={dash} dur="0.7s" fill="freeze" />
        </circle>
        <text x={size / 2} y={size / 2} textAnchor="middle" dominantBaseline="central" fontSize="16" fontWeight="800"
          fill="currentColor" style={{ color: 'var(--text-1)', transform: 'rotate(90deg)', transformOrigin: 'center' }}>
          {faNum(pct)}٪
        </text>
      </svg>
      {label ? <span style={{ fontSize: 11 }}>{label}</span> : null}
    </div>
  )
}
