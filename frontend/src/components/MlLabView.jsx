import React, { useEffect, useState } from 'react'
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts'
import { Brain, Search, Sparkles, Loader2 } from 'lucide-react'
import { api } from '../api'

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

function MetricCard({ label, value, sub }) {
  return (
    <div className="bg-card border border-border rounded-xl px-4 py-3">
      <div className="text-[11px] text-muted uppercase tracking-wider font-medium">{label}</div>
      <div className="text-xl font-bold text-white mt-0.5">{value}</div>
      {sub && <div className="text-[10px] text-muted mt-0.5">{sub}</div>}
    </div>
  )
}

export default function MlLabView() {
  const [metrics, setMetrics] = useState(null)
  const [err, setErr] = useState('')

  // Recommender state
  const [recQuery, setRecQuery] = useState('Stranger Things')
  const [recResult, setRecResult] = useState(null)
  const [recLoading, setRecLoading] = useState(false)
  const [recError, setRecError] = useState('')

  // Rating classifier state
  const [rDesc, setRDesc] = useState('A young detective investigates dark crimes and a violent conspiracy in a gritty city.')
  const [rGenre, setRGenre] = useState('Crime TV Shows, TV Dramas, TV Thrillers')
  const [rType, setRType] = useState('TV Show')
  const [rRegion, setRRegion] = useState('North America')
  const [rResult, setRResult] = useState(null)
  const [rLoading, setRLoading] = useState(false)

  // Type classifier state
  const [tDesc, setTDesc] = useState('A group of friends travels across seasons of mystery, supernatural adventures, and family drama.')
  const [tGenre, setTGenre] = useState('TV Sci-Fi & Fantasy, TV Mysteries')
  const [tRating, setTRating] = useState('TV-14')
  const [tYear, setTYear] = useState(2020)
  const [tResult, setTResult] = useState(null)
  const [tLoading, setTLoading] = useState(false)

  useEffect(() => {
    api.getMlMetrics().then(setMetrics).catch((e) => setErr(e.message))
  }, [])

  const runRecommend = async (e) => {
    e?.preventDefault()
    setRecLoading(true)
    setRecError('')
    try {
      const res = await api.recommendTitles({ title: recQuery, top_n: 8 })
      setRecResult(res)
    } catch (e2) {
      setRecResult(null)
      setRecError(e2.message)
    } finally {
      setRecLoading(false)
    }
  }

  const runPredictRating = async (e) => {
    e?.preventDefault()
    setRLoading(true)
    try {
      const res = await api.predictRating({
        description: rDesc,
        listed_in: rGenre,
        type: rType,
        primary_region: rRegion,
      })
      setRResult(res)
    } finally {
      setRLoading(false)
    }
  }

  const runPredictType = async (e) => {
    e?.preventDefault()
    setTLoading(true)
    try {
      const res = await api.predictType({
        description: tDesc,
        listed_in: tGenre,
        rating: tRating,
        release_year: Number(tYear),
        country_count: 1,
        genre_count: tGenre.split(',').filter(Boolean).length || 1,
      })
      setTResult(res)
    } finally {
      setTLoading(false)
    }
  }

  if (err) {
    return (
      <div className="bg-red-500/10 border border-red-500/40 text-red-200 rounded-xl p-4 text-xs">
        Could not load ML models: {err}. Run <code className="bg-black/40 px-1 py-0.5 rounded">.\.venv\Scripts\python.exe -m ml.train_models</code> first.
      </div>
    )
  }

  if (!metrics) {
    return (
      <div className="flex items-center justify-center py-16 text-xs text-muted gap-2">
        <Loader2 className="w-4 h-4 animate-spin text-accent-soft" />
        Loading trained ML models…
      </div>
    )
  }

  return (
    <div className="space-y-5">
      {/* Summary KPIs */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        <MetricCard
          label="1. Title Recommender"
          value={`${metrics.recommender.num_titles.toLocaleString()} titles`}
          sub={`${metrics.recommender.vocab_size.toLocaleString()} TF-IDF features`}
        />
        <MetricCard
          label="2. Rating Classifier"
          value={`${(metrics.rating_classifier.accuracy * 100).toFixed(1)}% acc`}
          sub={`Macro F1: ${metrics.rating_classifier.macro_f1} • ${metrics.rating_classifier.classes.length} classes`}
        />
        <MetricCard
          label="3. Movie vs TV Classifier"
          value={`${(metrics.type_classifier.accuracy * 100).toFixed(1)}% acc`}
          sub={`Macro F1: ${metrics.type_classifier.macro_f1} • ${metrics.type_classifier.test_size} test rows`}
        />
      </div>

      {/* 1. Recommender */}
      <section className="bg-card border border-border rounded-xl p-4 space-y-3">
        <div className="flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-accent-soft" />
          <h3 className="text-sm font-semibold text-white">Content-Based Title Recommender</h3>
        </div>
        <form onSubmit={runRecommend} className="flex gap-2">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-muted absolute left-3 top-2.5" />
            <input
              value={recQuery}
              onChange={(e) => setRecQuery(e.target.value)}
              placeholder="Enter a Netflix title (e.g., Stranger Things, Inception, Narcos)"
              className="w-full pl-9 pr-3 py-2 rounded-lg bg-surface border border-border text-xs text-slate-100 placeholder:text-muted focus:outline-none focus:border-accent"
            />
          </div>
          <button
            type="submit"
            disabled={recLoading}
            className="px-4 py-2 rounded-lg bg-accent text-white text-xs font-medium hover:bg-accent-soft disabled:opacity-50"
          >
            {recLoading ? 'Finding…' : 'Recommend'}
          </button>
        </form>
        {recError && <p className="text-xs text-red-300">{recError}</p>}
        {recResult && (
          <div className="space-y-2">
            <p className="text-xs text-muted">
              Similar titles to <strong className="text-white">{recResult.matched_title}</strong>:
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
              {recResult.recommendations.map((r) => (
                <div key={r.show_id} className="bg-surface border border-border rounded-lg p-3 space-y-1">
                  <div className="flex items-start justify-between gap-2">
                    <div className="text-xs font-semibold text-white">{r.title}</div>
                    <span className="shrink-0 text-[10px] px-1.5 py-0.5 rounded bg-accent/20 text-accent-soft font-mono">
                      {r.similarity}%
                    </span>
                  </div>
                  <div className="text-[11px] text-muted">
                    {r.type} • {r.rating} • {r.release_year}
                  </div>
                  <div className="text-[11px] text-slate-300 line-clamp-2">{r.listed_in}</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* 2. Rating & 3. Type Classifiers */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <section className="bg-card border border-border rounded-xl p-4 space-y-3">
          <div className="flex items-center gap-2">
            <Brain className="w-4 h-4 text-accent-soft" />
            <h3 className="text-sm font-semibold text-white">Predict Maturity Rating</h3>
          </div>
          <form onSubmit={runPredictRating} className="space-y-2">
            <textarea
              rows={3}
              value={rDesc}
              onChange={(e) => setRDesc(e.target.value)}
              placeholder="Plot description..."
              className="w-full px-3 py-2 rounded-lg bg-surface border border-border text-xs text-slate-100 focus:outline-none focus:border-accent"
            />
            <input
              value={rGenre}
              onChange={(e) => setRGenre(e.target.value)}
              placeholder="Genres (comma-separated)"
              className="w-full px-3 py-1.5 rounded-lg bg-surface border border-border text-xs text-slate-100 focus:outline-none focus:border-accent"
            />
            <div className="grid grid-cols-2 gap-2">
              <select value={rType} onChange={(e) => setRType(e.target.value)} className="px-2 py-1.5 rounded-lg bg-surface border border-border text-xs text-slate-100">
                <option value="Movie">Movie</option>
                <option value="TV Show">TV Show</option>
              </select>
              <select value={rRegion} onChange={(e) => setRRegion(e.target.value)} className="px-2 py-1.5 rounded-lg bg-surface border border-border text-xs text-slate-100">
                {['North America', 'Asia', 'Europe', 'South America', 'Africa', 'Oceania', 'Unknown'].map((reg) => (
                  <option key={reg} value={reg}>{reg}</option>
                ))}
              </select>
            </div>
            <button type="submit" disabled={rLoading} className="w-full py-2 rounded-lg bg-accent text-white text-xs font-medium hover:bg-accent-soft disabled:opacity-50">
              {rLoading ? 'Predicting…' : 'Predict Rating'}
            </button>
          </form>
          {rResult && (
            <div className="space-y-2 pt-2 border-t border-border">
              <div className="text-xs text-muted">
                Predicted rating: <strong className="text-sm text-accent-soft">{rResult.predicted_rating}</strong>
              </div>
              <ResponsiveContainer width="100%" height={170}>
                <BarChart data={rResult.probabilities} layout="vertical" margin={{ left: 10, right: 15 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
                  <XAxis type="number" domain={[0, 100]} stroke="#9ca8ba" fontSize={10} />
                  <YAxis type="category" dataKey="rating" width={55} stroke="#9ca8ba" fontSize={10} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
                  <Bar dataKey="probability" fill="#ef6067" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>

        <section className="bg-card border border-border rounded-xl p-4 space-y-3">
          <div className="flex items-center gap-2">
            <Brain className="w-4 h-4 text-sky-400" />
            <h3 className="text-sm font-semibold text-white">Predict Movie vs TV Show</h3>
          </div>
          <form onSubmit={runPredictType} className="space-y-2">
            <textarea
              rows={3}
              value={tDesc}
              onChange={(e) => setTDesc(e.target.value)}
              placeholder="Plot description..."
              className="w-full px-3 py-2 rounded-lg bg-surface border border-border text-xs text-slate-100 focus:outline-none focus:border-accent"
            />
            <input
              value={tGenre}
              onChange={(e) => setTGenre(e.target.value)}
              placeholder="Genres (comma-separated)"
              className="w-full px-3 py-1.5 rounded-lg bg-surface border border-border text-xs text-slate-100 focus:outline-none focus:border-accent"
            />
            <div className="grid grid-cols-2 gap-2">
              <input value={tRating} onChange={(e) => setTRating(e.target.value)} placeholder="Rating (e.g. TV-MA)" className="px-2 py-1.5 rounded-lg bg-surface border border-border text-xs text-slate-100" />
              <input type="number" value={tYear} onChange={(e) => setTYear(e.target.value)} placeholder="Release year" className="px-2 py-1.5 rounded-lg bg-surface border border-border text-xs text-slate-100" />
            </div>
            <button type="submit" disabled={tLoading} className="w-full py-2 rounded-lg bg-sky-500 text-white text-xs font-medium hover:bg-sky-400 disabled:opacity-50">
              {tLoading ? 'Predicting…' : 'Predict Type'}
            </button>
          </form>
          {tResult && (
            <div className="space-y-2 pt-2 border-t border-border">
              <div className="text-xs text-muted">
                Predicted type: <strong className="text-sm text-sky-300">{tResult.predicted_type}</strong>
              </div>
              <ResponsiveContainer width="100%" height={120}>
                <BarChart data={tResult.probabilities} layout="vertical" margin={{ left: 10, right: 15 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#2d333f" />
                  <XAxis type="number" domain={[0, 100]} stroke="#9ca8ba" fontSize={10} />
                  <YAxis type="category" dataKey="type" width={60} stroke="#9ca8ba" fontSize={10} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} itemStyle={TOOLTIP_ITEM_STYLE} labelStyle={TOOLTIP_LABEL_STYLE} />
                  <Bar dataKey="probability" fill="#80b9df" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>
      </div>
    </div>
  )
}
