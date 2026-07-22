import { useState } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import DirectoryPage from './pages/DirectoryPage'
import ProgramDetailPage from './pages/ProgramDetailPage'
import ReferralsPage from './pages/ReferralsPage'
import ResultsPage from './pages/ResultsPage'
import SearchPage from './pages/SearchPage'
import type { SearchState } from './types'

export default function App() {
  const [search, setSearch] = useState<SearchState>({
    query: '',
    filters: {},
    result: null,
  })

  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route
            path="/"
            element={<SearchPage search={search} setSearch={setSearch} />}
          />
          <Route path="/results" element={<ResultsPage search={search} />} />
          <Route path="/directory" element={<DirectoryPage />} />
          <Route path="/programs/:id" element={<ProgramDetailPage />} />
          <Route path="/referrals" element={<ReferralsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
