// صفحه فرود عمومی سامانه — تم کهکشانی Aurora (الهام از darsyar360.ir)
// شبیه‌سازی ستاره‌ها با canvas + سحابی‌های گرادیانی + بخش‌های معرفی
import React, { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import { isLight, toggleTheme } from '../theme.js'
import { MobileAppSection } from '../MobileApp.jsx'

/* ---------- آسمان پرستاره (canvas) ---------- */
function GalaxyCanvas() {
  const ref = useRef(null)
  useEffect(() => {
    const canvas = ref.current
    const ctx = canvas.getContext('2d')
    let raf, stars = [], shoots = [], W, H
    const DPR = Math.min(window.devicePixelRatio || 1, 2)

    function resize() {
      W = canvas.clientWidth; H = canvas.clientHeight
      canvas.width = W * DPR; canvas.height = H * DPR
      ctx.setTransform(DPR, 0, 0, DPR, 0, 0)
      const count = Math.min(240, Math.floor((W * H) / 6500))
      stars = Array.from({ length: count }, () => ({
        x: Math.random() * W, y: Math.random() * H,
        r: Math.random() * 1.4 + 0.3,
        base: Math.random() * 0.55 + 0.18,
        tw: Math.random() * 0.02 + 0.004,
        phase: Math.random() * Math.PI * 2,
        hue: Math.random() < 0.18 ? (Math.random() < 0.5 ? '167,139,250' : '244,114,182') : '255,255,255',
      }))
    }
    function spawnShoot() {
      if (Math.random() < 0.985) return
      const fromLeft = Math.random() < 0.5
      shoots.push({
        x: fromLeft ? -40 : W + 40,
        y: Math.random() * H * 0.5,
        vx: (fromLeft ? 1 : -1) * (5 + Math.random() * 4),
        vy: 2.2 + Math.random() * 1.8,
        life: 0, max: 55,
      })
    }
    function frame(t) {
      ctx.clearRect(0, 0, W, H)
      for (const s of stars) {
        const a = s.base + Math.sin(t * s.tw + s.phase) * 0.3
        ctx.beginPath()
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2)
        ctx.fillStyle = `rgba(${s.hue},${Math.max(0.05, Math.min(1, a))})`
        ctx.fill()
      }
      spawnShoot()
      shoots = shoots.filter((sh) => sh.life < sh.max)
      for (const sh of shoots) {
        sh.x += sh.vx; sh.y += sh.vy; sh.life++
        const fade = 1 - sh.life / sh.max
        const grad = ctx.createLinearGradient(sh.x, sh.y, sh.x - sh.vx * 9, sh.y - sh.vy * 9)
        grad.addColorStop(0, `rgba(255,255,255,${0.85 * fade})`)
        grad.addColorStop(1, 'rgba(167,139,250,0)')
        ctx.strokeStyle = grad
        ctx.lineWidth = 1.6
        ctx.beginPath()
        ctx.moveTo(sh.x, sh.y)
        ctx.lineTo(sh.x - sh.vx * 9, sh.y - sh.vy * 9)
        ctx.stroke()
      }
      raf = requestAnimationFrame(frame)
    }
    resize()
    raf = requestAnimationFrame(frame)
    window.addEventListener('resize', resize)
    return () => { cancelAnimationFrame(raf); window.removeEventListener('resize', resize) }
  }, [])
  return <canvas ref={ref} className="galaxy-canvas" aria-hidden="true" />
}

