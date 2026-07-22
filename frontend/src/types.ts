export interface Program {
  id: number
  name: string
  description: string
  address: string
  city: string
  state: string
  zip: string
  service_types: string[]
  populations_served: string[]
  substances_treated: string[]
  insurance_accepted: string[]
  languages: string[]
  hours: string
  phone: string
  email: string
  website?: string | null
  notes?: string | null
  created_at?: string | null
}

export interface MatchFilters {
  location_city?: string | null
  location_state?: string | null
  service_types?: string[]
  substances?: string[]
  insurance?: string[]
  languages?: string[]
  populations?: string[]
}

export interface MatchExplanation {
  program: Program
  rank: number
  score: number
  explanation: string
  matched_needs: string[]
  gaps: string[]
}

export interface MatchResponse {
  query: string
  parsed_filters: Record<string, unknown>
  clarifying_question?: string | null
  matches: MatchExplanation[]
  message?: string | null
}

export interface Referral {
  id: number
  client_id: string
  client_name: string
  program_id: number
  program?: Program | null
  query_text?: string | null
  match_explanation?: string | null
  matched_needs?: string[] | null
  gaps?: string[] | null
  notes?: string | null
  created_at?: string | null
}

export interface FilterOptions {
  states: string[]
  service_types: string[]
  insurance: string[]
  languages: string[]
  substances: string[]
  populations: string[]
  default_client: { id: string; name: string }
}

export interface SearchState {
  query: string
  filters: MatchFilters
  result: MatchResponse | null
}
