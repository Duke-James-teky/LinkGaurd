import { Link } from 'react-router-dom'
import clsx from 'clsx'

const SIZES = { sm: 'h-9 w-9', md: 'h-10 w-10', lg: 'h-14 w-14' }

export function LogoMark({ size = 'md', className }) {
  return (
    <span
      className={clsx(
        'relative inline-flex shrink-0 items-center justify-center drop-shadow-[0_0_12px_rgba(34,211,238,0.45)]',
        SIZES[size] || SIZES.md,
        className,
      )}
      aria-hidden="true"
    >
      <span className="absolute inset-[8%] rounded-full bg-accent-400/25 blur-lg" />
      <svg viewBox="0 0 64 64" className="relative h-full w-full overflow-visible" fill="none">
        <defs>
          <linearGradient id="lg-shield-stroke" x1="12" y1="8" x2="52" y2="56" gradientUnits="userSpaceOnUse">
            <stop stopColor="#7dd3fc" />
            <stop offset="0.45" stopColor="#22d3ee" />
            <stop offset="1" stopColor="#34f5c5" />
          </linearGradient>
          <linearGradient id="lg-shield-fill" x1="20" y1="12" x2="46" y2="52" gradientUnits="userSpaceOnUse">
            <stop stopColor="#3b82f6" stopOpacity="0.5" />
            <stop offset="0.6" stopColor="#22d3ee" stopOpacity="0.16" />
            <stop offset="1" stopColor="#34f5c5" stopOpacity="0.1" />
          </linearGradient>
        </defs>

        <path
          d="M32 5.5l20.5 7.6v15.2C52.5 42.6 44 53 32 58.5 20 53 11.5 42.6 11.5 28.3V13.1z"
          fill="url(#lg-shield-fill)"
          stroke="url(#lg-shield-stroke)"
          strokeWidth="2.6"
          strokeLinejoin="round"
        />
        <path
          d="M32 13.2l14.2 5.3v10.6c0 10.3-5.7 18.6-14.2 23-8.5-4.4-14.2-12.7-14.2-23V18.5z"
          fill="none"
          stroke="rgba(125, 211, 252, 0.45)"
          strokeWidth="1.1"
          strokeLinejoin="round"
        />
        <path
          d="M23.8 30.6l5.9 6.1L41 24.9"
          stroke="#eafcff"
          strokeWidth="3.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </span>
  )
}

export default function Logo({ to = '/', size = 'md', tone = 'dark', className }) {
  return (
    <Link
      to={to}
      className={clsx('group inline-flex items-center gap-2.5 rounded-lg', className)}
      aria-label="LinkGuard home"
    >
      <LogoMark size={size} />
      <span className="flex flex-col leading-none">
        <span className="font-display text-lg font-semibold tracking-tight text-strong">
          Link
          <span className="bg-gradient-to-r from-accent-300 to-signal-mint bg-clip-text text-transparent">Guard</span>
        </span>
        <span
          className={clsx(
            'mt-1 text-[9px] font-medium uppercase tracking-[0.22em]',
            tone === 'light' ? 'text-signal-200' : 'text-slate-500',
          )}
        >
          Browse Safe. Stay Secure.
        </span>
      </span>
    </Link>
  )
}
