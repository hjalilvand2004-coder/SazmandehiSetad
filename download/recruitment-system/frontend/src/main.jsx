import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import { initTheme } from './theme.js'
import './aurora-theme.css'
import './styles.css'

initTheme()

ReactDOM.createRoot(document.getElementById('root')).render(<App />)
