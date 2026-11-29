const BASE = '/api'

function queryString(params) {
  const search = new URLSearchParams()
  Object.entries(params || {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      search.set(key, value)
    }
  })
  const encoded = search.toString()
  return encoded ? `?${encoded}` : ''
}

export async function apiGet(path, params) {
  const response = await fetch(`${BASE}${path}${queryString(params)}`)
  const body = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(body.detail || `Request failed with status ${response.status}`)
  }
  return body
}

export async function apiPost(path, payload) {
  const response = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  const body = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(body.detail || `Request failed with status ${response.status}`)
  }
  return body
}

export const endpoints = {
  meta: () => apiGet('/meta'),
  overview: (params) => apiGet('/overview', params),
  shipments: (params) => apiGet('/shipments', params),
  shipment: (id) => apiGet(`/shipments/${id}`),
  inventory: (params) => apiGet('/inventory', params),
  suppliers: (params) => apiGet('/suppliers', params),
  analytics: (params) => apiGet('/analytics/summary', params),
}
