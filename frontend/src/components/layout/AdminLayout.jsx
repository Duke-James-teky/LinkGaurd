import { useEffect, useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  ArrowLeft,
  ClipboardList,
  CreditCard,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquare,
  Settings,
  ShieldCheck,
  Users,
  X,
} from 'lucide-react'
import Logo from '../Logo'
import AmbientBackground from '../AmbientBackground'
import NotificationBell from '../NotificationBell'
import { Badge, Button, IconButton } from '../ui'
import { useAuth } from '../../context/AuthContext'
import { initials } from '../../lib/format'

const ADMIN_NAV = [
  { to: '/admin', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/admin/users', label: 'Users', icon: Users },
  { to: '/admin/questions', label: 'Question Bank', icon: ClipboardList },
  { to: '/admin/content', label: 'Education & Threats', icon: FileText },
  { to: '/admin/feedback', label: 'Feedback Inbox', icon: MessageSquare },
  { to: '/admin/payments', label: 'Payments', icon: CreditCard },
  { to: '/admin/audit', label: 'Audit Logs', icon: ShieldCheck },
  { to: '/admin/settings', label: 'Settings', icon: Settings },
]

function AdminSidebar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    navigate('/')
  }

  return (
    <div className="flex h-full flex-col border-r border-line bg-ink-950/70 backdrop-blur-xl">
      <div className="flex h-16 items-center border-b border-line px-4">
        <Logo to="/admin" />
      </div>
      <p className="px-4 pt-4 text-[10px] font-semibold uppercase tracking-[0.22em] text-mint-400">
        Administration
      </p>
      <nav className="flex-1 overflow-y-auto px-3 py-3" aria-label="Admin navigation">
        <ul className="space-y-1">
          {ADMIN_NAV.map((item) => {
            const Icon = item.icon
            return (
              <li key={item.to}>
                <NavLink
                  to={item.to}
                  end={item.end}
                  className={({ isActive }) =>
                    `group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all duration-200 ${
                      isActive
                        ? 'nav-active text-strong'
                        : 'text-slate-400 hover:bg-tint hover:text-strong'
                    }`
                  }
                >
                  {({ isActive }) => (
                    <>
                      <Icon
                        className={`h-4 w-4 shrink-0 ${
                          isActive ? 'text-mint-300' : 'text-slate-500 group-hover:text-mint-300'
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
        <Link
          to="/app/dashboard"
          className="mt-4 flex items-center gap-2 rounded-xl px-3 py-2 text-sm text-signal-300 transition-colors hover:bg-tint hover:text-signal-200"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Back to workspace
        </Link>
      </nav>
      <div className="border-t border-line p-3">
        <div className="flex items-center gap-2 px-2 py-2 text-sm">
          <span className="flex h-8 w-8 items-center justify-center rounded-full bg-gradient-to-br from-mint-500/30 to-signal-500/20 text-xs font-semibold text-strong ring-1 ring-line">
            {initials(user?.full_name)}
          </span>
          <div className="min-w-0 flex-1">
            <p className="truncate font-medium text-strong">{user?.full_name}</p>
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

export default function AdminLayout() {
  const [open, setOpen] = useState(false)
  const location = useLocation()

  useEffect(() => {
    setOpen(false)
  }, [location.pathname])

  return (
    <div className="relative min-h-screen bg-ink-950">
      <AmbientBackground />
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 lg:block">
        <AdminSidebar />
      </aside>

      {open ? (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button
            type="button"
            className="absolute inset-0 bg-ink-950/80 backdrop-blur-sm"
            aria-label="Close admin navigation"
            onClick={() => setOpen(false)}
          />
          <div role="dialog" aria-modal="true" aria-label="Administration navigation" className="relative h-[100dvh] w-72 max-w-[85vw] overflow-y-auto animate-fade-in shadow-glow">
            <div className="absolute right-3 top-4 z-10">
              <IconButton label="Close navigation" onClick={() => setOpen(false)}>
                <X className="h-4 w-4" aria-hidden="true" />
              </IconButton>
            </div>
            <AdminSidebar />
          </div>
        </div>
      ) : null}

      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 border-b border-line bg-ink-950/70 backdrop-blur-xl">
          <div className="flex h-16 items-center gap-3 px-4 sm:px-6 lg:px-8">
            <button
              type="button"
              className="inline-flex h-9 w-9 items-center justify-center rounded-xl text-slate-300 transition-colors hover:bg-tint-strong hover:text-strong lg:hidden"
              aria-label="Open admin navigation"
              onClick={() => setOpen(true)}
            >
              <Menu className="h-5 w-5" aria-hidden="true" />
            </button>
            <div className="flex-1">
              <p className="font-display text-sm font-semibold text-strong">LinkGuard administration</p>
              <p className="hidden text-xs text-slate-500 sm:block">
                Privileged area — actions are recorded in the audit log.
              </p>
            </div>
            <Badge tone="warning">Admin</Badge>
            <NotificationBell />
          </div>
        </header>
        <main className="mx-auto min-w-0 w-full max-w-6xl px-4 py-6 sm:px-6 sm:py-8 lg:px-8">
          <div key={location.pathname} className="page-transition">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}
