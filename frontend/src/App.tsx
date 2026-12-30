import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { ThemeProvider } from './context/ThemeProvider'
import { AppShell } from './components/layout/AppShell'
import { NAV_ITEMS } from './config/navigation'
import { ApprovalsPage } from './pages/ApprovalsPage'
import { InvestigationPage } from './pages/InvestigationPage'
import { MandatesPage } from './pages/MandatesPage'
import { OverviewPage } from './pages/OverviewPage'
import { PlaceholderPage } from './pages/PlaceholderPage'
import { RecoveryPage } from './pages/RecoveryPage'
import { TimelinePage } from './pages/TimelinePage'

export function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<AppShell />}>
            {NAV_ITEMS.map((item) => {
              let element = (
                <PlaceholderPage
                  title={item.label}
                  description={item.description}
                  icon={item.icon}
                />
              )

              if (item.id === 'overview') {
                element = <OverviewPage />
              } else if (item.id === 'mandates') {
                element = <MandatesPage />
              } else if (item.id === 'investigation') {
                element = <InvestigationPage />
              } else if (item.id === 'timeline') {
                element = <TimelinePage />
              } else if (item.id === 'recovery') {
                element = <RecoveryPage />
              } else if (item.id === 'approvals') {
                element = <ApprovalsPage />
              }

              return <Route key={item.id} path={item.path} element={element} />
            })}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  )
}

export default App
