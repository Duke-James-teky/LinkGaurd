import { useEffect, useState } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom'
import { Menu, MessageCircle, ShieldCheck, X } from 'lucide-react'
import Logo from '../Logo'
import AmbientBackground from '../AmbientBackground'
import { Button } from '../ui'
import { useAuth } from '../../context/AuthContext'
import { useConfig, whatsappLink } from '../../context/ConfigContext'

const NAV = [
  { to: '/how-it-works', label: 'How it works' },
  { to: '/education', label: 'Learn Center' },
  { to: '/about', label: 'About' },
  { to: '/contact', label: 'Contact' },
]

const linkClass = ({ isActive }) =>
  `relative rounded-xl px-3 py-2 text-sm font-medium transition-colors ${
    isActive
      ? 'bg-tint-strong text-strong'
      : 'text-slate-400 hover:bg-tint hover:text-strong'
  }`

export default function PublicLayout() {
  const [menuOpen, setMenuOpen] = useState(false)
  const { session } = useAuth()
  const { config } = useConfig()
  const location = useLocation()

  useEffect(() => {
    setMenuOpen(false)
  }, [location.pathname])

  const supportHref = whatsappLink(config, 'Hello LinkGuard, I need help with the platform.')

  return (
    <div className="relative flex min-h-screen min-w-0 flex-col bg-ink-950">
      <AmbientBackground />
      <a href="#main" className="skip-link">
        Skip to content
      </a>
      <header className="sticky top-0 z-40 border-b border-line bg-ink-950/70 backdrop-blur-xl">
        <div className="container-page flex h-16 min-w-0 items-center justify-between gap-3 sm:gap-4">
          <Logo />
          <nav className="hidden items-center gap-1 sm:flex" aria-label="Main navigation">
            {NAV.map((item) => (
              <NavLink key={item.to} to={item.to} className={linkClass}>
                {item.label}
              </NavLink>
            ))}
          </nav>
          <div className="hidden items-center gap-2 sm:flex">
            {session ? (
              <Button as={Link} to="/app/dashboard" size="sm">
                Open dashboard
              </Button>
            ) : (
              <>
                <Button as={Link} to="/signin" variant="ghost" size="sm">
                  Sign in
                </Button>
                <Button as={Link} to="/register" size="sm">
                  Create free account
                </Button>
              </>
            )}
          </div>
          <button
            type="button"
            className="inline-flex h-10 w-10 items-center justify-center rounded-xl text-slate-300 transition-colors hover:bg-tint-strong hover:text-strong sm:hidden"
            aria-expanded={menuOpen}
            aria-controls="mobile-navigation"
            aria-label={menuOpen ? 'Close menu' : 'Open menu'}
            onClick={() => setMenuOpen((open) => !open)}
          >
            {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {menuOpen ? (
          <div
            id="mobile-navigation"
            className="border-t border-line bg-ink-950/95 px-4 pb-5 pt-3 backdrop-blur-xl sm:hidden"
          >
            <nav className="flex flex-col gap-0.5" aria-label="Mobile navigation">
              {NAV.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `rounded-xl px-3 py-3 text-sm font-medium ${
                      isActive ? 'bg-tint-strong text-strong' : 'text-slate-300 hover:bg-tint'
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>
            <div className="mt-3 flex flex-col gap-2 border-t border-line pt-3">
              {session ? (
                <Button as={Link} to="/app/dashboard" className="w-full">
                  Open dashboard
                </Button>
              ) : (
                <>
                  <Button as={Link} to="/register" className="w-full">
                    Create free account
                  </Button>
                  <Button as={Link} to="/signin" variant="secondary" className="w-full">
                    Sign in
                  </Button>
                </>
              )}
              {supportHref ? (
                <Button
                  as="a"
                  href={supportHref}
                  target="_blank"
                  rel="noopener noreferrer"
                  variant="ghost"
                  className="w-full"
                >
                  <MessageCircle className="h-4 w-4" aria-hidden="true" />
                  WhatsApp support
                </Button>
              ) : null}
            </div>
          </div>
        ) : null}
      </header>

      <main id="main" className="relative flex-1">
        <div key={location.pathname} className="page-transition">
          <Outlet />
        </div>
      </main>

      <footer className="relative mt-auto border-t border-line bg-ink-950/80">
        <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-signal-500/40 to-transparent" />
        <div className="container-page grid gap-10 py-12 md:grid-cols-2 lg:grid-cols-4">
          <div>
            <Logo />
            <p className="mt-4 max-w-xs text-sm leading-6 text-slate-400">
              Scan suspicious links and QR codes, understand the risks, and build safer online habits.
            </p>
            <p className="mt-4 flex items-center gap-2 text-xs text-slate-500">
              <ShieldCheck className="h-4 w-4 text-signal-400" aria-hidden="true" />
              Sandboxed link checks
            </p>
          </div>

          <div>
            <h2 className="text-xs font-semibold uppercase tracking-widest text-signal-400">Product</h2>
            <ul className="mt-4 space-y-2.5 text-sm text-slate-400">
              <li>
                <Link className="transition-colors hover:text-strong" to="/app/scanner">
                  Scan a link
                </Link>
              </li>
              <li>
                <Link className="transition-colors hover:text-strong" to="/app/qr">
                  QR code scanner
                </Link>
              </li>
              <li>
                <Link className="transition-colors hover:text-strong" to="/app/history">
                  Scan history
                </Link>
              </li>
              <li>
                <Link className="transition-colors hover:text-strong" to="/app/premium">
                  Premium plans
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h2 className="text-xs font-semibold uppercase tracking-widest text-signal-400">Learn</h2>
            <ul className="mt-4 space-y-2.5 text-sm text-slate-400">
              <li>
                <Link className="transition-colors hover:text-strong" to="/education">
                  Security lessons
                </Link>
              </li>
              <li>
                <Link className="transition-colors hover:text-strong" to="/app/quizzes">
                  Quizzes
                </Link>
              </li>
              <li>
                <Link className="transition-colors hover:text-strong" to="/app/threats">
                  Threat Watch
                </Link>
              </li>
              <li>
                <Link className="transition-colors hover:text-strong" to="/how-it-works">
                  How LinkGuard works
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h2 className="text-xs font-semibold uppercase tracking-widest text-signal-400">Company</h2>
            <ul className="mt-4 space-y-2.5 text-sm text-slate-400">
              <li>
                <Link className="transition-colors hover:text-strong" to="/about">
                  About LinkGuard
                </Link>
              </li>
              <li>
                <Link className="transition-colors hover:text-strong" to="/contact">
                  Contact & support
                </Link>
              </li>
                                <li>
                    <Link className="transition-colors hover:text-strong" to="/privacy">
                      Privacy Policy
                    </Link>
                  </li>
                  <li>
                    <Link className="transition-colors hover:text-strong" to="/terms">
                      Terms of Service
                    </Link>
                  </li>
                  <li>
                    <Link className="transition-colors hover:text-strong" to="/signin">
                      Sign in
                    </Link>
                  </li>
              <li>
                <Link className="transition-colors hover:text-strong" to="/register">
                  Create an account
                </Link>
              </li>
            </ul>
            {supportHref ? (
              <a
                href={supportHref}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-4 inline-flex items-center gap-2 text-sm font-medium text-signal-400 transition-colors hover:text-signal-300"
              >
                <MessageCircle className="h-4 w-4" aria-hidden="true" />
                Chat with LinkGuard Support
              </a>
            ) : null}
          </div>
        </div>
        <div className="border-t border-line">
          <div className="container-page flex flex-col gap-2 py-5 text-xs text-slate-500 sm:flex-row sm:items-center sm:justify-between">
            <p>© {new Date().getFullYear()} LinkGuard. All rights reserved.</p>
            <div className="flex flex-wrap items-center gap-4">
              <Link className="transition-colors hover:text-strong" to="/privacy">
                Privacy Policy
              </Link>
              <Link className="transition-colors hover:text-strong" to="/terms">
                Terms of Service
              </Link>
            </div>
          </div>
        </div>
      </footer>
    </div>
  )
}
