import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  ChevronDown,
  GraduationCap,
  History,
  LayoutDashboard,
  LifeBuoy,
  ListChecks,
  LogOut,
  Menu,
  QrCode,
  Radar,
  ScanSearch,
  Shield,
  ShieldCheck,
  Sparkles,
  User,
  X,
} from 'lucide-react'
import Logo from '../Logo'
import AmbientBackground from '../AmbientBackground'
import NotificationBell from '../NotificationBell'
import OnboardingTour from '../OnboardingTour'
import { Badge, Button, IconButton } from '../ui'
import { useAuth } from '../../context/AuthContext'
import { useConfig } from '../../context/ConfigContext'
import { initials } from '../../lib/format'

const ICONS = {
  LayoutDashboard,
  ScanSearch,
  QrCode,
  History,
  GraduationCap,
  ListChecks,
  Radar,
  LifeBuoy,
  Sparkles,
}

const NAV = [
  { to: '/app/dashboard', label: 'Dashboard', icon: 'LayoutDashboard' },
  { to: '/app/scanner', label: 'Link Scanner', icon: 'ScanSearch' },
  { to: '/app/assistant', label: 'AI Assistant', icon: 'Sparkles' },
  { to: '/app/qr', label: 'QR Scanner', icon: 'QrCode' },
  { to: '/app/history', label: 'Scan History', icon: 'History' },
  { to: '/app/learn', label: 'Learn Center', icon: 'GraduationCap' },
  { to: '/app/quizzes', label: 'Quizzes', icon: 'ListChecks' },
  { to: '/app/threats', label: 'Threat Watch', icon: 'Radar' },
  { to: '/app/profile/support', label: 'Support', icon: 'LifeBuoy' },
]

const DOCK = [
  { to: '/app/dashboard', label: 'Home', icon: LayoutDashboard },
  { to: '/app/scanner', label: 'Scan', icon: ScanSearch },
  { to: '/app/qr', label: 'QR', icon: QrCode },
  { to: '/app/history', label: 'History', icon: History },
]

const navItemClass = ({ isActive }) =>
  `group relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all duration-200 ${
    isActive
      ? 'nav-active text-strong'
      : 'text-slate-400 hover:bg-tint hover:text-strong'
  }`

function SidebarContent({ onNavigate }) {
  const { user, isAdmin, subscription, logout } = useAuth()
  const { config } = useConfig()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    navigate('/')
  }

  return (
    <div className="flex h-full flex-col border-r border-line bg-ink-950/70 backdrop-blur-xl">
      <div className="flex h-16 items-center border-b border-line px-4">
        <Logo to="/app/dashboard" />
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4" aria-label="Application navigation">
        <p className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-[0.22em] text-slate-500">
          Workspace
        </p>
        <ul className="space-y-1">
          {NAV.map((item) => {
            const Icon = ICONS[item.icon]
            return (
              <li key={item.to}>
                <NavLink to={item.to} onClick={onNavigate} className={navItemClass}>
                  {({ isActive }) => (
                    <>
                      <Icon
                        className={`h-4 w-4 shrink-0 transition-colors ${
                          isActive ? 'text-signal-300' : 'text-slate-500 group-hover:text-signal-300'
                        }`}
                        aria-hidden="true"
                      />
                      {item.label}
                    </>
                  )}
                </NavLink>
              </li>
            )
          })}
        </ul>

        <div className="mt-4 space-y-1 border-t border-line pt-4">
          <NavLink to="/app/notifications" onClick={onNavigate} className={navItemClass}>
            {({ isActive }) => (
              <>
                <Shield
                  className={`h-4 w-4 shrink-0 ${isActive ? 'text-signal-300' : 'text-slate-500'}`}
                  aria-hidden="true"
                />
                Notifications
              </>
            )}
          </NavLink>
          <NavLink to="/app/profile" onClick={onNavigate} className={navItemClass}>
            {({ isActive }) => (
              <>
                <User
                  className={`h-4 w-4 shrink-0 ${isActive ? 'text-signal-300' : 'text-slate-500'}`}
                  aria-hidden="true"
                />
                Profile & settings
              </>
            )}
          </NavLink>
        </div>

        {isAdmin ? (
          <div className="mt-4 rounded-xl border border-signal-500/25 bg-signal-500/[0.07] p-3">
            <p className="flex items-center gap-1.5 text-xs font-semibold text-signal-300">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              Administrator
            </p>
            <Link
              to="/admin"
              onClick={onNavigate}
              className="mt-1.5 block text-xs font-medium text-signal-200 underline decoration-signal-400/40 underline-offset-2 transition-colors hover:text-strong"
            >
              Open admin console
            </Link>
          </div>
        ) : null}

        {!subscription?.is_premium ? (
          <div className="relative mt-4 overflow-hidden rounded-2xl border border-edge bg-gradient-to-br from-signal-500/[0.12] via-tint-weak to-mint-500/[0.08] p-4">
            <div className="pointer-events-none absolute -right-6 -top-8 h-20 w-20 rounded-full bg-signal-500/20 blur-2xl" />
            <p className="relative flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-signal-300">
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              Premium
            </p>
            <p className="relative mt-1.5 text-xs leading-5 text-slate-400">
              {config.premium_enabled
                ? 'Unlock deeper inspection, AI explanations and extended history.'
                : 'Premium is being prepared. LinkGuard Free stays fully available.'}
            </p>
            <Button
              as={Link}
              to="/app/premium"
              onClick={onNavigate}
              variant="accent"
              size="sm"
              className="relative mt-3 w-full"
            >
              View plans
            </Button>
          </div>
        ) : null}
      </nav>

      <div className="border-t border-line p-3">
        <div className="flex items-center gap-3 rounded-xl px-2 py-2">
          <span className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-signal-500/30 to-mint-500/20 text-xs font-semibold text-[#fff] ring-1 ring-line">
            {initials(user?.full_name)}
          </span>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium text-strong">{user?.full_name}</p>
            <p className="truncate text-xs text-slate-500">{user?.email}</p>
          </div>
        </div>
        <Button variant="ghost" size="sm" className="mt-1 w-full justify-start" onClick={handleLogout}>
          <LogOut className="h-4 w-4" aria-hidden="true" />
          Sign out
        </Button>
      </div>
    </div>
  )
}

