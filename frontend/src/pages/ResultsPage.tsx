import { useState } from 'react'
import { Link, Navigate } from 'react-router-dom'
import { saveReferral } from '../api'
import ProgramCard from '../components/ProgramCard'
import type { SearchState } from '../types'

interface Props {
  search: SearchState
}

export default function ResultsPage({ search }: Props) {
  const [savingId, setSavingId] = useState<number | null>(null)
  const [savedIds, setSavedIds] = useState<Set<number>>(new Set())
  const [toast, setToast] = useState<string | null>(null)

  if (!search.result) {
    return <Navigate to="/" replace />
  }

  const { result, query } = search
  const parsed = result.parsed_filters || {}

  const handleSave = async (programId: number, match: (typeof result.matches)[0]) => {
    setSavingId(programId)
    setToast(null)
    try {
      await saveReferral({
        program_id: programId,
        query_text: query,
        match_explanation: match.explanation,
        matched_needs: match.matched_needs,
        gaps: match.gaps,
      })
      setSavedIds((prev) => new Set(prev).add(programId))
      setToast('Saved to referral shortlist')
    } catch (err) {
      setToast(err instanceof Error ? err.message : 'Could not save referral')
    } finally {
      setSavingId(null)
    }
  }

  return (
    <div>
      <div className="flex flex-wrap items-end justify-between gap-3 mb-6">
        <div>
          <Link to="/" className="text-sm text-sea hover:underline">
            ← New search
          </Link>
          <h1 className="font-display text-2xl sm:text-3xl text-ink mt-2">
            Matching programs
          </h1>
          <p className="text-sm text-ink-muted mt-1 max-w-2xl">“{query}”</p>
        </div>
        <Link
          to="/referrals"
          className="text-sm font-medium text-sea hover:underline"
        >
          View shortlist →
        </Link>
      </div>

      {(result.message || result.clarifying_question) && (
        <div className="mb-5 rounded-md border border-line bg-sand/80 px-4 py-3 text-sm text-ink">
          {result.message || result.clarifying_question}
        </div>
      )}

      <details className="mb-6 text-sm">
        <summary className="cursor-pointer text-ink-muted hover:text-ink">
          Parsed filters used
        </summary>
        <pre className="mt-2 overflow-x-auto rounded-md bg-white/80 border border-line p-3 text-xs text-ink-muted">
          {JSON.stringify(parsed, null, 2)}
        </pre>
      </details>

      {result.matches.length === 0 ? (
        <p className="text-ink-muted">
          No strong matches. Broaden location, insurance, or language and try
          again.
        </p>
      ) : (
        <div className="bg-white/60 border border-line/80 rounded-lg px-4 sm:px-6">
          {result.matches.map((m) => (
            <ProgramCard
              key={m.program.id}
              match={m}
              saving={savingId === m.program.id}
              saved={savedIds.has(m.program.id)}
              onSave={() => handleSave(m.program.id, m)}
            />
          ))}
        </div>
      )}

      {toast && (
        <p className="mt-4 text-sm text-sea" role="status">
          {toast}
        </p>
      )}
    </div>
  )
}
