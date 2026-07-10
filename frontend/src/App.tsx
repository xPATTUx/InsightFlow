import React, { useState, useEffect } from 'react'
import { Routes, Route } from 'react-router-dom'
import { Sidebar } from './components/layout/Sidebar'
import { TopBar } from './components/layout/TopBar'
import Dashboard from './pages/Dashboard'
import DataProcessing from './pages/DataProcessing'
import Customers from './pages/Customers'
import CustomerDetail from './pages/CustomerDetail'
import Segmentation from './pages/Segmentation'
import MLIntelligence from './pages/MLIntelligence'
import EmailStudio from './pages/EmailStudio'
import EmailAnalytics from './pages/EmailAnalytics'

export default function App() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [isDark, setIsDark] = useState(false)

  useEffect(() => {
    const theme = localStorage.getItem('theme')
    if (theme === 'dark' || (!theme && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
      setIsDark(true)
      document.documentElement.classList.add('dark')
    }
  }, [])

  const toggleDarkMode = () => {
    setIsDark(!isDark)
    if (!isDark) {
      document.documentElement.classList.add('dark')
      localStorage.setItem('theme', 'dark')
    } else {
      document.documentElement.classList.remove('dark')
      localStorage.setItem('theme', 'light')
    }
  }

  return (
    <div className="flex h-screen overflow-hidden bg-background">
      <Sidebar collapsed={sidebarCollapsed} onToggle={() => setSidebarCollapsed(!sidebarCollapsed)} />
      <div className="flex flex-1 flex-col overflow-hidden">
        <TopBar isDark={isDark} onToggleDark={toggleDarkMode} />
        <main className="flex-1 overflow-y-auto">
          <div className="container mx-auto p-6 max-w-[1600px]">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/data" element={<DataProcessing />} />
              <Route path="/customers" element={<Customers />} />
              <Route path="/customers/:id" element={<CustomerDetail />} />
              <Route path="/segments" element={<Segmentation />} />
              <Route path="/ml" element={<MLIntelligence />} />
              <Route path="/email" element={<EmailStudio />} />
              <Route path="/analytics" element={<EmailAnalytics />} />
            </Routes>
          </div>
        </main>
      </div>
    </div>
  )
}
