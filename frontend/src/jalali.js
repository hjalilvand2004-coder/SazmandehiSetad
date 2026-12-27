// Gregorian -> Jalali conversion (jalaali algorithm) + Persian display helpers.
function g2j(gy, gm, gd) {
  const g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
  let jy = gy > 1600 ? 979 : 0
  gy -= gy > 1600 ? 1600 : 621
  const gy2 = gm > 2 ? gy + 1 : gy
  let days = 365 * gy + Math.floor((gy2 + 3) / 4) - Math.floor((gy2 + 99) / 100)
    + Math.floor((gy2 + 399) / 400) - 80 + gd + g_d_m[gm - 1]
  jy += 33 * Math.floor(days / 12053)
  days %= 12053
  jy += 4 * Math.floor(days / 1461)
  days %= 1461
  if (days > 365) {
    jy += Math.floor((days - 1) / 365)
    days = (days - 1) % 365
  }
  const jm = days < 186 ? 1 + Math.floor(days / 31) : 7 + Math.floor((days - 186) / 30)
  const jd = 1 + (days < 186 ? days % 31 : (days - 186) % 30)
  return [jy, jm, jd]
}

const FA_DIGITS = '۰۱۲۳۴۵۶۷۸۹'
export function faNum(x) {
  return String(x).replace(/\d/g, (d) => FA_DIGITS[Number(d)])
}

const pad = (n) => String(n).padStart(2, '0')

// Tehran = UTC+3:30 (fixed; Iran has no DST since 2022)
export function fmtDateTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  const t = new Date(d.getTime() + 210 * 60000)
  const [jy, jm, jd] = g2j(t.getUTCFullYear(), t.getUTCMonth() + 1, t.getUTCDate())
  return faNum(`${jy}/${pad(jm)}/${pad(jd)} - ${pad(t.getUTCHours())}:${pad(t.getUTCMinutes())}`)
}

export function fmtDate(iso) {
  if (!iso) return '—'
  return fmtDateTime(iso).split(' - ')[0]
}

// Remaining days until a deadline (ISO datetime) — returns {days, overdue}
export function deadlineInfo(iso) {
  if (!iso) return null
  const diff = new Date(iso).getTime() - Date.now()
  return { days: Math.round((diff / 86400000) * 10) / 10, overdue: diff < 0 }
}
