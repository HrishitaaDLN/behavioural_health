import type { MatchFilters, FilterOptions } from '../types'

interface Props {
  options: FilterOptions | null
  filters: MatchFilters
  onChange: (next: MatchFilters) => void
  compact?: boolean
}

function MultiSelect({
  label,
  values,
  selected,
  onToggle,
}: {
  label: string
  values: string[]
  selected: string[]
  onToggle: (v: string) => void
}) {
  return (
    <fieldset>
      <legend className="text-xs font-semibold uppercase tracking-wide text-ink-muted mb-2">
        {label}
      </legend>
      <div className="flex flex-wrap gap-1.5">
        {values.map((v) => {
          const on = selected.includes(v)
          return (
            <button
              key={v}
              type="button"
              onClick={() => onToggle(v)}
              className={[
                'text-xs px-2.5 py-1 rounded-md border transition-colors',
                on
                  ? 'bg-sea text-white border-sea'
                  : 'bg-white/80 border-line text-ink-muted hover:border-sea/50',
              ].join(' ')}
            >
              {v}
            </button>
          )
        })}
      </div>
    </fieldset>
  )
}

export default function FilterControls({ options, filters, onChange }: Props) {
  if (!options) {
    return (
      <div className="text-sm text-ink-muted animate-pulse-soft">
        Loading filter options…
      </div>
    )
  }

  const toggle = (key: keyof MatchFilters, value: string) => {
    const current = (filters[key] as string[] | undefined) || []
    const next = current.includes(value)
      ? current.filter((x) => x !== value)
      : [...current, value]
    onChange({ ...filters, [key]: next })
  }

  return (
    <div className="space-y-4">
      <div className="grid sm:grid-cols-2 gap-3">
        <label className="block">
          <span className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
            State
          </span>
          <select
            className="mt-1 w-full rounded-md border border-line bg-white/90 px-3 py-2 text-sm"
            value={filters.location_state || ''}
            onChange={(e) =>
              onChange({
                ...filters,
                location_state: e.target.value || null,
              })
            }
          >
            <option value="">Any state</option>
            {options.states.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </label>
        <label className="block">
          <span className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
            City
          </span>
          <input
            type="text"
            placeholder="e.g. Chicago"
            className="mt-1 w-full rounded-md border border-line bg-white/90 px-3 py-2 text-sm"
            value={filters.location_city || ''}
            onChange={(e) =>
              onChange({
                ...filters,
                location_city: e.target.value || null,
              })
            }
          />
        </label>
      </div>

      <MultiSelect
        label="Insurance"
        values={options.insurance}
        selected={filters.insurance || []}
        onToggle={(v) => toggle('insurance', v)}
      />
      <MultiSelect
        label="Language"
        values={options.languages}
        selected={filters.languages || []}
        onToggle={(v) => toggle('languages', v)}
      />
      <MultiSelect
        label="Service type"
        values={options.service_types}
        selected={filters.service_types || []}
        onToggle={(v) => toggle('service_types', v)}
      />
    </div>
  )
}
