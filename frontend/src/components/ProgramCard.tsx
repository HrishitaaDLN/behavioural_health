import { Link } from 'react-router-dom'
import type { MatchExplanation, Program } from '../types'

function Tag({ children, tone = 'neutral' }: { children: React.ReactNode; tone?: 'ok' | 'warn' | 'neutral' }) {
  const tones = {
    ok: 'bg-sea-soft text-sea-deep',
    warn: 'bg-sand text-warn border border-line/80',
    neutral: 'bg-mist text-ink-muted',
  }
  return (
    <span className={`inline-block text-xs px-2 py-0.5 rounded ${tones[tone]}`}>
      {children}
    </span>
  )
}

export function ProgramMeta({ program }: { program: Program }) {
  return (
    <div className="flex flex-wrap gap-1.5 mt-2">
      <Tag>
        {program.city}, {program.state}
      </Tag>
      {program.service_types.slice(0, 3).map((s) => (
        <Tag key={s}>{s}</Tag>
      ))}
      {program.languages.slice(0, 2).map((l) => (
        <Tag key={l}>{l}</Tag>
      ))}
      {program.insurance_accepted.slice(0, 2).map((i) => (
        <Tag key={i}>{i}</Tag>
      ))}
    </div>
  )
}

interface CardProps {
  match: MatchExplanation
  onSave?: () => void
  saving?: boolean
  saved?: boolean
}

export default function ProgramCard({ match, onSave, saving, saved }: CardProps) {
  const { program, rank, explanation, matched_needs, gaps, score } = match

  return (
    <article className="border-b border-line/70 py-5 animate-fade-up first:pt-0">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-baseline gap-2 flex-wrap">
            <span className="text-xs font-semibold text-sea">#{rank}</span>
            <h3 className="font-display text-lg text-ink leading-snug">
              <Link
                to={`/programs/${program.id}`}
                className="hover:text-sea transition-colors"
              >
                {program.name}
              </Link>
            </h3>
            <span className="text-xs text-ink-muted">score {score.toFixed(1)}</span>
          </div>
          <ProgramMeta program={program} />
        </div>
        {onSave && (
          <button
            type="button"
            disabled={saving || saved}
            onClick={onSave}
            className={[
              'shrink-0 text-sm px-3 py-1.5 rounded-md border transition-colors',
              saved
                ? 'bg-sea-soft text-sea-deep border-sea-soft cursor-default'
                : 'bg-sea text-white border-sea hover:bg-sea-deep disabled:opacity-60',
            ].join(' ')}
          >
            {saved ? 'Saved' : saving ? 'Saving…' : 'Save to referrals'}
          </button>
        )}
      </div>

      <p className="mt-3 text-sm text-ink leading-relaxed">{explanation}</p>

      <div className="mt-3 grid sm:grid-cols-2 gap-3">
        {matched_needs.length > 0 && (
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-ok mb-1.5">
              Matched needs
            </p>
            <div className="flex flex-wrap gap-1.5">
              {matched_needs.map((m) => (
                <Tag key={m} tone="ok">
                  {m}
                </Tag>
              ))}
            </div>
          </div>
        )}
        {gaps.length > 0 && (
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-warn mb-1.5">
              Gaps
            </p>
            <div className="flex flex-wrap gap-1.5">
              {gaps.map((g) => (
                <Tag key={g} tone="warn">
                  {g}
                </Tag>
              ))}
            </div>
          </div>
        )}
      </div>
    </article>
  )
}

export function DirectoryRow({
  program,
  onSave,
  saving,
  saved,
}: {
  program: Program
  onSave?: () => void
  saving?: boolean
  saved?: boolean
}) {
  return (
    <article className="border-b border-line/70 py-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="font-display text-base text-ink">
            <Link to={`/programs/${program.id}`} className="hover:text-sea">
              {program.name}
            </Link>
          </h3>
          <p className="text-sm text-ink-muted mt-0.5">
            {program.address}, {program.city}, {program.state} {program.zip}
          </p>
          <ProgramMeta program={program} />
        </div>
        {onSave && (
          <button
            type="button"
            disabled={saving || saved}
            onClick={onSave}
            className="shrink-0 text-sm px-3 py-1.5 rounded-md border border-sea text-sea hover:bg-sea hover:text-white disabled:opacity-60"
          >
            {saved ? 'Saved' : saving ? '…' : 'Save'}
          </button>
        )}
      </div>
    </article>
  )
}
