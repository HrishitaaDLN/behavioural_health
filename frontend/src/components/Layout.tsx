import { NavLink, Outlet } from 'react-router-dom'

const linkClass = ({ isActive }: { isActive: boolean }) =>
  [
    'px-3 py-2 text-sm font-medium transition-colors rounded-md',
    isActive
      ? 'bg-sea text-white'
      : 'text-ink-muted hover:text-ink hover:bg-sea-soft/60',
  ].join(' ')

export default function Layout() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-line/70 bg-white/70 backdrop-blur-md sticky top-0 z-20">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-baseline gap-3">
            <span className="font-display text-xl sm:text-2xl text-sea tracking-tight">
              Referral Matcher
            </span>
            <span className="hidden sm:inline text-xs text-ink-muted">
              Staff resource routing
            </span>
          </div>
          <nav className="flex flex-wrap gap-1">
            <NavLink to="/" end className={linkClass}>
              Match
            </NavLink>
            <NavLink to="/directory" className={linkClass}>
              Directory
            </NavLink>
            <NavLink to="/referrals" className={linkClass}>
              Shortlist
            </NavLink>
          </nav>
        </div>
      </header>

      <main className="flex-1 mx-auto w-full max-w-6xl px-4 sm:px-6 py-8">
        <Outlet />
      </main>

      <footer className="border-t border-line/60 bg-white/50">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 py-4 text-xs text-ink-muted leading-relaxed">
          Operational tool for behavioral health staff. Routes to treatment
          resources only — does not diagnose, assess risk, or give clinical
          advice. All client and directory data in this demo is synthetic.
        </div>
      </footer>
    </div>
  )
}
