import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './context/AuthProvider'
import { ConsentProvider } from './context/ConsentProvider'
import { ThemeProvider } from './context/ThemeProvider'
import { AppShell } from './components/layout/AppShell'
import { NAV_ITEMS } from './config/navigation'
import { AnalyticsPage } from './pages/AnalyticsPage'
import { ApprovalsPage } from './pages/ApprovalsPage'
import { IncomingDebitPage } from './pages/IncomingDebitPage'
import { InvestigationPage } from './pages/InvestigationPage'
import { MandatesPage } from './pages/MandatesPage'
import { OverviewPage } from './pages/OverviewPage'
import { RecoveryPage } from './pages/RecoveryPage'
import { SettingsPage } from './pages/SettingsPage'
import { TimelinePage } from './pages/TimelinePage'

export function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <ConsentProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<AppShell />}>
              {NAV_ITEMS.map((item) => {
                let element = <OverviewPage />

                if (item.id === 'mandates') {
                  element = <MandatesPage />
                } else if (item.id === 'incoming-debit') {
                  element = <IncomingDebitPage />
                } else if (item.id === 'investigation') {
                  element = <InvestigationPage />
                } else if (item.id === 'timeline') {
                  element = <TimelinePage />
                } else if (item.id === 'recovery') {
                  element = <RecoveryPage />
                } else if (item.id === 'approvals') {
                  element = <ApprovalsPage />
                } else if (item.id === 'analytics') {
                  element = <AnalyticsPage />
                } else if (item.id === 'settings') {
                  element = <SettingsPage />
                }

                return <Route key={item.id} path={item.path} element={element} />
              })}
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
        </ConsentProvider>
      </AuthProvider>
    </ThemeProvider>
  )
}

export default App
