// دانلود اپلیکیشن اندروید — کامپوننت مشترک (فرود، لاگین و داخل سامانه)
// QR از origin فعلی ساخته می‌شود؛ APK از خود سرور (/api/mobile/apk) سرو می‌شود.
import React, { useEffect, useState } from 'react'
import qrcode from 'qrcode-generator'

export function apkUrl() {
  return `${window.location.origin}/api/mobile/apk`
}

export function useMobileMeta() {
  const [meta, setMeta] = useState(null)
  useEffect(() => {
    fetch('/api/mobile/latest')
      .then((r) => r.json())
      .then(setMeta)
      .catch(() => setMeta(null))
  }, [])
  return meta
}

function qrSvg(url, cellSize = 4) {
  try {
    const qr = qrcode(0, 'M')
    qr.addData(url)
    qr.make()
    return qr.createSvgTag({ cellSize, margin: 2, scalable: true })
  } catch (e) {
    return ''
  }
}

/** مودال دانلود با QR — از هر سه‌جا باز می‌شود */
export function MobileAppModal({ onClose }) {
  const meta = useMobileMeta()
  const svg = qrSvg(apkUrl())
  useEffect(() => {
    const esc = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', esc)
    return () => window.removeEventListener('keydown', esc)
  }, [onClose])

  return (
    <div className="ma-backdrop" onClick={onClose}>
      <div className="ma-modal" onClick={(e) => e.stopPropagation()}>
        <button className="ma-close" onClick={onClose} aria-label="بستن">✕</button>
        <div className="ma-head">
          <div className="ma-icon">📱</div>
          <div>
            <h3>اپلیکیشن موبایل سامانه</h3>
            <p>اندروید نیتیو — Kotlin + Jetpack Compose، تم Aurora و دسترسی کامل به کارتابل و اقدامات</p>
          </div>
        </div>

        <div className="ma-body">
          <div className="ma-qr">
            {svg ? <div className="ma-qr-box" dangerouslySetInnerHTML={{ __html: svg }} /> : null}
            <div className="ma-qr-hint">QR را با دوربین گوشی اسکن کنید تا مستقیم روی گوشی دانلود شود</div>
          </div>
          <div className="ma-info">
            {meta && meta.available ? (
              <div className="ma-ver">
                <span>نسخه {meta.version}</span>
                <span>{(meta.size / 1024 / 1024).toFixed(1)} مگابایت</span>
              </div>
            ) : null}
            <a className="btn btn-primary" href={apkUrl()} download>⬇️ دانلود مستقیم فایل نصب (APK)</a>
            <ol className="ma-steps">
              <li>فایل APK را دانلود کنید (روی گوشی یا با اسکن QR).</li>
              <li>روی فایل بزنید؛ اگر پیام امنیتی آمد «اجازه نصب از این منبع» را تأیید کنید.</li>
              <li>اپ را باز کنید؛ آدرس سرور به‌صورت پیش‌فرض تنظیم شده و با نقش‌های مختلف وارد می‌شوید.</li>
            </ol>
            <div className="ma-url">{apkUrl()}</div>
          </div>
        </div>
      </div>
    </div>
  )
}

/** دکمه بازکننده مودال — برای لاگین و هدر سامانه */
export function MobileAppButton({ label = 'اپلیکیشن اندروید', className = '', style }) {
  const [open, setOpen] = useState(false)
  return (
    <>
      <button type="button" className={className} style={style} onClick={() => setOpen(true)}>
        📱 {label}
      </button>
      {open && <MobileAppModal onClose={() => setOpen(false)} />}
    </>
  )
}

/** کارت بزرگ صفحه فرود — QR + دکمه دانلود مستقیم */
export function MobileAppSection() {
  const meta = useMobileMeta()
  const svg = qrSvg(apkUrl(), 3)
  return (
    <section className="landing-mobile">
      <div className="ma-landing-card">
        <div className="ma-landing-text">
          <div className="ma-badge">📱 اندروید نیتیو</div>
          <h2>سامانه در جیب شما — اپلیکیشن موبایل</h2>
          <p>
            نسخه بومی اندروید با همان تم کهکشانی: کارتابل هوشمند، اقدامات کامل گردش کار (از کمیته جذب تا صدور قرار رسمی)،
            ثبت نمرات آزمون، سنجش حراست و گزینش و گزارش‌ها — همه از گوشی، بدون وابستگی به کامپیوتر.
          </p>
          <div className="ma-landing-actions">
            <a className="btn-hero ma-btn-dl" href={apkUrl()} download>⬇️ دانلود APK از همین سرور</a>
            {meta && meta.available ? (
              <span className="ma-meta">نسخه {meta.version} • {(meta.size / 1024 / 1024).toFixed(1)}MB • اندروید ۷+</span>
            ) : null}
          </div>
        </div>
        <div className="ma-landing-qr">
          {svg ? <div className="ma-qr-box dark" dangerouslySetInnerHTML={{ __html: svg }} /> : null}
          <span>اسکن با گوشی = دانلود فوری</span>
        </div>
      </div>
    </section>
  )
}
