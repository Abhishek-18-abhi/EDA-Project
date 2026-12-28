import React, { useEffect, useState } from 'react'
import { api } from './api'
import Sidebar from './components/Sidebar'
import DataViews from './components/DataViews'
import ChatPanel from './components/ChatPanel'

const EMPTY_FILTERS = {
  types: [],
  year_min: null,
  year_max: null,
  countries: [],
  genres: [],
  ratings: [],
}

export default function App() {
  const [meta, setMeta] = useState(null)
  const [activePage, setActivePage] = useState('Overview')
  const [filters, setFilters] = useState(EMPTY_FILTERS)
  const [selectedCount, setSelectedCount] = useState(0)
  const [apiKey, setApiKey] = useState('')
  const [model, setModel] = useState('gemini-3.5-flash-lite')
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .getMeta()
      .then((m) => {
        setMeta(m)
        setSelectedCount(m.total_clean)
        setModel(m.gemini_model || 'gemini-3.5-flash-lite')
        setFilters({
          types: [],
          year_min: m.year_min,
          year_max: m.year_max,
          countries: [],
          genres: [],
          ratings: [],
        })
      })
      .catch((err) => setError(err.message))
  }, [])

  const resetFilters = () => {
    if (!meta) return
    setFilters({
      types: [],
      year_min: meta.year_min,
      year_max: meta.year_max,
      countries: [],
      genres: [],
      ratings: [],
    })
  }

  return (
    <div className="min-h-screen bg-canvas text-slate-100 flex">
      {/* Left Sidebar */}
      <Sidebar
        meta={meta}
        activePage={activePage}
        onSelectPage={setActivePage}
        filters={filters}
        onChangeFilters={setFilters}
        onResetFilters={resetFilters}
        selectedCount={selectedCount}
        apiKey={apiKey}
        onChangeApiKey={setApiKey}
        model={model}
        onChangeModel={setModel}
        onDownloadRaw={() => api.downloadCsv(filters, true)}
      />

      {/* Main Analytics Content */}
      <main className="flex-1 min-w-0 px-6 py-5 overflow-x-hidden">
        <header className="border-b border-border pb-3.5 mb-5">
          <div className="text-[11px] uppercase tracking-[0.16em] font-bold text-accent-soft">
            Exploratory data analysis
          </div>
          <h1 className="text-2xl xl:text-3xl font-bold tracking-tight text-white mt-0.5">
            Netflix catalogue intelligence
          </h1>
          <p className="text-xs text-muted mt-1">
            {activePage} — explore genres, maturity ratings, geographic associations, and content trends.
          </p>
        </header>

        {error ? (
          <div className="bg-red-500/10 border border-red-500/40 text-red-200 rounded-xl p-4 text-xs">
            Could not connect to the FastAPI backend: {error}. Make sure the API server is running on port 8000.
          </div>
        ) : (
          <DataViews
            page={activePage}
            filters={filters}
            meta={meta}
            onCountChange={setSelectedCount}
          />
        )}

        <footer className="mt-8 pt-4 border-t border-border text-[11px] text-muted">
          Educational, independent analysis of a historical Netflix catalogue. Not affiliated with Netflix. Maturity classifications are not audience scores; catalogue counts are not viewing figures.
        </footer>
      </main>

      {/* Permanently Open Right-Side AI Chat Panel */}
      <ChatPanel
        filters={filters}
        activePage={activePage}
        apiKey={apiKey}
        model={model}
      />
    </div>
  )
}
