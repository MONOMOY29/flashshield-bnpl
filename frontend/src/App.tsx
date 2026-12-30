import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { ThemeProvider } from './context/ThemeProvider'
import { AppShell } from './components/layout/AppShell'
import { NAV_ITEMS } from './config/navigation'
import { InvestigationPage } from './pages/InvestigationPage'
import { MandatesPage } from './pages/MandatesPage'
import { OverviewPage } from './pages/OverviewPage'
import { PlaceholderPage } from './pages/PlaceholderPage'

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
