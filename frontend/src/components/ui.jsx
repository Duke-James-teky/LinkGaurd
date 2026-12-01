import { useEffect, useId, useRef } from 'react'
import clsx from 'clsx'
import {
  AlertTriangle,
  ChevronLeft,
  ChevronRight,
  CheckCircle2,
  Info,
  Loader2,
  ShieldAlert,
  X,
} from 'lucide-react'

const BUTTON_VARIANTS = {
  primary:
    'bg-gradient-to-r from-signal-cyan via-[#38bdf8] to-signal-blue text-ink-950 font-semibold shadow-[0_10px_30px_-12px_rgba(34,211,238,0.65)] hover:brightness-110 hover:shadow-glow active:brightness-95 disabled:from-slate-500 disabled:to-slate-600 disabled:text-slate-300 disabled:shadow-none',
  accent:
    'bg-gradient-to-r from-emerald-300 to-signal-mint text-ink-950 font-semibold shadow-[0_10px_30px_-14px_rgba(52,245,197,0.7)] hover:brightness-110 hover:shadow-glow-mint active:brightness-95 disabled:from-slate-500 disabled:to-slate-600 disabled:text-slate-300 disabled:shadow-none',
  secondary:
    'border border-edge bg-white/[0.04] text-slate-200 hover:border-accent-300 hover:bg-white/[0.08] hover:text-white active:bg-white/[0.06] disabled:text-slate-500',
  ghost: 'text-slate-300 hover:bg-white/[0.06] hover:text-white active:bg-white/[0.09] disabled:text-slate-500',
  danger:
    'bg-red-500 text-white font-semibold shadow-[0_10px_26px_-14px_rgba(239,68,68,0.8)] hover:bg-red-400 active:bg-red-500 disabled:bg-slate-600 disabled:text-slate-300 disabled:shadow-none',
  link: 'text-accent-300 hover:text-accent-200 underline decoration-accent-400/40 underline-offset-4 disabled:text-slate-500',
}

const BUTTON_SIZES = {
  sm: 'h-9 px-3 text-sm gap-1.5 rounded-lg',
  md: 'h-10 px-4 text-sm gap-2 rounded-xl',
  lg: 'h-12 px-6 text-base gap-2 rounded-xl',
  icon: 'h-9 w-9 justify-center rounded-lg',
}

export function Button({
  as: Component = 'button',
  variant = 'primary',
  size = 'md',
  loading = false,
  className,
  children,
  disabled,
  ...props
}) {
  return (
    <Component
      className={clsx(
        'inline-flex items-center justify-center font-medium transition-all duration-200 disabled:cursor-not-allowed',
        BUTTON_VARIANTS[variant] || BUTTON_VARIANTS.primary,
        BUTTON_SIZES[size] || BUTTON_SIZES.md,
        className,
      )}
      disabled={Component === 'button' ? disabled || loading : undefined}
      aria-busy={loading || undefined}
      {...props}
    >
      {loading ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : null}
      {children}
    </Component>
  )
}

export function IconButton({ label, className, children, ...props }) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      className={clsx(
        'inline-flex h-9 w-9 items-center justify-center rounded-lg text-slate-400 transition-all duration-200 hover:bg-white/[0.07] hover:text-accent-200',
        className,
      )}
      {...props}
    >
      {children}
    </button>
  )
}

const INPUT_CLASS =
  'w-full rounded-xl border border-edge bg-ink-950/60 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-400 shadow-inner-glow transition duration-200 focus:border-accent-300 focus:bg-ink-950/80 focus:outline-none focus:ring-2 focus:ring-accent-400/30 disabled:bg-white/[0.03] disabled:text-slate-500 [&>option]:bg-ink-900'

export function Input({ className, invalid, ...props }) {
  return (
    <input
      className={clsx(INPUT_CLASS, invalid && 'border-danger focus:border-danger focus:ring-danger/30', className)}
      aria-invalid={invalid || undefined}
      {...props}
    />
  )
}

