import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { getFilterOptions, matchPrograms } from '../api'
import FilterControls from '../components/FilterControls'
import type { FilterOptions, MatchFilters, SearchState } from '../types'

interface Props {
  search: SearchState
  setSearch: React.Dispatch<React.SetStateAction<SearchState>>
}

const EXAMPLES = [
  'Spanish-speaking outpatient in Chicago that takes Medicaid and treats opioid use disorder',
  'Residential treatment for a veteran in Detroit with alcohol use, Tricare',
  'Intensive outpatient for adolescents in Milwaukee with cannabis use',
]

export default function SearchPage({ search, setSearch }: Props) {
  const navigate = useNavigate()
  const [options, setOptions] = useState<FilterOptions | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showFilters, setShowFilters] = useState(false)

  useEffect(() => {
    getFilterOptions()
      .then(setOptions)
      .catch(() => setOptions(null))
  }, [])

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (search.query.trim().length < 3) {
      setError('Describe the client’s resource needs in a short sentence.')
      return
    }
    setError(null)
    setLoading(true)
    try {
      const filters: MatchFilters = { ...search.filters }
      // Drop empty arrays
      ;(
        ['service_types', 'substances', 'insurance', 'languages', 'populations'] as const
      ).forEach((k) => {
        if (!filters[k]?.length) delete filters[k]
      })
      if (!filters.location_city) delete filters.location_city
      if (!filters.location_state) delete filters.location_state

      const result = await matchPrograms(search.query.trim(), filters)
      setSearch((s) => ({ ...s, result }))
      navigate('/results')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Match request failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-3xl">
      <div className="animate-fade-up">
        <p className="text-xs font-semibold uppercase tracking-wider text-sea mb-2">
          Staff workspace
        </p>
        <h1 className="font-display text-3xl sm:text-4xl text-ink leading-tight">
          Referral Matcher
        </h1>
        <p className="mt-3 text-ink-muted text-base leading-relaxed max-w-xl">
          Describe a client’s stated resource needs in plain language. We’ll
          parse filters, search the program directory, and explain why each
          program matched — for routing only, not clinical judgment.
        </p>
      </div>

      <form onSubmit={onSubmit} className="mt-8 animate-fade-up-delay space-y-4">
        <label className="block">
          <span className="sr-only">Client needs</span>
          <textarea
            rows={4}
            value={search.query}
            onChange={(e) =>
              setSearch((s) => ({ ...s, query: e.target.value }))
            }
            placeholder="e.g. Spanish-speaking outpatient program in Chicago that takes Medicaid and treats opioid use disorder"
            className="w-full rounded-lg border border-line bg-white/90 px-4 py-3 text-base leading-relaxed shadow-sm focus:outline-none focus:ring-2 focus:ring-sea/30 focus:border-sea"
          />
        </label>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="submit"
            disabled={loading}
            className="bg-sea text-white px-5 py-2.5 rounded-md text-sm font-semibold hover:bg-sea-deep disabled:opacity-60 transition-colors"
          >
            {loading ? 'Matching…' : 'Find matching programs'}
          </button>
          <button
            type="button"
            onClick={() => setShowFilters((v) => !v)}
            className="text-sm text-sea underline-offset-2 hover:underline"
          >
            {showFilters ? 'Hide filters' : 'Optional filters'}
          </button>
        </div>

        {showFilters && (
          <div className="rounded-lg border border-line bg-white/70 p-4">
            <FilterControls
              options={options}
              filters={search.filters}
              onChange={(filters) => setSearch((s) => ({ ...s, filters }))}
            />
          </div>
        )}

        {error && (
          <p className="text-sm text-coral" role="alert">
            {error}
          </p>
        )}
      </form>

      <div className="mt-10">
        <p className="text-xs font-semibold uppercase tracking-wide text-ink-muted mb-2">
          Try an example
        </p>
        <ul className="space-y-2">
          {EXAMPLES.map((ex) => (
            <li key={ex}>
              <button
                type="button"
                className="text-left text-sm text-sea hover:underline"
                onClick={() => setSearch((s) => ({ ...s, query: ex }))}
              >
                {ex}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
