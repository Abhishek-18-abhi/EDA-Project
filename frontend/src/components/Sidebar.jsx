import React, { useState } from 'react'
import {
  BarChart3,
  Database,
  ShieldCheck,
  Calculator,
  Activity,
  GitCompare,
  Grid3X3,
  Film,
  Award,
  Globe,
  TrendingUp,
  AlertTriangle,
  Brain,
  FileText,
  BookOpen,
  RotateCcw,
  Sparkles,
  Download,
  ChevronDown,
  ChevronUp,
} from 'lucide-react'

const ICONS = {
  Overview: BarChart3,
  'Dataset explorer': Database,
  'Data quality': ShieldCheck,
  'Descriptive statistics': Calculator,
  'Univariate analysis': Activity,
  'Bivariate analysis': GitCompare,
  'Multivariate analysis': Grid3X3,
  'Genre analysis': Film,
  'Rating analysis': Award,
  'Country & region analysis': Globe,
  'Trend analysis': TrendingUp,
  'Outlier analysis': AlertTriangle,
  'ML Lab': Brain,
  'Reports & insights': FileText,
  'EDA study guide': BookOpen,
}

function MultiSelect({ label, options, selected, onChange }) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const filtered = options.filter((o) => o.toLowerCase().includes(query.toLowerCase()))

  const toggle = (val) => {
    if (selected.includes(val)) {
      onChange(selected.filter((s) => s !== val))
    } else {
      onChange([...selected, val])
    }
  }

  return (
    <div className="space-y-1">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center justify-between px-2.5 py-1.5 rounded-lg bg-card border border-border text-xs text-slate-200 hover:border-slate-500 transition"
      >
        <span className="truncate">
          {label}
          {selected.length > 0 && (
            <span className="ml-1.5 px-1.5 py-0.5 rounded bg-accent/20 text-accent-soft text-[10px] font-semibold">
              {selected.length}
            </span>
          )}
        </span>
        {open ? <ChevronUp className="w-3.5 h-3.5 text-muted" /> : <ChevronDown className="w-3.5 h-3.5 text-muted" />}
      </button>
      {open && (
        <div className="rounded-lg bg-card border border-border p-2 space-y-1.5">
          {options.length > 8 && (
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={`Search ${label.toLowerCase()}...`}
              className="w-full px-2 py-1 text-xs rounded bg-surface border border-border text-slate-200 placeholder:text-muted focus:outline-none focus:border-accent"
            />
          )}
          <div className="max-h-36 overflow-y-auto space-y-0.5 pr-1">
            {filtered.map((opt) => {
              const active = selected.includes(opt)
              return (
                <button
                  key={opt}
                  type="button"
                  onClick={() => toggle(opt)}
                  className={`w-full text-left px-2 py-1 rounded text-xs transition truncate ${
                    active ? 'bg-accent/25 text-white font-medium' : 'text-slate-300 hover:bg-surface'
                  }`}
                >
                  {active ? '✓ ' : ''}
                  {opt}
                </button>
              )
            })}
            {filtered.length === 0 && <div className="text-[11px] text-muted px-2 py-1">No matches</div>}
          </div>
        </div>
      )}
    </div>
  )
}