export function Textarea({ className, invalid, rows = 4, ...props }) {
  return (
    <textarea
      rows={rows}
      className={clsx(INPUT_CLASS, 'resize-y', invalid && 'border-danger focus:border-danger focus:ring-danger/30', className)}
      aria-invalid={invalid || undefined}
      {...props}
    />
  )
}

export function Select({ className, children, ...props }) {
  return (
    <select className={clsx(INPUT_CLASS, 'pr-8', className)} {...props}>
      {children}
    </select>
  )
}

export function Field({ label, htmlFor, error, hint, required, className, children }) {
  return (
    <div className={clsx('mb-4', className)}>
      {label ? (
        <label className="field-label" htmlFor={htmlFor}>
          {label}
          {required ? <span className="ml-0.5 text-red-400">*</span> : null}
        </label>
      ) : null}
      {children}
      {error ? (
        <p className="mt-1.5 flex items-start gap-1 text-xs text-red-300" role="alert">
          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          {error}
        </p>
      ) : hint ? (
        <p className="mt-1.5 text-xs text-slate-500">{hint}</p>
      ) : null}
    </div>
  )
}

export function Card({ className, children, ...props }) {
  return (
    <section className={clsx('surface p-5 sm:p-6', className)} {...props}>
      {children}
    </section>
  )
}

const BADGE_TONES = {
  success: 'border-emerald-400/25 bg-emerald-400/10 text-emerald-300',
  danger: 'border-danger bg-red-400/10 text-red-300',
  warning: 'border-amber-400/25 bg-amber-400/10 text-amber-200',
  caution: 'border-orange-400/25 bg-orange-400/10 text-orange-200',
  info: 'border-sky-400/25 bg-sky-400/10 text-sky-200',
  neutral: 'border-line bg-white/[0.05] text-slate-300',
  accent: 'border-accent-400/25 bg-accent-400/10 text-accent-200',
}

export function Badge({ tone = 'neutral', className, children, icon: Icon }) {
  return (
    <span
      className={clsx(
        'inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium',
        BADGE_TONES[tone] || BADGE_TONES.neutral,
        className,
      )}
    >
      {Icon ? <Icon className="h-3 w-3" aria-hidden="true" /> : null}
      {children}
    </span>
  )
}

const ALERT_TONES = {
  info: { className: 'border-sky-400/25 bg-sky-400/[0.07] text-sky-100', icon: Info },
  success: { className: 'border-emerald-400/25 bg-emerald-400/[0.07] text-emerald-100', icon: CheckCircle2 },
  warning: { className: 'border-amber-400/25 bg-amber-400/[0.07] text-amber-100', icon: AlertTriangle },
  danger: { className: 'border-danger bg-red-400/[0.07] text-red-300', icon: ShieldAlert },
}

export function Alert({ tone = 'info', title, className, children }) {
  const config = ALERT_TONES[tone] || ALERT_TONES.info
  const Icon = config.icon
  return (
    <div className={clsx('flex gap-3 rounded-xl border p-4 text-sm backdrop-blur-sm', config.className, className)} role="note">
      <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
      <div className="min-w-0 flex-1 leading-6">
        {title ? <p className="font-semibold">{title}</p> : null}
        {children}
      </div>
    </div>
  )
}

export function Spinner({ className, label = 'Loading' }) {
  return (
    <span className="inline-flex items-center gap-2 text-sm text-slate-400" role="status">
      <Loader2 className={clsx('h-4 w-4 animate-spin text-accent-300', className)} aria-hidden="true" />
      <span className="sr-only">{label}</span>
    </span>
  )
}

export function LoadingBlock({ label = 'Loading…', rows = 3 }) {
  return (
    <div className="surface p-6" role="status" aria-live="polite">
      <div className="mb-4 flex items-center gap-2 text-sm text-slate-400">
        <Loader2 className="h-4 w-4 animate-spin text-accent-300" aria-hidden="true" />
        {label}
      </div>
      <div className="space-y-3">
        {Array.from({ length: rows }).map((_, index) => (
          <div
            key={index}
            className="h-3 animate-pulse rounded-full bg-gradient-to-r from-white/[0.04] via-white/[0.09] to-white/[0.04]"
            style={{ width: `${88 - index * 12}%`, animationDelay: `${index * 120}ms` }}
          />
        ))}
      </div>
    </div>
  )
}

