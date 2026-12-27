// مدیریت تم روز/شب بر اساس توکن‌های Aurora Premium
// شب = پیش‌فرض (بدون کلاس)؛ روز = کلاس light-theme روی <html>
const KEY = 'theme'

export function initTheme() {
  try {
    if (localStorage.getItem(KEY) === 'light') {
      document.documentElement.classList.add('light-theme')
    }
  } catch { /* private mode */ }
}

export function isLight() {
  return document.documentElement.classList.contains('light-theme')
}

export function toggleTheme() {
  const isLight = document.documentElement.classList.toggle('light-theme')
  try {
    localStorage.setItem(KEY, isLight ? 'light' : 'dark')
  } catch { /* ignore */ }
  return isLight
}