export default function Sidebar({
  meta,
  activePage,
  onSelectPage,
  filters,
  onChangeFilters,
  onResetFilters,
  selectedCount,
  apiKey,
  onChangeApiKey,
  model,
  onChangeModel,
  onDownloadRaw,
}) {
  const toggleType = (t) => {
    const next = filters.types.includes(t)
      ? filters.types.filter((x) => x !== t)
      : [...filters.types, t]
    onChangeFilters({ ...filters, types: next })
  }

  return (
    <aside className="w-[260px] shrink-0 h-screen sticky top-0 bg-surface border-r border-border flex flex-col overflow-hidden">
      <div className="px-4 pt-4 pb-3 border-b border-border">
        <div className="text-[10px] uppercase tracking-[0.18em] font-bold text-accent-soft">
          Catalogue research
        </div>
        <h1 className="text-xl font-bold tracking-tight text-white mt-0.5">Netflix Insight</h1>
        <p className="text-[11px] text-muted">EDA Project • BCA Semester VI</p>
      </div>

      <div className="flex-1 overflow-y-auto px-3 py-3 space-y-5">
        {/* Navigation */}
        <nav className="space-y-0.5">
          {(meta?.pages || []).map((page) => {
            const Icon = ICONS[page] || BarChart3
            const active = activePage === page
            return (
              <button
                key={page}
                type="button"
                onClick={() => onSelectPage(page)}
                className={`w-full flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-xs transition ${
                  active
                    ? 'bg-accent/20 text-white font-semibold border border-accent/40'
                    : 'text-slate-300 hover:bg-card hover:text-white border border-transparent'
                }`}
              >
                <Icon className={`w-3.5 h-3.5 shrink-0 ${active ? 'text-accent-soft' : 'text-muted'}`} />
                <span className="truncate">{page}</span>
              </button>
            )
          })}
        </nav>

        {/* Dataset */}
        <div className="pt-3 border-t border-border space-y-2">
          <div className="text-[11px] font-semibold text-slate-200 uppercase tracking-wider">Dataset</div>
          <p className="text-[11px] text-muted">
            Kaggle · 2021 snapshot • {meta ? meta.total_raw.toLocaleString() : '—'} records
          </p>
          <button
            type="button"
            onClick={onDownloadRaw}
            className="w-full flex items-center justify-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-card border border-border text-xs text-slate-200 hover:border-slate-500 transition"
          >
            <Download className="w-3.5 h-3.5" />
            Download original CSV
          </button>
        </div>

        {/* Filters */}
        {meta && (
          <div className="pt-3 border-t border-border space-y-2.5">
            <div className="flex items-center justify-between">
              <div className="text-[11px] font-semibold text-slate-200 uppercase tracking-wider">
                Dashboard filters
              </div>
              <button
                type="button"
                onClick={onResetFilters}
                className="flex items-center gap-1 text-[11px] text-accent-soft hover:underline"
              >
                <RotateCcw className="w-3 h-3" />
                Reset
              </button>
            </div>

            <div className="flex gap-1.5">
              {meta.types.map((t) => {
                const active = filters.types.includes(t)
                return (
                  <button
                    key={t}
                    type="button"
                    onClick={() => toggleType(t)}
                    className={`flex-1 py-1 px-2 rounded-lg text-[11px] font-medium border transition ${
                      active
                        ? 'bg-accent/25 border-accent/60 text-white'
                        : 'bg-card border-border text-slate-300 hover:border-slate-500'
                    }`}
                  >
                    {t}
                  </button>
                )
              })}
            </div>

            <div className="grid grid-cols-2 gap-2">
              <label className="text-[10px] text-muted space-y-1">
                <span>Year from</span>
                <input
                  type="number"
                  min={meta.year_min}
                  max={meta.year_max}
                  value={filters.year_min ?? meta.year_min}
                  onChange={(e) => onChangeFilters({ ...filters, year_min: Number(e.target.value) })}
                  className="w-full px-2 py-1 rounded bg-card border border-border text-xs text-slate-100 focus:outline-none focus:border-accent"
                />
              </label>
              <label className="text-[10px] text-muted space-y-1">
                <span>Year to</span>
                <input
                  type="number"
                  min={meta.year_min}
                  max={meta.year_max}
                  value={filters.year_max ?? meta.year_max}
                  onChange={(e) => onChangeFilters({ ...filters, year_max: Number(e.target.value) })}
                  className="w-full px-2 py-1 rounded bg-card border border-border text-xs text-slate-100 focus:outline-none focus:border-accent"
                />
              </label>
            </div>

            <MultiSelect
              label="Countries"
              options={meta.countries}
              selected={filters.countries}
              onChange={(countries) => onChangeFilters({ ...filters, countries })}
            />
            <MultiSelect
              label="Genres"
              options={meta.genres}
              selected={filters.genres}
              onChange={(genres) => onChangeFilters({ ...filters, genres })}
            />
            <MultiSelect
              label="Ratings"
              options={meta.ratings}
              selected={filters.ratings}
              onChange={(ratings) => onChangeFilters({ ...filters, ratings })}
            />

            <p className="text-[11px] text-muted">
              <span className="text-slate-100 font-semibold">{selectedCount.toLocaleString()}</span> of{' '}
              {meta.total_clean.toLocaleString()} selected titles
            </p>
          </div>
        )}

        {/* Assistant Settings */}
        <div className="pt-3 border-t border-border space-y-2.5">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold text-slate-200 uppercase tracking-wider">
            <Sparkles className="w-3.5 h-3.5 text-accent-soft" />
            Gemini AI Settings
          </div>
          <div className="space-y-1.5">
            <input
              type="password"
              value={apiKey}
              onChange={(e) => onChangeApiKey(e.target.value)}
              placeholder={meta?.has_env_gemini_key ? 'Using server .env key' : 'Gemini API key'}
              className="w-full px-2 py-1.5 rounded bg-card border border-border text-xs text-slate-100 placeholder:text-muted focus:outline-none focus:border-accent"
            />
            <input
              type="text"
              value={model}
              onChange={(e) => onChangeModel(e.target.value)}
              placeholder="gemini-3.5-flash-lite"
              className="w-full px-2 py-1.5 rounded bg-card border border-border text-xs text-slate-100 placeholder:text-muted focus:outline-none focus:border-accent"
            />
            <p className="text-[10px] text-muted leading-snug">
              Sends question, schema & up to 30 computed rows to Gemini AI.
            </p>
          </div>
        </div>
      </div>
    </aside>
  )
}
