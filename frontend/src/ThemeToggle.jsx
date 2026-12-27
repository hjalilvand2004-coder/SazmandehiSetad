// دکمه تغییر تم روز/شب — با حفظ انتخاب در localStorage
import React, { useState } from 'react'
import { isLight, toggleTheme } from './theme.js'

export default function ThemeToggle({ full }) {
  const [light, setLight] = useState(isLight())
  return (
    <button
      className={`theme-toggle${full ? ' theme-toggle-full' : ''}`}
      onClick={() => setLight(toggleTheme())}
      aria-label="تغییر تم روز و شب"
      title={light ? 'تغییر به تم شب' : 'تغییر به تم روز'}
    >
      {light ? '🌙' : '☀️'}
      <span>{light ? 'تم شب' : 'تم روز'}</span>
    </button>
  )
}
