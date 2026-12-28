const BASE = ''

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  })
  if (!res.ok) {
    const text = await res.text().catch(() => '')
    throw new Error(text || `Request failed (${res.status})`)
  }
  return res.json()
}

export const api = {
  getMeta: () => request('/api/meta'),
  getQuality: () => request('/api/quality'),
  getOverview: (filters) =>
    request('/api/overview', { method: 'POST', body: JSON.stringify(filters) }),
  getExplorer: (payload) =>
    request('/api/explorer', { method: 'POST', body: JSON.stringify(payload) }),
  getDescriptive: (payload) =>
    request('/api/descriptive', { method: 'POST', body: JSON.stringify(payload) }),
  getUnivariate: (payload) =>
    request('/api/univariate', { method: 'POST', body: JSON.stringify(payload) }),
  getBivariate: (payload) =>
    request('/api/bivariate', { method: 'POST', body: JSON.stringify(payload) }),
  getMultivariate: (payload) =>
    request('/api/multivariate', { method: 'POST', body: JSON.stringify(payload) }),
  getGenre: (filters) =>
    request('/api/genre', { method: 'POST', body: JSON.stringify(filters) }),
  getRating: (filters) =>
    request('/api/rating', { method: 'POST', body: JSON.stringify(filters) }),
  getCountries: (filters) =>
    request('/api/countries', { method: 'POST', body: JSON.stringify(filters) }),
  getTrends: (filters) =>
    request('/api/trends', { method: 'POST', body: JSON.stringify(filters) }),
  getOutliers: (payload) =>
    request('/api/outliers', { method: 'POST', body: JSON.stringify(payload) }),
  getReports: (filters) =>
    request('/api/reports', { method: 'POST', body: JSON.stringify(filters) }),
  sendChat: (payload) =>
    request('/api/chat', { method: 'POST', body: JSON.stringify(payload) }),
  getMlMetrics: () => request('/api/ml/metrics'),
  recommendTitles: (payload) =>
    request('/api/ml/recommend', { method: 'POST', body: JSON.stringify(payload) }),
  predictRating: (payload) =>
    request('/api/ml/predict-rating', { method: 'POST', body: JSON.stringify(payload) }),
  predictType: (payload) =>
    request('/api/ml/predict-type', { method: 'POST', body: JSON.stringify(payload) }),
  downloadCsv: async (filters, rawMode = false) => {
    const res = await fetch(`${BASE}/api/export/csv?raw_mode=${rawMode}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(filters),
    })
    if (!res.ok) throw new Error('Download failed')
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = rawMode ? 'netflix_original.csv' : 'netflix_filtered.csv'
    a.click()
    URL.revokeObjectURL(url)
  },
}

export function triggerDownload(content, filename, mime = 'text/plain') {
  const blob = new Blob([content], { type: mime })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}
