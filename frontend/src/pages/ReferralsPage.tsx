import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { deleteReferral, getFilterOptions, listReferrals } from '../api'
import type { Referral } from '../types'

export default function ReferralsPage() {
  const [refs, setRefs] = useState<Referral[]>([])
  const [clientName, setClientName] = useState('Alex Rivera (synthetic)')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [removing, setRemoving] = useState<number | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const meta = await getFilterOptions()
      setClientName(meta.default_client.name)
      const data = await listReferrals(meta.default_client.id)
      setRefs(data)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load referrals')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const onRemove = async (id: number) => {
    setRemoving(id)
    try {
      await deleteReferral(id)
      setRefs((prev) => prev.filter((r) => r.id !== id))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Remove failed')
    } finally {
      setRemoving(null)
    }
  }

  return (
    <div>
      <h1 className="font-display text-3xl text-ink">Referral shortlist</h1>
      <p className="mt-2 text-sm text-ink-muted">
        Synthetic client: <span className="text-ink">{clientName}</span>. No real
        PHI is stored.
      </p>

      {loading && (
        <p className="mt-6 text-ink-muted animate-pulse-soft">Loading…</p>
      )}
      {error && (
        <p className="mt-4 text-sm text-coral" role="alert">
          {error}
        </p>
      )}

      {!loading && refs.length === 0 && (
        <p className="mt-8 text-ink-muted">
          No programs saved yet.{' '}
          <Link to="/" className="text-sea hover:underline">
            Run a match
          </Link>{' '}
          and save results here.
        </p>
      )}

      <ul className="mt-6 bg-white/60 border border-line/80 rounded-lg divide-y divide-line/70">
        {refs.map((r) => (
          <li key={r.id} className="px-4 sm:px-5 py-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="font-display text-lg text-ink">
                  {r.program ? (
                    <Link
                      to={`/programs/${r.program_id}`}
                      className="hover:text-sea"
                    >
                      {r.program.name}
                    </Link>
                  ) : (
                    `Program #${r.program_id}`
                  )}
                </h2>
                {r.program && (
                  <p className="text-sm text-ink-muted mt-0.5">
                    {r.program.city}, {r.program.state} ·{' '}
                    {r.program.service_types.slice(0, 3).join(', ')}
                  </p>
                )}
                {r.match_explanation && (
                  <p className="mt-2 text-sm text-ink leading-relaxed">
                    {r.match_explanation}
                  </p>
                )}
                {r.query_text && (
                  <p className="mt-2 text-xs text-ink-muted">
                    From query: “{r.query_text}”
                  </p>
                )}
              </div>
              <button
                type="button"
                onClick={() => onRemove(r.id)}
                disabled={removing === r.id}
                className="text-sm px-3 py-1.5 rounded-md border border-line text-ink-muted hover:border-coral hover:text-coral disabled:opacity-60"
              >
                {removing === r.id ? 'Removing…' : 'Remove'}
              </button>
            </div>
          </li>
        ))}
      </ul>
    </div>
  )
}
