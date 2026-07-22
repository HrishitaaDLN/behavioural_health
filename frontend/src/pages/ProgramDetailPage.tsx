import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getProgram, saveReferral } from '../api'
import { ProgramMeta } from '../components/ProgramCard'
import type { Program } from '../types'

export default function ProgramDetailPage() {
  const { id } = useParams()
  const [program, setProgram] = useState<Program | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [saved, setSaved] = useState(false)
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    const pid = Number(id)
    if (!pid) {
      setError('Invalid program id')
      setLoading(false)
      return
    }
    setLoading(true)
    getProgram(pid)
      .then(setProgram)
      .catch((e) => setError(e instanceof Error ? e.message : 'Not found'))
      .finally(() => setLoading(false))
  }, [id])

  const onSave = async () => {
    if (!program) return
    setSaving(true)
    try {
      await saveReferral({ program_id: program.id })
      setSaved(true)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Save failed')
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return <p className="text-ink-muted animate-pulse-soft">Loading program…</p>
  }
  if (error && !program) {
    return (
      <div>
        <Link to="/directory" className="text-sm text-sea hover:underline">
          ← Directory
        </Link>
        <p className="mt-4 text-coral">{error}</p>
      </div>
    )
  }
  if (!program) return null

  const sections: { label: string; items: string[] }[] = [
    { label: 'Services', items: program.service_types },
    { label: 'Populations served', items: program.populations_served },
    { label: 'Substances treated', items: program.substances_treated },
    { label: 'Insurance accepted', items: program.insurance_accepted },
    { label: 'Languages', items: program.languages },
  ]

  return (
    <div className="max-w-3xl animate-fade-up">
      <Link to="/directory" className="text-sm text-sea hover:underline">
        ← Directory
      </Link>
      <div className="mt-3 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="font-display text-3xl text-ink leading-tight">
            {program.name}
          </h1>
          <ProgramMeta program={program} />
        </div>
        <button
          type="button"
          onClick={onSave}
          disabled={saving || saved}
          className="bg-sea text-white text-sm px-4 py-2 rounded-md hover:bg-sea-deep disabled:opacity-60"
        >
          {saved ? 'Saved to shortlist' : saving ? 'Saving…' : 'Save to referrals'}
        </button>
      </div>

      <p className="mt-6 text-ink leading-relaxed whitespace-pre-wrap">
        {program.description}
      </p>

      <dl className="mt-8 grid sm:grid-cols-2 gap-4 text-sm">
        <div>
          <dt className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
            Address
          </dt>
          <dd className="mt-1">
            {program.address}
            <br />
            {program.city}, {program.state} {program.zip}
          </dd>
        </div>
        <div>
          <dt className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
            Hours
          </dt>
          <dd className="mt-1">{program.hours}</dd>
        </div>
        <div>
          <dt className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
            Contact
          </dt>
          <dd className="mt-1">
            {program.phone}
            <br />
            {program.email}
            {program.website && (
              <>
                <br />
                <a
                  href={program.website}
                  className="text-sea hover:underline"
                  target="_blank"
                  rel="noreferrer"
                >
                  Website
                </a>
              </>
            )}
          </dd>
        </div>
        {program.notes && (
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
              Notes
            </dt>
            <dd className="mt-1">{program.notes}</dd>
          </div>
        )}
      </dl>

      <div className="mt-8 space-y-4">
        {sections.map((s) => (
          <div key={s.label}>
            <h2 className="text-xs font-semibold uppercase tracking-wide text-ink-muted mb-1.5">
              {s.label}
            </h2>
            <div className="flex flex-wrap gap-1.5">
              {s.items.map((item) => (
                <span
                  key={item}
                  className="text-xs px-2 py-0.5 rounded bg-mist text-ink-muted"
                >
                  {item}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