export default function AppLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)
  const menuRef = useRef(null)
  const location = useLocation()
  const navigate = useNavigate()
  const { user, isAdmin, logout, subscription } = useAuth()

  const activeLabel =
    NAV.find((item) => location.pathname.startsWith(item.to))?.label ||
    (location.pathname.startsWith('/app/profile') ? 'Profile' : 'Workspace')

  useEffect(() => {
    setSidebarOpen(false)
    setMenuOpen(false)
  }, [location.pathname])

  useEffect(() => {
    if (sidebarOpen) {
      const previousOverflow = document.body.style.overflow
      const closeOnEscape = (event) => { if (event.key === 'Escape') setSidebarOpen(false) }
      document.body.style.overflow = 'hidden'
      document.addEventListener('keydown', closeOnEscape)
      return () => {
        document.body.style.overflow = previousOverflow
        document.removeEventListener('keydown', closeOnEscape)
      }
    }
    return undefined
  }, [sidebarOpen])

  useEffect(() => {
    if (!menuOpen) return undefined
    const handler = (event) => {
      if (menuRef.current && !menuRef.current.contains(event.target)) setMenuOpen(false)
    }
    document.addEventListener('mousedown', handler)
    return () => document.removeEventListener('mousedown', handler)
  }, [menuOpen])

  const handleLogout = async () => {
    await logout()
    navigate('/')
  }

  return (
    <div className="relative min-h-screen bg-ink-950">
      <AmbientBackground />
      <OnboardingTour />

      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 lg:block">
        <SidebarContent />
      </aside>

      {sidebarOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button
            type="button"
            className="absolute inset-0 bg-ink-950/80 backdrop-blur-sm"
            aria-label="Close navigation"
            onClick={() => setSidebarOpen(false)}
          />
          <div role="dialog" aria-modal="true" aria-label="Application navigation" className="relative h-[100dvh] w-72 max-w-[85vw] overflow-y-auto animate-fade-in shadow-glow">
            <div className="absolute right-3 top-4 z-10">
              <IconButton label="Close navigation" onClick={() => setSidebarOpen(false)}>
                <X className="h-4 w-4" aria-hidden="true" />
              </IconButton>
            </div>
            <SidebarContent onNavigate={() => setSidebarOpen(false)} />
          </div>
        </div>
      ) : null}

      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 border-b border-line bg-ink-950/70 backdrop-blur-xl">
          <div className="flex h-16 items-center gap-3 px-4 sm:px-6 lg:px-8">
            <button
              type="button"
              className="inline-flex h-9 w-9 items-center justify-center rounded-xl text-slate-300 transition-colors hover:bg-tint-strong hover:text-strong lg:hidden"
              aria-label="Open navigation"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="h-5 w-5" aria-hidden="true" />
            </button>
            <div className="min-w-0 flex-1">
              <p className="truncate font-display text-sm font-semibold text-strong">{activeLabel}</p>
              <p className="hidden text-xs text-slate-500 sm:block">LinkGuard workspace</p>
            </div>
            <Badge
              tone={subscription?.is_trial ? 'warning' : subscription?.is_premium ? 'success' : 'accent'}
              className="hidden sm:inline-flex"
            >
              {subscription?.is_trial
                ? `Trial · ${subscription?.days_remaining ?? 0} ${subscription?.days_remaining === 1 ? 'day' : 'days'} left`
                : subscription?.is_premium
                  ? 'Premium'
                  : 'Free plan'}
            </Badge>
            <NotificationBell />
            <div className="relative" ref={menuRef}>
              <button
                type="button"
                onClick={() => setMenuOpen((value) => !value)}
                className="flex items-center gap-2 rounded-xl px-1.5 py-1 transition-colors hover:bg-tint-strong"
                aria-expanded={menuOpen}
                aria-haspopup="menu"
              >
                <span className="flex h-8 w-8 items-center justify-center rounded-full bg-gradient-to-br from-signal-500 to-signal-700 text-xs font-semibold text-[#fff] ring-1 ring-line">
                  {initials(user?.full_name)}
                </span>
                <ChevronDown className="hidden h-4 w-4 text-slate-500 sm:block" aria-hidden="true" />
                <span className="sr-only">Account menu</span>
              </button>
              {menuOpen ? (
                <div
                  role="menu"
                  className="absolute right-0 mt-2 w-56 animate-fade-in overflow-hidden rounded-xl border border-line bg-ink-900/95 py-1 shadow-glow backdrop-blur-xl"
                >
                  <div className="border-b border-line px-3 py-2">
                    <p className="truncate text-sm font-medium text-strong">{user?.full_name}</p>
                    <p className="truncate text-xs text-slate-500">{user?.email}</p>
                  </div>
                  <Link
                    to="/app/profile"
                    className="menu-item block px-3 py-2 text-sm text-slate-300 transition-colors hover:bg-tint-strong hover:text-strong"
                    role="menuitem"
                  >
                    Profile & settings
                  </Link>
                  <Link
                    to="/app/premium"
                    className="block px-3 py-2 text-sm text-slate-300 transition-colors hover:bg-tint-strong hover:text-strong"
                    role="menuitem"
                  >
                    Premium plans
                  </Link>
                  <Link
                    to="/privacy"
                    className="block px-3 py-2 text-sm text-slate-300 transition-colors hover:bg-tint-strong hover:text-strong"
                    role="menuitem"
                  >
                    Privacy Policy
                  </Link>
                  <Link
                    to="/terms"
                    className="block px-3 py-2 text-sm text-slate-300 transition-colors hover:bg-tint-strong hover:text-strong"
                    role="menuitem"
                  >
                    Terms of Service
                  </Link>
                  {isAdmin ? (
                    <Link
                      to="/admin"
                      className="block px-3 py-2 text-sm text-slate-300 transition-colors hover:bg-tint-strong hover:text-strong"
                      role="menuitem"
                    >
                      Admin console
                    </Link>
                  ) : null}
                  <button
                    type="button"
                    role="menuitem"
                    onClick={handleLogout}
                    className="block w-full border-t border-line px-3 py-2 text-left text-sm text-red-300 transition-colors hover:bg-red-500/10 hover:text-red-200"
                  >
                    Sign out
                  </button>
                </div>
              ) : null}
            </div>
          </div>
        </header>

        <main className="mx-auto min-w-0 w-full max-w-6xl px-4 pb-[calc(7rem+env(safe-area-inset-bottom))] pt-6 sm:px-6 sm:py-8 lg:px-8 lg:pb-8">
          <div key={location.pathname} className="page-transition">
            <Outlet />
          </div>
        </main>
      </div>

      <nav
        aria-label="Quick navigation"
        className="fixed inset-x-0 bottom-0 z-30 border-t border-line bg-ink-950/85 pb-[env(safe-area-inset-bottom)] backdrop-blur-xl lg:hidden"
      >
        <ul className="grid grid-cols-4">
          {DOCK.map((item) => {
            const Icon = item.icon
            return (
              <li key={item.to}>
                <NavLink
                  to={item.to}
                  className={({ isActive }) =>
                    `flex min-h-14 flex-col items-center justify-center gap-1 py-2 text-xs font-medium transition-colors ${
                      isActive ? 'text-signal-300' : 'text-slate-500'
                    }`
                  }
                >
                  {({ isActive }) => (
                    <>
                      <Icon
                        className={`h-5 w-5 ${isActive ? 'drop-shadow-[0_0_8px_rgba(56,189,248,0.7)]' : ''}`}
                        aria-hidden="true"
                      />
                      {item.label}
                    </>
                  )}
                </NavLink>
              </li>
            )
          })}
        </ul>
      </nav>
    </div>
  )
}
