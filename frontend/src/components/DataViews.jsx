import React, { useEffect, useState } from 'react'
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  AreaChart,
  Area,
  BarChart,
  Bar,
  LineChart,
  Line,
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Legend,
  ComposedChart,
} from 'recharts'
import { Download, Loader2, Search } from 'lucide-react'
import { api, triggerDownload } from '../api'
import MlLabView from './MlLabView'

const PALETTE = ['#ef6067', '#80b9df', '#e6bd67', '#9bd0ae', '#a899d7', '#f39c73']
const TOOLTIP_STYLE = {
  backgroundColor: '#161a22',
  border: '1px solid #364050',
  borderRadius: '10px',
  color: '#eef2f7',
  fontSize: '12px',
  boxShadow: '0 8px 24px rgba(0, 0, 0, 0.45)',
}
const TOOLTIP_ITEM_STYLE = { color: '#eef2f7' }
const TOOLTIP_LABEL_STYLE = { color: '#f8fafc', fontWeight: 600 }

function Card({ title, note, children, className = '' }) {
  return (
    <div className={`bg-card border border-border rounded-xl p-4 flex flex-col ${className}`}>
      {title && <h3 className="text-sm font-semibold text-white mb-2.5">{title}</h3>}
      <div className="flex-1 min-h-0">{children}</div>
      {note && <p className="text-[11px] text-muted mt-2">{note}</p>}
    </div>
  )
}

function Kpi({ label, value }) {
  return (
    <div className="bg-card border border-border rounded-xl px-4 py-3">
      <div className="text-[11px] text-muted uppercase tracking-wider font-medium">{label}</div>
      <div className="text-2xl font-bold text-white tracking-tight mt-0.5">
        {typeof value === 'number' ? value.toLocaleString() : value}
      </div>
    </div>
  )
}

function Loading() {
  return (
    <div className="flex items-center justify-center py-16 text-xs text-muted gap-2">
      <Loader2 className="w-4 h-4 animate-spin text-accent-soft" />
      Loading analysis…
    </div>
  )
}

function Empty({ text = 'No titles match these filters. Adjust the filters on the left.' }) {
  return (
    <div className="bg-card border border-amber-500/30 text-amber-200 rounded-xl p-4 text-xs">
      {text}
    </div>
  )
}

