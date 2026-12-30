import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { ThemeProvider } from './context/ThemeProvider'
import { AppShell } from './components/layout/AppShell'
import { NAV_ITEMS } from './config/navigation'
import { OverviewPage } from './pages/OverviewPage'
import { PlaceholderPage } from './pages/PlaceholderPage'

export function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<AppShell />}>
            {NAV_ITEMS.map((item) => (
              <Route
                key={item.id}
                path={item.path}
                element={
                  item.id === 'overview' ? (
                    <OverviewPage />
                  ) : (
                    <PlaceholderPage
                      title={item.label}
                      description={item.description}
                      icon={item.icon}
                    />
                  )
                }
              />
            ))}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  )
}

export default App