export function EmptyState({ icon, title, description, action, className }) {
  const Icon = icon || ShieldAlert
  return (
    <div className={clsx('surface flex flex-col items-center px-6 py-12 text-center', className)}>
      <span className="mb-4 inline-flex h-14 w-14 items-center justify-center rounded-2xl border border-accent-400/20 bg-accent-400/[0.07] text-accent-300 shadow-glow-sm">
        <Icon className="h-6 w-6" aria-hidden="true" />
      </span>
      <h3 className="font-display text-base font-semibold text-slate-800">{title}</h3>
      {description ? <p className="mt-1.5 max-w-md text-sm text-slate-500">{description}</p> : null}
      {action ? <div className="mt-5">{action}</div> : null}
    </div>
  )
}

export function Modal({ open, onClose, title, description, size = 'md', children, footer }) {
  const titleId = useId()
  const panelRef = useRef(null)

  useEffect(() => {
    if (!open) return undefined
    const handleKey = (event) => {
      if (event.key === 'Escape') onClose?.()
    }
    document.addEventListener('keydown', handleKey)
    document.body.dataset.scrollLock = 'true'
    panelRef.current?.focus()
    return () => {
      document.removeEventListener('keydown', handleKey)
      delete document.body.dataset.scrollLock
    }
  }, [open, onClose])

  if (!open) return null
  const widths = { sm: 'max-w-md', md: 'max-w-xl', lg: 'max-w-3xl', xl: 'max-w-5xl' }

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center overflow-y-auto bg-ink-950/80 p-0 backdrop-blur-md sm:items-center sm:p-6">
      <button
        type="button"
        className="absolute inset-0 cursor-default"
        aria-label="Close dialog"
        onClick={onClose}
        tabIndex={-1}
      />
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        tabIndex={-1}
        className={clsx(
          'glow-border relative z-10 w-full rounded-t-2xl border border-edge bg-ink-900/95 shadow-panel outline-none animate-fade-up backdrop-blur-2xl sm:rounded-2xl',
          widths[size] || widths.md,
        )}
      >
        <div className="flex items-start justify-between gap-4 border-b border-line px-5 py-4">
          <div className="min-w-0">
            <h2 id={titleId} className="font-display text-base font-semibold text-slate-100">
              {title}
            </h2>
            {description ? <p className="mt-0.5 text-sm text-slate-500">{description}</p> : null}
          </div>
          <IconButton label="Close" onClick={onClose}>
            <X className="h-4 w-4" aria-hidden="true" />
          </IconButton>
        </div>
        <div className="max-h-[70vh] overflow-y-auto px-5 py-4">{children}</div>
        {footer ? (
          <div className="flex flex-wrap items-center justify-end gap-2 border-t border-line px-5 py-3">{footer}</div>
        ) : null}
      </div>
    </div>
  )
}

export function Pagination({ page, pages, onChange, className }) {
  if (!pages || pages <= 1) return null
  return (
    <nav className={clsx('flex flex-wrap items-center justify-between gap-3', className)} aria-label="Pagination">
      <p className="text-sm text-slate-500">
        Page <span className="font-medium text-slate-200">{page}</span> of {pages}
      </p>
      <div className="flex items-center gap-2">
        <Button
          variant="secondary"
          size="sm"
          onClick={() => onChange(page - 1)}
          disabled={page <= 1}
          aria-label="Previous page"
        >
          <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          Previous
        </Button>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => onChange(page + 1)}
          disabled={page >= pages}
          aria-label="Next page"
        >
          Next
          <ChevronRight className="h-4 w-4" aria-hidden="true" />
        </Button>
      </div>
    </nav>
  )
}