function DataTable({ columns, rows, maxHeight = 'max-h-[420px]' }) {
  if (!rows?.length) return <div className="text-xs text-muted py-4">No rows to display.</div>
  return (
    <div className={`overflow-auto border border-border rounded-lg ${maxHeight}`}>
      <table className="w-full text-xs text-left">
        <thead className="bg-surface sticky top-0 text-muted">
          <tr>
            {columns.map((c) => (
              <th key={c} className="px-3 py-2 font-medium whitespace-nowrap border-b border-border">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-b border-border/50 hover:bg-surface/40">
              {columns.map((c) => (
                <td key={c} className="px-3 py-1.5 text-slate-200 whitespace-nowrap">
                  {r[c] === null || r[c] === undefined ? '—' : String(r[c])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function HorizontalBar({ data, dataKey = 'titles', nameKey, color = PALETTE[0], height = 280 }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} layout="vertical" margin={{ left: 10, right: 20, top: 5, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
        <XAxis type="number" stroke="#9ca8ba" fontSize={11} />
        <YAxis type="category" dataKey={nameKey} stroke="#9ca8ba" fontSize={11} width={125} tick={{ fill: '#cbd5e1' }} />
        <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
        <Bar dataKey={dataKey} fill={color} radius={[0, 4, 4, 0]} />
      </BarChart>
    </ResponsiveContainer>
  )
}

function heatColor(val, max, isSigned = false) {
  if (val === null || val === undefined) return 'transparent'
  if (isSigned) {
    const ratio = Math.max(-1, Math.min(1, val))
    if (ratio >= 0) return `rgba(239, 96, 103, ${0.12 + 0.72 * ratio})`
    return `rgba(128, 185, 223, ${0.12 + 0.72 * Math.abs(ratio)})`
  }
  const ratio = max > 0 ? val / max : 0
  return `rgba(239, 96, 103, ${0.08 + 0.78 * ratio})`
}

export default function DataViews({ page, filters, meta, onCountChange }) {
  if (page === 'Overview') return <OverviewView filters={filters} onCountChange={onCountChange} />
  if (page === 'Dataset explorer') return <ExplorerView filters={filters} />
  if (page === 'Data quality') return <QualityView filters={filters} />
  if (page === 'Descriptive statistics') return <DescriptiveView filters={filters} />
  if (page === 'Univariate analysis') return <UnivariateView filters={filters} meta={meta} />
  if (page === 'Bivariate analysis') return <BivariateView filters={filters} meta={meta} />
  if (page === 'Multivariate analysis') return <MultivariateView filters={filters} />
  if (page === 'Genre analysis') return <GenreView filters={filters} />
  if (page === 'Rating analysis') return <RatingView filters={filters} />
  if (page === 'Country & region analysis') return <CountriesView filters={filters} />
  if (page === 'Trend analysis') return <TrendsView filters={filters} />
  if (page === 'Outlier analysis') return <OutliersView filters={filters} />
  if (page === 'ML Lab') return <MlLabView />
  if (page === 'Reports & insights') return <ReportsView filters={filters} />
  return <GuideView />
}

function OverviewView({ filters, onCountChange }) {
  const [data, setData] = useState(null)
  useEffect(() => {
    let active = true
    api.getOverview(filters).then((res) => {
      if (!active) return
      setData(res)
      onCountChange?.(res.selected_count)
    })
    return () => { active = false }
  }, [filters])

  if (!data) return <Loading />
  const { kpis } = data
  if (!kpis.titles) return <Empty />

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <Kpi label="Titles" value={kpis.titles} />
        <Kpi label="Movies" value={kpis.movies} />
        <Kpi label="TV Shows" value={kpis.tv_shows} />
        <Kpi label="Countries" value={kpis.countries} />
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card
          title="Content mix"
          note={`Movies: ${((100 * kpis.movies) / kpis.titles).toFixed(1)}% • TV shows: ${((100 * kpis.tv_shows) / kpis.titles).toFixed(1)}%.`}
        >
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie data={data.content_mix} dataKey="titles" nameKey="type" innerRadius={58} outerRadius={92} paddingAngle={2}>
                {data.content_mix.map((_, i) => <Cell key={i} fill={PALETTE[i % PALETTE.length]} />)}
              </Pie>
              <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </Card>
        <Card title="Titles added by year" note="Historical snapshot through 2021, not live additions.">
          <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={data.trend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
              <XAxis dataKey="added_year" stroke="#9ca8ba" fontSize={11} />
              <YAxis stroke="#9ca8ba" fontSize={11} />
              <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
              <Area type="monotone" dataKey="titles" stroke={PALETTE[0]} fill={PALETTE[0]} fillOpacity={0.25} />
            </AreaChart>
          </ResponsiveContainer>
        </Card>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card title="Top genres">
          <HorizontalBar data={data.top_genres} nameKey="genre" color={PALETTE[0]} height={290} />
        </Card>
        <Card title="Top listed countries">
          <HorizontalBar data={data.top_countries} nameKey="country" color={PALETTE[1]} height={290} />
        </Card>
      </div>
      <div className="bg-sky-500/10 border border-sky-500/30 text-sky-100 rounded-xl p-3.5 text-xs">
        <strong className="text-sky-300">Insight: </strong>{data.insight}
      </div>
    </div>
  )
}

function ExplorerView({ filters }) {
  const [rawMode, setRawMode] = useState(false)
  const [search, setSearch] = useState('')
  const [pageNum, setPageNum] = useState(1)
  const [data, setData] = useState(null)

  useEffect(() => {
    setPageNum(1)
  }, [filters, rawMode, search])

  useEffect(() => {
    let active = true
    const timer = setTimeout(() => {
      api.getExplorer({ filters, raw_mode: rawMode, search, page: pageNum, page_size: 40 }).then((res) => {
        if (active) setData(res)
      })
    }, 150)
    return () => { active = false; clearTimeout(timer) }
  }, [filters, rawMode, search, pageNum])

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-1.5">
          {[
            { id: false, label: 'Cleaned & filtered' },
            { id: true, label: 'Original CSV (unfiltered)' },
          ].map((m) => (
            <button
              key={String(m.id)}
              onClick={() => setRawMode(m.id)}
              className={`px-3 py-1.5 rounded-lg text-xs border transition ${
                rawMode === m.id ? 'bg-accent/25 border-accent/60 text-white' : 'bg-card border-border text-slate-300'
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>
        <button
          onClick={() => api.downloadCsv(filters, rawMode)}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-card border border-border text-xs text-slate-200 hover:border-slate-500"
        >
          <Download className="w-3.5 h-3.5" />
          Download CSV
        </button>
      </div>
      <div className="relative">
        <Search className="w-4 h-4 text-muted absolute left-3 top-2.5" />
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search title, director, description or cast…"
          className="w-full pl-9 pr-3 py-2 rounded-lg bg-card border border-border text-xs text-slate-100 placeholder:text-muted focus:outline-none focus:border-accent"
        />
      </div>
      {!data ? (
        <Loading />
      ) : (
        <Card>
          <div className="flex items-center justify-between text-xs text-muted mb-2">
            <span>{data.total.toLocaleString()} rows × {data.columns.length} columns</span>
            <div className="flex items-center gap-2">
              <button
                disabled={pageNum <= 1}
                onClick={() => setPageNum((p) => p - 1)}
                className="px-2 py-1 rounded bg-surface border border-border disabled:opacity-40"
              >
                Prev
              </button>
              <span>Page {pageNum} / {Math.max(1, Math.ceil(data.total / data.page_size))}</span>
              <button
                disabled={pageNum * data.page_size >= data.total}
                onClick={() => setPageNum((p) => p + 1)}
                className="px-2 py-1 rounded bg-surface border border-border disabled:opacity-40"
              >
                Next
              </button>
            </div>
          </div>
          <DataTable columns={data.columns} rows={data.rows} maxHeight="max-h-[540px]" />
        </Card>
      )}
    </div>
  )
}

function QualityView({ filters }) {
  const [data, setData] = useState(null)
  useEffect(() => { api.getQuality().then(setData) }, [])
  if (!data) return <Loading />
  const { audit } = data
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <Kpi label="Raw records" value={audit.raw_rows} />
        <Kpi label="Clean records" value={audit.clean_rows} />
        <Kpi label="Duplicate rows" value={audit.exact_duplicates} />
        <Kpi label="Duration repairs" value={audit.misplaced_durations_repaired} />
      </div>
      <Card title="Original missing values (%)" note="Missing director and country fields are preserved as Unknown; missing dates are not invented.">
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={data.missing}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
            <XAxis dataKey="column" stroke="#9ca8ba" fontSize={10} angle={-20} textAnchor="end" height={50} />
            <YAxis stroke="#9ca8ba" fontSize={11} />
            <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
            <Bar dataKey="percent" fill={PALETTE[0]} radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </Card>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card title="Missingness summary">
          <DataTable columns={['column', 'missing', 'percent']} rows={data.missing} />
        </Card>
        <Card title="Variable types">
          <DataTable columns={['field', 'raw_dtype', 'type']} rows={data.variable_types} />
        </Card>
      </div>
      <Card title="Cleaning decisions">
        <p className="text-xs text-slate-300 leading-relaxed">
          Whitespace trimmed; exact duplicate rows and duplicate IDs removed; misplaced duration strings in rating repaired; dates and years parsed; unknown categorical fields retained; movie minutes, TV seasons, added year/month, and addition gap derived separately. {audit.unparsed_dates} dates remain missing; {audit.negative_addition_gaps} negative gaps are flagged rather than deleted.
        </p>
        <button
          onClick={() => api.downloadCsv(filters, false)}
          className="mt-3 flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface border border-border text-xs text-slate-200 hover:border-slate-500"
        >
          <Download className="w-3.5 h-3.5" />
          Download cleaned catalogue
        </button>
      </Card>
    </div>
  )
}

function DescriptiveView({ filters }) {
  const [freqCol, setFreqCol] = useState('rating')
  const [data, setData] = useState(null)
  useEffect(() => {
    let active = true
    api.getDescriptive({ filters, freq_col: freqCol }).then((res) => { if (active) setData(res) })
    return () => { active = false }
  }, [filters, freqCol])
  if (!data) return <Loading />
  if (!data.selected_count) return <Empty />
  const cols = data.summary.length ? Object.keys(data.summary[0]) : []
  return (
    <div className="space-y-4">
      <Card title="Descriptive statistics" note="Sample variance and standard deviation use ddof=1; missing values excluded per variable.">
        <DataTable columns={cols} rows={data.summary} />
      </Card>
      <Card title={`Frequency of ${freqCol.replace('_', ' ')}`}>
        <select
          value={freqCol}
          onChange={(e) => setFreqCol(e.target.value)}
          className="mb-3 px-2.5 py-1.5 rounded-lg bg-surface border border-border text-xs text-slate-100"
        >
          {['type', 'rating', 'primary_country', 'primary_region', 'release_year', 'tv_seasons'].map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <HorizontalBar data={data.frequency} nameKey="label" color={PALETTE[1]} height={340} />
      </Card>
    </div>
  )
}

function UnivariateView({ filters, meta }) {
  const [column, setColumn] = useState('movie_minutes')
  const [data, setData] = useState(null)
  useEffect(() => {
    let active = true
    api.getUnivariate({ filters, column }).then((res) => { if (active) setData(res) })
    return () => { active = false }
  }, [filters, column])

  return (
    <div className="space-y-4">
      <select
        value={column}
        onChange={(e) => setColumn(e.target.value)}
        className="px-3 py-1.5 rounded-lg bg-card border border-border text-xs text-slate-100"
      >
        {(meta?.numeric_columns || ['movie_minutes']).map((c) => <option key={c} value={c}>{c}</option>)}
      </select>
      {!data ? <Loading /> : data.empty ? <Empty text="No valid numeric observations for this variable." /> : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
            <Kpi label="Count" value={data.box.count} />
            <Kpi label="Mean" value={data.box.mean} />
            <Kpi label="Median" value={data.box.median} />
            <Kpi label="Q1 / Q3" value={`${data.box.q1} / ${data.box.q3}`} />
            <Kpi label="Std. dev." value={data.box.std} />
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <Card title="Histogram" note={`Median = ${data.box.median}; range = ${data.box.min}–${data.box.max}.`}>
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={data.histogram}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
                  <XAxis dataKey="bin" stroke="#9ca8ba" fontSize={9} interval={2} />
                  <YAxis stroke="#9ca8ba" fontSize={11} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
                  <Bar dataKey="count" fill={PALETTE[0]} />
                </BarChart>
              </ResponsiveContainer>
            </Card>
            <Card title="Kernel density estimate" note="Smoothed distribution; area under the curve approximates 1.">
              <ResponsiveContainer width="100%" height={260}>
                <AreaChart data={data.kde}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
                  <XAxis dataKey="x" stroke="#9ca8ba" fontSize={11} />
                  <YAxis stroke="#9ca8ba" fontSize={11} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
                  <Area type="monotone" dataKey="density" stroke={PALETTE[1]} fill={PALETTE[1]} fillOpacity={0.25} />
                </AreaChart>
              </ResponsiveContainer>
            </Card>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <Card title="Content type frequency">
              <HorizontalBar data={data.type_counts} nameKey="type" color={PALETTE[2]} height={180} />
            </Card>
            <Card title="Maturity rating frequency">
              <HorizontalBar data={data.rating_counts} nameKey="rating" color={PALETTE[4]} height={290} />
            </Card>
          </div>
        </>
      )}
    </div>
  )
}

function BivariateView({ filters, meta }) {
  const [xCol, setXCol] = useState('release_year')
  const [yCol, setYCol] = useState('movie_minutes')
  const [data, setData] = useState(null)
  useEffect(() => {
    let active = true
    api.getBivariate({ filters, x_col: xCol, y_col: yCol }).then((res) => { if (active) setData(res) })
    return () => { active = false }
  }, [filters, xCol, yCol])

  const numCols = meta?.numeric_columns || ['release_year', 'movie_minutes']
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-3">
        <label className="text-xs text-muted flex items-center gap-2">
          X:
          <select value={xCol} onChange={(e) => setXCol(e.target.value)} className="px-2.5 py-1.5 rounded-lg bg-card border border-border text-xs text-slate-100">
            {numCols.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </label>
        <label className="text-xs text-muted flex items-center gap-2">
          Y:
          <select value={yCol} onChange={(e) => setYCol(e.target.value)} className="px-2.5 py-1.5 rounded-lg bg-card border border-border text-xs text-slate-100">
            {numCols.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </label>
      </div>
      {!data ? <Loading /> : (
        <>
          {data.stats ? (
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
              <Kpi label="Paired n" value={data.stats.n} />
              <Kpi label="Pearson r" value={data.stats.pearson_r} />
              <Kpi label="Covariance" value={data.stats.covariance} />
              <Kpi label="OLS slope" value={data.stats.slope} />
            </div>
          ) : (
            <Empty text="Not enough paired numeric values (choose two different columns; movie minutes and TV seasons never overlap)." />
          )}
          {data.scatter.length > 0 && (
            <Card title={`${xCol} vs ${yCol}`} note="Sample of up to 400 observations. Correlation does not imply causation.">
              <ResponsiveContainer width="100%" height={300}>
                <ScatterChart>
                  <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
                  <XAxis type="number" dataKey="x" name={xCol} stroke="#9ca8ba" fontSize={11} domain={['auto', 'auto']} />
                  <YAxis type="number" dataKey="y" name={yCol} stroke="#9ca8ba" fontSize={11} domain={['auto', 'auto']} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} cursor={{ strokeDasharray: '3 3' }} />
                  <Legend />
                  <Scatter name="Movie" data={data.scatter.filter((p) => p.type === 'Movie')} fill={PALETTE[0]} />
                  <Scatter name="TV Show" data={data.scatter.filter((p) => p.type === 'TV Show')} fill={PALETTE[1]} />
                </ScatterChart>
              </ResponsiveContainer>
            </Card>
          )}
          <Card title="Rating by content type">
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={data.rating_by_type}>
                <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
                <XAxis dataKey="rating" stroke="#9ca8ba" fontSize={10} />
                <YAxis stroke="#9ca8ba" fontSize={11} />
                <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
                <Legend />
                <Bar dataKey="Movie" fill={PALETTE[0]} />
                <Bar dataKey="TV Show" fill={PALETTE[1]} />
              </BarChart>
            </ResponsiveContainer>
          </Card>
        </>
      )}
    </div>
  )
}

function MatrixCard({ title, note, fields, rows, isSigned }) {
  const maxVal = Math.max(
    ...rows.flatMap((r) => fields.map((f) => Math.abs(Number(r[f]) || 0))),
    1,
  )
  return (
    <Card title={title} note={note}>
      <div className="overflow-x-auto">
        <table className="w-full text-[11px] border-collapse">
          <thead>
            <tr>
              <th className="p-2 text-left text-muted">Field</th>
              {fields.map((f) => <th key={f} className="p-2 text-center text-muted">{f}</th>)}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.row}>
                <td className="p-2 font-medium text-slate-200 whitespace-nowrap">{r.row}</td>
                {fields.map((f) => {
                  const v = r[f]
                  return (
                    <td
                      key={f}
                      className="p-2 text-center text-white font-mono border border-canvas/50"
                      style={{ backgroundColor: heatColor(v, maxVal, isSigned) }}
                    >
                      {v === null || v === undefined ? '—' : Number(v).toFixed(2)}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  )
}

function MultivariateView({ filters }) {
  const [subset, setSubset] = useState('Movies')
  const [data, setData] = useState(null)
  useEffect(() => {
    let active = true
    api.getMultivariate({ filters, subset }).then((res) => { if (active) setData(res) })
    return () => { active = false }
  }, [filters, subset])

  return (
    <div className="space-y-4">
      <div className="flex gap-1.5">
        {['Movies', 'TV shows'].map((s) => (
          <button
            key={s}
            onClick={() => setSubset(s)}
            className={`px-3 py-1.5 rounded-lg text-xs border transition ${
              subset === s ? 'bg-accent/25 border-accent/60 text-white' : 'bg-card border-border text-slate-300'
            }`}
          >
            {s}
          </button>
        ))}
      </div>
      {!data ? <Loading /> : data.empty ? <Empty text="Not enough complete rows for this subset." /> : (
        <>
          <MatrixCard title="Pearson correlation matrix" note="Pairwise complete observations." fields={data.fields} rows={data.corr} isSigned />
          <MatrixCard title="Sample covariance matrix" note="Original units — magnitudes are not directly comparable." fields={data.fields} rows={data.cov} isSigned />
          <Card title="Top genres by content type">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={data.genres_by_type}>
                <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
                <XAxis dataKey="genre" stroke="#9ca8ba" fontSize={10} angle={-20} textAnchor="end" height={60} />
                <YAxis stroke="#9ca8ba" fontSize={11} />
                <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
                <Legend />
                <Bar dataKey="Movie" stackId="a" fill={PALETTE[0]} />
                <Bar dataKey="TV Show" stackId="a" fill={PALETTE[1]} />
              </BarChart>
            </ResponsiveContainer>
          </Card>
        </>
      )}
    </div>
  )
}

function GenreView({ filters }) {
  const [data, setData] = useState(null)
  useEffect(() => {
    let active = true
    api.getGenre(filters).then((res) => { if (active) setData(res) })
    return () => { active = false }
  }, [filters])
  if (!data) return <Loading />
  if (!data.selected_count) return <Empty />
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card title="Top 15 genres" note="Each distinct title is counted once per genre.">
          <HorizontalBar data={data.top_genres} nameKey="genre" color={PALETTE[0]} height={370} />
        </Card>
        <Card title="Top recorded genre combinations">
          <HorizontalBar data={data.combinations} nameKey="combination" color={PALETTE[2]} height={370} />
        </Card>
      </div>
      <Card title="Top genre release trends">
        <ResponsiveContainer width="100%" height={290}>
          <LineChart data={data.trends}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
            <XAxis dataKey="release_year" stroke="#9ca8ba" fontSize={11} />
            <YAxis stroke="#9ca8ba" fontSize={11} />
            <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
            <Legend />
            {data.trend_keys.map((k, i) => (
              <Line key={k} type="monotone" dataKey={k} stroke={PALETTE[i % PALETTE.length]} dot={false} strokeWidth={2} />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </Card>
    </div>
  )
}

function RatingView({ filters }) {
  const [data, setData] = useState(null)
  useEffect(() => {
    let active = true
    api.getRating(filters).then((res) => { if (active) setData(res) })
    return () => { active = false }
  }, [filters])
  if (!data) return <Loading />
  if (!data.selected_count) return <Empty />
  const maxHeat = Math.max(...data.heatmap.flatMap((r) => data.heatmap_cols.map((c) => r[c] || 0)), 1)
  return (
    <div className="space-y-4">
      <div className="bg-sky-500/10 border border-sky-500/30 text-sky-100 rounded-xl p-3 text-xs">
        Maturity ratings (TV-MA, PG-13, etc.) are age/content classifications — not IMDb scores or viewer feedback.
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card title="Rating frequency">
          <HorizontalBar data={data.counts} nameKey="rating" color={PALETTE[0]} height={320} />
        </Card>
        <Card title="Ratings by content type">
          <ResponsiveContainer width="100%" height={320}>
            <BarChart data={data.by_type}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
              <XAxis dataKey="rating" stroke="#9ca8ba" fontSize={10} />
              <YAxis stroke="#9ca8ba" fontSize={11} />
              <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
              <Legend />
              <Bar dataKey="Movie" stackId="a" fill={PALETTE[0]} />
              <Bar dataKey="TV Show" stackId="a" fill={PALETTE[1]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>
      <Card title="Maturity classification by top genres">
        <div className="overflow-x-auto">
          <table className="w-full text-[11px] border-collapse">
            <thead>
              <tr>
                <th className="p-2 text-left text-muted">Genre</th>
                {data.heatmap_cols.map((c) => <th key={c} className="p-2 text-center text-muted">{c}</th>)}
              </tr>
            </thead>
            <tbody>
              {data.heatmap.map((r) => (
                <tr key={r.genre}>
                  <td className="p-2 text-slate-200 font-medium whitespace-nowrap">{r.genre}</td>
                  {data.heatmap_cols.map((c) => (
                    <td key={c} className="p-2 text-center text-white border border-canvas/50" style={{ backgroundColor: heatColor(r[c], maxHeat) }}>
                      {r[c]}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}

function CountriesView({ filters }) {
  const [data, setData] = useState(null)
  useEffect(() => {
    let active = true
    api.getCountries(filters).then((res) => { if (active) setData(res) })
    return () => { active = false }
  }, [filters])
  if (!data) return <Loading />
  if (!data.selected_count) return <Empty />
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card title="Top 15 countries">
          <HorizontalBar data={data.top_countries} nameKey="country" color={PALETTE[0]} height={370} />
        </Card>
        <Card title="Geographic regions">
          <HorizontalBar data={data.regions} nameKey="region" color={PALETTE[1]} height={370} />
        </Card>
      </div>
      <Card title="Movies and TV shows by country (top 10)">
        <ResponsiveContainer width="100%" height={290}>
          <BarChart data={data.by_type}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
            <XAxis dataKey="country" stroke="#9ca8ba" fontSize={10} angle={-20} textAnchor="end" height={55} />
            <YAxis stroke="#9ca8ba" fontSize={11} />
            <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
            <Legend />
            <Bar dataKey="Movie" stackId="a" fill={PALETTE[0]} />
            <Bar dataKey="TV Show" stackId="a" fill={PALETTE[1]} />
          </BarChart>
        </ResponsiveContainer>
      </Card>
      <Card title="All country counts">
        <DataTable columns={['country', 'titles']} rows={data.all_countries} maxHeight="max-h-72" />
      </Card>
    </div>
  )
}

function TrendsView({ filters }) {
  const [data, setData] = useState(null)
  useEffect(() => {
    let active = true
    api.getTrends(filters).then((res) => { if (active) setData(res) })
    return () => { active = false }
  }, [filters])
  if (!data) return <Loading />
  if (!data.selected_count) return <Empty />
  return (
    <div className="space-y-4">
      <Card title="Original releases over time">
        <ResponsiveContainer width="100%" height={260}>
          <LineChart data={data.release}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
            <XAxis dataKey="year" stroke="#9ca8ba" fontSize={11} />
            <YAxis stroke="#9ca8ba" fontSize={11} />
            <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
            <Legend />
            <Line type="monotone" dataKey="Movie" stroke={PALETTE[0]} dot={false} strokeWidth={2} />
            <Line type="monotone" dataKey="TV Show" stroke={PALETTE[1]} dot={false} strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </Card>
      <Card title="Additions by year" note="2021 is an incomplete snapshot.">
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={data.added}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
            <XAxis dataKey="year" stroke="#9ca8ba" fontSize={11} />
            <YAxis stroke="#9ca8ba" fontSize={11} />
            <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
            <Legend />
            <Bar dataKey="Movie" stackId="a" fill={PALETTE[0]} />
            <Bar dataKey="TV Show" stackId="a" fill={PALETTE[1]} />
          </BarChart>
        </ResponsiveContainer>
      </Card>
      <Card title="Monthly additions & 3-month moving average">
        <ResponsiveContainer width="100%" height={260}>
          <ComposedChart data={data.monthly}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
            <XAxis dataKey="month" stroke="#9ca8ba" fontSize={10} interval="preserveStartEnd" />
            <YAxis stroke="#9ca8ba" fontSize={11} />
            <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
            <Legend />
            <Area type="monotone" dataKey="titles" name="Titles" stroke={PALETTE[0]} fill={PALETTE[0]} fillOpacity={0.2} />
            <Line type="monotone" dataKey="ma3" name="3M moving avg" stroke={PALETTE[2]} dot={false} strokeWidth={2} />
          </ComposedChart>
        </ResponsiveContainer>
      </Card>
    </div>
  )
}

function OutliersView({ filters }) {
  const [column, setColumn] = useState('movie_minutes')
  const [data, setData] = useState(null)
  useEffect(() => {
    let active = true
    api.getOutliers({ filters, column }).then((res) => { if (active) setData(res) })
    return () => { active = false }
  }, [filters, column])

  return (
    <div className="space-y-4">
      <select
        value={column}
        onChange={(e) => setColumn(e.target.value)}
        className="px-3 py-1.5 rounded-lg bg-card border border-border text-xs text-slate-100"
      >
        {['movie_minutes', 'tv_seasons', 'addition_gap_years', 'release_year', 'country_count', 'genre_count'].map((c) => (
          <option key={c} value={c}>{c}</option>
        ))}
      </select>
      {!data ? <Loading /> : data.empty ? <Empty text="No observations for this variable." /> : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            <Kpi label="IQR outliers" value={data.iqr_count} />
            <Kpi label="|Z| > 3" value={data.z_count} />
            <Kpi label="Valid records" value={data.valid_count} />
            <Kpi label="IQR fences" value={`${data.lower_fence} – ${data.upper_fence}`} />
          </div>
          <Card title="Potential anomalies by row" note="1.5 × IQR rule flags possible outliers; they are not automatically removed.">
            <ResponsiveContainer width="100%" height={280}>
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
                <XAxis type="number" dataKey="row" name="Row" stroke="#9ca8ba" fontSize={11} />
                <YAxis type="number" dataKey="value" name={column} stroke="#9ca8ba" fontSize={11} />
                <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
                <Legend />
                <Scatter name="Typical" data={data.points.filter((p) => p.flag === 'Typical')} fill={PALETTE[1]} />
                <Scatter name="Potential outlier" data={data.points.filter((p) => p.flag !== 'Typical')} fill={PALETTE[0]} />
              </ScatterChart>
            </ResponsiveContainer>
          </Card>
          <Card title="Flagged observations">
            <DataTable columns={['title', 'type', column, 'rating', 'country']} rows={data.rows} maxHeight="max-h-72" />
          </Card>
        </>
      )}
    </div>
  )
}

function ReportsView({ filters }) {
  const [data, setData] = useState(null)
  useEffect(() => {
    let active = true
    api.getReports(filters).then((res) => { if (active) setData(res) })
    return () => { active = false }
  }, [filters])
  if (!data) return <Loading />
  if (!data.selected_count) return <Empty />
  return (
    <div className="space-y-4">
      <Card title="Key insights">
        <ul className="space-y-1.5 text-xs text-slate-200 list-disc pl-5">
          {data.insights.map((line, i) => <li key={i}>{line}</li>)}
        </ul>
      </Card>
      <Card title="Recommendations">
        <p className="text-xs text-slate-300 leading-relaxed">{data.recommendations}</p>
      </Card>
      <Card title="Limitations">
        <p className="text-xs text-slate-300 leading-relaxed">{data.limitations}</p>
      </Card>
      <div className="flex flex-wrap gap-2">
        <button
          onClick={() => triggerDownload(data.markdown, 'netflix_filtered_report.md', 'text/markdown')}
          className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-accent text-white text-xs font-medium hover:bg-accent-soft"
        >
          <Download className="w-3.5 h-3.5" />
          Download Markdown report
        </button>
        <button
          onClick={() => api.downloadCsv(filters, false)}
          className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-card border border-border text-xs text-slate-200 hover:border-slate-500"
        >
          <Download className="w-3.5 h-3.5" />
          Download filtered CSV
        </button>
      </div>
    </div>
  )
}

function GuideView() {
  const units = [
    ['Unit I • Foundations of EDA', 'EDA explores distributions, quality, patterns and relationships before modelling. Identify categorical, quantitative, temporal and text features. Inspect nulls, duplicates, anomalous units and summary statistics.'],
    ['Unit II • Univariate and bivariate', 'Use frequency counts, mean, median, mode, variance, standard deviation, histogram, KDE and boxplot. Scatterplots, regression trends, correlation and covariance quantify pairwise patterns.'],
    ['Unit III • Multivariate', 'Use pair plots, correlations, group comparisons, IQR and Z-score outlier flags. Separate movie minutes from TV seasons; avoid comparing invalid units.'],
    ['Unit IV • Decision support', 'Question → inspect → clean → explore → interpret → communicate. A catalogue composition case study can guide investigation, not prove commercial performance.'],
  ]
  return (
    <div className="space-y-3">
      {units.map(([title, copy]) => (
        <Card key={title} title={title}>
          <p className="text-xs text-slate-300 leading-relaxed">{copy}</p>
        </Card>
      ))}
    </div>
  )
}
