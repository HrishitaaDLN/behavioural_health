import { useEffect, useState } from 'react'
import { getFilterOptions, listPrograms, saveReferral } from '../api'
import FilterControls from '../components/FilterControls'
import { DirectoryRow } from '../components/ProgramCard'
import type { FilterOptions, MatchFilters, Program } from '../types'

export default function DirectoryPage() {
  const [options, setOptions] = useState<FilterOptions | null>(null)
  const [filters, setFilters] = useState<MatchFilters>({})
  const [q, setQ] = useState('')
  const [programs, setPrograms] = useState<Program[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [savingId, setSavingId] = useState<number | null>(null)
  const [savedIds, setSavedIds] = useState<Set<number>>(new Set())

  useEffect(() => {
    getFilterOptions().then(setOptions).catch(() => setOptions(null))
  }, [])

  useEffect(() => {
    const t = setTimeout(() => {
      setLoading(true)
      setError(null)
      listPrograms({
        state: filters.location_state || undefined,
        city: filters.location_city || undefined,
        insurance: filters.insurance?.join(',') || undefined,
        language: filters.languages?.join(',') || undefined,
        service_type: filters.service_types?.join(',') || undefined,
        q: q || undefined,
        limit: '100',
      })
        .then((res) => {
          setPrograms(res.programs)
          setTotal(res.total)
        })
        .catch((e) => setError(e instanceof Error ? e.message : 'Load failed'))
        .finally(() => setLoading(false))
    }, 200)
    return () => clearTimeout(t)
  }, [filters, q])

  const onSave = async (id: number) => {
    setSavingId(id)
    try {
      await saveReferral({ program_id: id })
      setSavedIds((prev) => new Set(prev).add(id))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Save failed')
    } finally {
      setSavingId(null)
    }
  }

  return (
    <div>
      <h1 className="font-display text-3xl text-ink">Program directory</h1>
      <p className="mt-2 text-sm text-ink-muted">
        Browse synthetic treatment programs. Use filters to narrow the list.
      </p>

      <div className="mt-6 grid lg:grid-cols-[280px_1fr] gap-6">
        <aside className="rounded-lg border border-line bg-white/70 p-4 h-fit space-y-4">
          <label className="block">
            <span className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
              Search name / description
            </span>
            <input
              type="search"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              className="mt-1 w-full rounded-md border border-line bg-white px-3 py-2 text-sm"
              placeholder="Search…"
            />
          </label>
          <FilterControls
            options={options}
            filters={filters}
            onChange={setFilters}
          />
        </aside>

        <section>
          <p className="text-sm text-ink-muted mb-3">
            {loading ? 'Loading…' : `${total} program${total === 1 ? '' : 's'}`}
          </p>
          {error && (
            <p className="text-sm text-coral mb-3" role="alert">
              {error}
            </p>
          )}
          <div className="bg-white/60 border border-line/80 rounded-lg px-4 sm:px-5">
            {programs.map((p) => (
              <DirectoryRow
                key={p.id}
                program={p}
                saving={savingId === p.id}
                saved={savedIds.has(p.id)}
                onSave={() => onSave(p.id)}
              />
            ))}
            {!loading && programs.length === 0 && (
              <p className="py-8 text-ink-muted text-sm">No programs match.</p>
            )}
          </div>
        </section>
      </div>
    </div>
  )
}
