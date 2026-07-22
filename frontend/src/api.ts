import type {
  FilterOptions,
  MatchFilters,
  MatchResponse,
  Program,
  Referral,
} from './types'

const BASE = '/api'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || `Request failed (${res.status})`)
  }
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}

export function matchPrograms(
  query: string,
  filters?: MatchFilters,
  top_k = 8,
): Promise<MatchResponse> {
  return request<MatchResponse>('/match', {
    method: 'POST',
    body: JSON.stringify({ query, filters: filters || null, top_k }),
  })
}

export function listPrograms(params: Record<string, string | undefined> = {}) {
  const qs = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v) qs.set(k, v)
  })
  const q = qs.toString()
  return request<{ total: number; programs: Program[] }>(
    `/programs${q ? `?${q}` : ''}`,
  )
}

export function getProgram(id: number) {
  return request<Program>(`/programs/${id}`)
}

export function listReferrals(clientId?: string) {
  const q = clientId ? `?client_id=${encodeURIComponent(clientId)}` : ''
  return request<Referral[]>(`/referrals${q}`)
}

export function saveReferral(body: {
  program_id: number
  client_id?: string
  client_name?: string
  query_text?: string
  match_explanation?: string
  matched_needs?: string[]
  gaps?: string[]
  notes?: string
}) {
  return request<Referral>('/referrals', {
    method: 'POST',
    body: JSON.stringify(body),
  })
}

export function deleteReferral(id: number) {
  return request<void>(`/referrals/${id}`, { method: 'DELETE' })
}

export function getFilterOptions() {
  return request<FilterOptions>('/meta/filters')
}