const FEATURES = [
  { icon: '🧭', t: 'گردش کار ۱۱ گامی', d: 'از ثبت درخواست شرکت تا صدور قرار رسمی — هر پرونده همیشه مشخص است نزد چه واحدی است و اقدام بعدی چیست.' },
  { icon: '🧾', t: 'کمیته جذب الکترونیکی', d: 'تشکیل جلسه، ثبت حاضران، صورت‌جلسه نسخه‌دار و تأیید نماینده ستاد — همه در قالب کارتابل.' },
  { icon: '🔑', t: 'مجوز جذب کنترل‌شده', d: 'صدور مجوز شماره‌دار متناسب با ظرفیت هر ردیف شغلی؛ فراخوان و سنجش بدون مجوز معتبر از سامانه عبور نمی‌کند.' },
  { icon: '🤝', t: 'پیوند با کارمندیابی (TCG)', d: 'فراخوان محدود یا عمومی، ثبت متقاضیان، نتایج آزمون‌ها و معرفی نفرات برتر به شرکت — همه در یک بستر.' },
  { icon: '🛡️', t: 'استعلام مستقل حراست و گزینش', d: 'دو مسیر موازی با وضعیت مستقل؛ نتیجه به شرکت اعلام می‌شود بدون افشای جزئیات محرمانه بررسی.' },
  { icon: '📊', t: 'پایش و گزارش مدیریتی', d: 'کارپوشه اقدام‌محور، هشدار مهلت یک‌هفته‌ای، سقف جایگزینی ۷۰٪ و وضعیت لحظه‌ای ظرفیت‌ها.' },
]

const STEPS = [
  'درخواست جذب شرکت', 'کمیته جذب گروه', 'مجوز منابع انسانی ستاد',
  'قرارداد کارمندیابی TCG', 'فراخوان و ارزیابی', 'کمیته حرفه‌ای',
  'معرفی به حراست و گزینش', 'استعلام حراستی', 'استعلام گزینشی',
  'ارسال پرونده نهایی', 'قرار رسمی و آغاز به کار',
]

const ROLES = [
  { icon: '🏢', t: 'شرکت', d: 'درخواست و پیگیری' },
  { icon: '🏛️', t: 'گروه / هلدینگ', d: 'کمیته جذب' },
  { icon: '🔑', t: 'منابع انسانی ستاد', d: 'مجوز و ثبت نهایی' },
  { icon: '🤝', t: 'مشاوران تدبیر', d: 'کارمندیابی TCG' },
  { icon: '🛡️', t: 'حراست', d: 'صلاحیت حراستی' },
  { icon: '🔍', t: 'گزینش', d: 'صلاحیت گزینشی' },
  { icon: '👤', t: 'متقاضی', d: 'ثبت‌نام و مدارک' },
]