export function StatCard({ label, value, hint, icon: Icon, tone = 'default' }) {
  const tones = {
    default: 'text-slate-100',
    danger: 'text-red-300',
    warning: 'text-amber-200',
    success: 'text-emerald-300',
    accent: 'text-accent-200',
  }
  const iconTones = {
    default: 'border-accent-400/20 bg-accent-400/[0.07] text-accent-300',
    danger: 'border-red-400/20 bg-red-400/[0.08] text-red-300',
    warning: 'border-amber-400/20 bg-amber-400/[0.08] text-amber-200',
    success: 'border-emerald-400/20 bg-emerald-400/[0.08] text-emerald-300',
    accent: 'border-signal-mint/20 bg-signal-mint/[0.08] text-signal-mint',
  }
  return (
    <div className="surface surface-hover group overflow-hidden p-4 sm:p-5">
      <div className="pointer-events-none absolute -right-8 -top-10 h-24 w-24 rounded-full bg-accent-400/[0.07] blur-2xl transition-opacity group-hover:opacity-100" />
      <div className="flex items-start justify-between gap-3">
        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">{label}</p>
        {Icon ? (
          <span className={clsx('inline-flex h-9 w-9 items-center justify-center rounded-xl border', iconTones[tone] || iconTones.default)}>
            <Icon className="h-4 w-4" aria-hidden="true" />
          </span>
        ) : null}
      </div>
      <p className={clsx('mt-3 font-display text-2xl font-semibold tracking-tight sm:text-[1.7rem]', tones[tone] || tones.default)}>
        {value}
      </p>
      {hint ? <p className="mt-1 text-xs text-slate-500">{hint}</p> : null}
    </div>
  )
}

export function Tabs({ items, value, onChange, className }) {
  return (
    <div
      className={clsx('flex gap-1 overflow-x-auto rounded-xl border border-white/[0.07] bg-white/[0.03] p-1 backdrop-blur', className)}
      role="tablist"
    >
      {items.map((item) => (
        <button
          key={item.value}
          type="button"
          role="tab"
          aria-selected={value === item.value}
          onClick={() => onChange(item.value)}
          className={clsx(
            'whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium transition-all duration-200',
            value === item.value
              ? 'bg-accent-400/15 text-accent-100 shadow-[inset_0_0_0_1px_rgba(34,211,238,0.25)]'
              : 'text-slate-400 hover:bg-white/[0.05] hover:text-slate-200',
          )}
        >
          {item.label}
        </button>
      ))}
    </div>
  )
}

export function ProgressBar({ value, max = 100, tone = 'bg-gradient-to-r from-signal-blue via-accent-400 to-signal-mint', className, label }) {
  const width = Math.min(Math.max((Number(value) / Number(max || 1)) * 100, 0), 100)
  return (
    <div
      className={clsx('h-2 w-full overflow-hidden rounded-full bg-white/[0.06] ring-1 ring-inset ring-white/[0.04]', className)}
      role="progressbar"
      aria-valuenow={Number(value) || 0}
      aria-valuemin={0}
      aria-valuemax={max}
      aria-label={label}
    >
      <div className={clsx('h-full rounded-full shadow-glow-sm transition-all duration-700', tone)} style={{ width: `${width}%` }} />
    </div>
  )
}

export function SectionHeading({ eyebrow, title, description, action, className }) {
  return (
    <div className={clsx('mb-5 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between', className)}>
      <div>
        {eyebrow ? (
          <p className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.22em] text-accent-300">
            <span className="h-px w-5 bg-gradient-to-r from-accent-400 to-transparent" aria-hidden="true" />
            {eyebrow}
          </p>
        ) : null}
        <h1 className="mt-1.5 font-display text-xl font-semibold tracking-tight text-slate-100 sm:text-2xl">{title}</h1>
        {description ? <p className="mt-1.5 max-w-2xl text-sm leading-6 text-slate-500">{description}</p> : null}
      </div>
      {action ? <div className="shrink-0">{action}</div> : null}
    </div>
  )
}
