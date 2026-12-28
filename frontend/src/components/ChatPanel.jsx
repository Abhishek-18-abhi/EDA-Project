import React, { useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import { Send, Sparkles, Trash2, Download, ChevronDown, ChevronUp, Loader2 } from 'lucide-react'
import { api, triggerDownload } from '../api'

const SUGGESTIONS = [
  'Compare Movies and TV Shows',
  'Which country has the most titles?',
  'Compare India and United States',
  'Show a histogram of movie durations',
  'Average movie duration',
  'How many distinct genres?',
  'Show titles added by year',
  'Show missing values',
  'Detect duration outliers',
  'Business recommendations',
]

export default function ChatPanel({ filters, activePage, apiKey, model }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [showSuggestions, setShowSuggestions] = useState(true)
  const endRef = useRef(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  const send = async (text) => {
    const q = (text ?? input).trim()
    if (!q || loading) return
    setInput('')
    setShowSuggestions(false)
    setLoading(true)
    const history = messages.map((m) => m.question)
    try {
      const res = await api.sendChat({
        question: q,
        filters,
        history,
        api_key: apiKey,
        model,
        page: activePage,
      })
      setMessages((prev) => [...prev, res])
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          question: q,
          text: `Error reaching backend API: ${err.message}`,
          provider: 'System error',
          scope: activePage,
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  const exportTranscript = () => {
    const text = messages
      .map(
        (m) =>
          `USER: ${m.question}\nASSISTANT: ${m.text}\nProvider: ${m.provider}\n${m.scope || ''}`,
      )
      .join('\n\n---\n\n')
    triggerDownload(text, 'netflix_chat.txt', 'text/plain')
  }

  return (
    <aside className="w-[380px] xl:w-[420px] shrink-0 h-screen sticky top-0 bg-surface border-l border-border flex flex-col">
      {/* Header */}
      <div className="px-4 py-3.5 border-b border-border flex items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-1.5">
            <Sparkles className="w-4 h-4 text-accent-soft" />
            <h2 className="text-sm font-bold text-white tracking-tight">AI Data Analyst</h2>
          </div>
          <p className="text-[11px] text-muted mt-0.5">
            Powered by Gemini AI • Active filters apply
          </p>
        </div>
        <div className="flex items-center gap-1">
          {messages.length > 0 && (
            <>
              <button
                type="button"
                title="Export chat"
                onClick={exportTranscript}
                className="p-1.5 rounded-lg bg-card border border-border text-muted hover:text-white transition"
              >
                <Download className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                title="Clear chat"
                onClick={() => {
                  setMessages([])
                  setShowSuggestions(true)
                }}
                className="p-1.5 rounded-lg bg-card border border-border text-muted hover:text-accent-soft transition"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </>
          )}
        </div>
      </div>

      {/* Scrollable thread */}
      <div className="flex-1 overflow-y-auto px-3.5 py-3 space-y-4">
        {messages.length === 0 && (
          <div className="rounded-xl bg-card border border-border p-3.5 text-xs text-slate-300 leading-relaxed">
            Ask a question in natural language. I will calculate the answer from the real dataset, explain what it means, and show supporting tables, SQL, and charts. Active dashboard filters apply to every answer.
          </div>
        )}

        {messages.map((m, idx) => (
          <ChatMessage key={idx} msg={m} index={idx} />
        ))}

        {loading && (
          <div className="flex items-center gap-2 text-xs text-muted px-3 py-2 rounded-xl bg-card border border-border">
            <Loader2 className="w-3.5 h-3.5 animate-spin text-accent-soft" />
            Analyzing the dataset…
          </div>
        )}
        <div ref={endRef} />
      </div>

      {/* Suggestions + Input */}
      <div className="border-t border-border p-3 space-y-2.5 bg-surface">
        <div>
          <button
            type="button"
            onClick={() => setShowSuggestions((v) => !v)}
            className="w-full flex items-center justify-between text-[11px] font-medium text-muted hover:text-slate-200 transition"
          >
            <span>Try a question</span>
            {showSuggestions ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronUp className="w-3.5 h-3.5" />}
          </button>
          {showSuggestions && (
            <div className="mt-2 flex flex-wrap gap-1.5 max-h-28 overflow-y-auto pr-1">
              {SUGGESTIONS.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => send(q)}
                  className="text-left text-[11px] px-2.5 py-1 rounded-full bg-card border border-border text-slate-200 hover:border-accent/60 hover:text-white transition"
                >
                  {q}
                </button>
              ))}
            </div>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault()
            send()
          }}
          className="flex items-center gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            maxLength={1200}
            placeholder="Ask about the dataset…"
            className="flex-1 px-3 py-2 rounded-xl bg-card border border-border text-xs text-slate-100 placeholder:text-muted focus:outline-none focus:border-accent"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="p-2 rounded-xl bg-accent text-white hover:bg-accent-soft disabled:opacity-40 disabled:cursor-not-allowed transition"
            title="Send question"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </aside>
  )
}

function ChatMessage({ msg, index }) {
  const [showTable, setShowTable] = useState(msg.table?.rows?.length <= 6)
  const [showSql, setShowSql] = useState(false)

  const downloadPng = () => {
    const a = document.createElement('a')
    a.href = `data:image/png;base64,${msg.image_base64}`
    a.download = `analysis_chart_${index + 1}.png`
    a.click()
  }

  return (
    <div className="space-y-2">
      {/* User */}
      <div className="flex justify-end">
        <div className="max-w-[88%] px-3 py-2 rounded-2xl rounded-tr-sm bg-accent/20 border border-accent/40 text-xs text-white">
          {msg.question}
        </div>
      </div>

      {/* Assistant */}
      <div className="px-3 py-2.5 rounded-2xl rounded-tl-sm bg-card border border-border space-y-2.5">
        <div className="text-[10px] text-muted flex items-center justify-between gap-2">
          <span className="font-semibold text-accent-soft">{msg.provider}</span>
          <span className="truncate">{msg.scope}</span>
        </div>

        <div className="text-xs text-slate-200 leading-relaxed chat-md">
          <ReactMarkdown>{msg.text}</ReactMarkdown>
        </div>

        {msg.image_base64 && (
          <div className="space-y-1.5">
            <img
              src={`data:image/png;base64,${msg.image_base64}`}
              alt={msg.title || 'Analysis chart'}
              className="w-full rounded-lg border border-border bg-white/5"
            />
            <button
              type="button"
              onClick={downloadPng}
              className="flex items-center gap-1 text-[11px] text-slate-300 hover:text-white transition"
            >
              <Download className="w-3 h-3" />
              Save graph (PNG)
            </button>
          </div>
        )}

        {msg.table && (
          <div className="border border-border rounded-lg overflow-hidden">
            <button
              type="button"
              onClick={() => setShowTable((v) => !v)}
              className="w-full flex items-center justify-between px-2.5 py-1.5 bg-surface text-[11px] text-slate-200 hover:text-white"
            >
              <span>Result data ({msg.table.rows.length} rows)</span>
              {showTable ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            </button>
            {showTable && (
              <div className="max-h-56 overflow-auto">
                <table className="w-full text-[11px] text-left">
                  <thead className="bg-surface/80 sticky top-0 text-muted">
                    <tr>
                      {msg.table.columns.map((c) => (
                        <th key={c} className="px-2 py-1 font-medium whitespace-nowrap border-b border-border">
                          {c}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {msg.table.rows.map((row, i) => (
                      <tr key={i} className="border-b border-border/50 hover:bg-surface/40">
                        {msg.table.columns.map((c) => (
                          <td key={c} className="px-2 py-1 text-slate-200 whitespace-nowrap">
                            {row[c] === null || row[c] === undefined ? '—' : String(row[c])}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <div className="px-2.5 py-1 bg-surface border-t border-border">
              <button
                type="button"
                onClick={() => triggerDownload(msg.table.csv, `analysis_table_${index + 1}.csv`, 'text/csv')}
                className="flex items-center gap-1 text-[10px] text-muted hover:text-white transition"
              >
                <Download className="w-3 h-3" />
                Save table (CSV)
              </button>
            </div>
          </div>
        )}

        {msg.sql && (
          <div className="border border-border rounded-lg overflow-hidden">
            <button
              type="button"
              onClick={() => setShowSql((v) => !v)}
              className="w-full flex items-center justify-between px-2.5 py-1.5 bg-surface text-[11px] text-muted hover:text-slate-200"
            >
              <span>Executed SQL</span>
              {showSql ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            </button>
            {showSql && (
              <pre className="p-2.5 text-[10px] text-emerald-300 bg-[#0d1016] overflow-x-auto whitespace-pre-wrap">
                {msg.sql}
              </pre>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