export default function Landing({ user }) {
  const authed = !!user
  return (
    <div className="landing-page">
      <GalaxyCanvas />
      <div className="nebula" aria-hidden="true" />

      <header className="landing-nav">
        <div className="nav-brand">
          <div className="logo">🧑‍💼</div>
          <div>
            سامانه هوشمند جذب کارکنان
            <div style={{ fontSize: 10.5, fontWeight: 500, color: 'var(--text-3)' }}>مشاغل کارشناسی و بالاتر — مطابق بخشنامه</div>
          </div>
        </div>
        <nav className="nav-links">
          <a href="#features">قابلیت‌ها</a>
          <a href="#process">فرآیند ۱۱ گامی</a>
          <a href="#roles">نقش‌ها</a>
        </nav>
        <div className="spacer" />
        <button className="theme-toggle" onClick={toggleTheme} aria-label="تغییر تم روز و شب">
          {isLight() ? '🌙' : '☀️'} <span>{isLight() ? 'تم شب' : 'تم روز'}</span>
        </button>
        {authed ? (
          <Link className="btn-hero" style={{ padding: '9px 22px', fontSize: 13.5 }} to="/">ورود به کارپوشه ↩</Link>
        ) : (
          <Link className="btn-hero" style={{ padding: '9px 22px', fontSize: 13.5 }} to="/login">ورود به سامانه</Link>
        )}
      </header>

      <section className="landing-hero">
        <div className="hero-badge"><span className="dot" /> نسخه ۱.۰ — گردش کار الکترونیکی جذب و به‌کارگیری</div>
        <h1 className="hero-title">
          سامانه هوشمند <span className="grad">مدیریت فرآیند جذب کارکنان</span><br />
          از درخواست شرکت تا قرار رسمی
        </h1>
        <p className="hero-sub">
          مکاتبات، تصمیم‌های کمیته، مجوزها، فعالیت‌های کارمندیابی، استعلام صلاحیت حراست و گزینش و ثبت نهایی —
          همه به‌صورت گردش کاری قابل پیگیری. در هر لحظه پاسخ سه سؤال کلیدی را ببینید:
          پرونده نزد کدام واحد است؟ اقدام بعدی چیست؟ چه مانعی برای ادامه وجود دارد؟
        </p>
        <div className="hero-cta">
          {authed ? (
            <Link className="btn-hero" to="/">🚀 ورود به کارپوشه</Link>
          ) : (
            <Link className="btn-hero" to="/login">🚀 ورود به سامانه</Link>
          )}
          <a className="btn-hero ghost" href="#process">مشاهده فرآیند جذب</a>
        </div>
        <div className="hero-chips">
          <span>✔ مطابق بخشنامه جذب</span>
          <span>✔ سقف جایگزینی ۷۰٪</span>
          <span>✔ مهلت یک‌هفته‌ای تعیین تکلیف</span>
          <span>✔ استعلام مستقل صلاحیت</span>
          <span>✔ تاریخ شمسی و کاملاً فارسی</span>
        </div>
      </section>

      <section className="landing-section" id="features">
        <div className="landing-sec-title">
          <div className="kicker">AURORA PREMIUM</div>
          <h2>قابلیت‌های کلیدی سامانه</h2>
          <p>پرونده جذب در سطح «درخواست و ظرفیت» و هم‌زمان در سطح «هر متقاضی» پیش می‌رود؛ نقص یک نفر، پرونده سایرین را متوقف نمی‌کند.</p>
        </div>
        <div className="features-grid">
          {FEATURES.map((f, i) => (
            <div className="feature-card" key={i} style={{ animationDelay: `${i * 0.06}s` }}>
              <div className="f-icon">{f.icon}</div>
              <h3>{f.t}</h3>
              <p>{f.d}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="landing-section" id="process">
        <div className="landing-sec-title">
          <div className="kicker">WORKFLOW</div>
          <h2>فرآیند جذب در ۱۱ گام</h2>
          <p>هر گام مالک مشخص، مهلت مشخص و خروجی قابل تحویل دارد؛ وضعیت هر متقاضی مستقل از درخواست کلی ثبت می‌شود.</p>
        </div>
        <div className="process-strip">
          {STEPS.map((s, i) => (
            <div className="process-step" key={i} style={{ animationDelay: `${i * 0.04}s` }}>
              <div className="num">{String(i + 1).replace(/\d/g, (d) => '۰۱۲۳۴۵۶۷۸۹'[d])}</div>
              <div className="t">{s}</div>
            </div>
          ))}
        </div>
      </section>

      <section className="landing-section" id="roles">
        <div className="landing-sec-title">
          <div className="kicker">ROLES</div>
          <h2>نقش‌های سامانه</h2>
          <p>دسترسی هر نقش در بک‌اند بر اساس نقش، محدوده سازمانی، ارجاع پرونده و نوع سند کنترل می‌شود.</p>
        </div>
        <div className="roles-grid">
          {ROLES.map((r, i) => (
            <div className="role-card" key={i} style={{ animationDelay: `${i * 0.05}s` }}>
              <div className="r-icon">{r.icon}</div>
              <div className="r-name">{r.t}</div>
              <div className="r-desc">{r.d}</div>
            </div>
          ))}
        </div>
      </section>

      <MobileAppSection />

      <section className="landing-cta">
        <div className="cta-card">
          <h2>آماده شروع هستید؟</h2>
          <p>با یکی از حساب‌های نمونه وارد شوید و گردش کار کامل جذب را از ثبت درخواست تا صدور قرار رسمی تجربه کنید.</p>
          <div className="hero-cta">
            {authed ? (
              <Link className="btn-hero" to="/">ورود به کارپوشه</Link>
            ) : (
              <Link className="btn-hero" to="/login">ورود به سامانه</Link>
            )}
          </div>
        </div>
      </section>

      <footer className="landing-footer">
        <b>سامانه هوشمند مدیریت فرآیند جذب کارکنان</b> — مشاغل کارشناسی و بالاتر | نسخه ۱.۰
        <div style={{ marginTop: 6, opacity: 0.8 }}>تم Aurora Premium • طراحی راست‌چین • پشتیبانی تم روز و شب</div>
      </footer>
    </div>
  )
}
