import clsx from 'clsx'

const SIZES = {
  xs: 'h-6 w-6',
  sm: 'h-8 w-8',
  md: 'h-10 w-10',
  lg: 'h-12 w-12',
}

/**
 * LinkGuard Assistant mark.
 *
 * An original, minimal identity: a rounded tile holding a shield (safety) and a
 * four-point spark (intelligence). It is not a copy of another assistant's logo,
 * and it uses no flower, face or human figure.
 */
export default function AssistantMark({ size = 'sm', active = false, className }) {
  return (
    <span
      className={clsx('relative inline-flex shrink-0 items-center justify-center', SIZES[size] || SIZES.sm, className)}
      aria-hidden="true"
    >
      <svg viewBox="0 0 32 32" className="h-full w-full" fill="none">
        <defs>
          <linearGradient id="lg-assistant-tile" x1="4" y1="2" x2="28" y2="30" gradientUnits="userSpaceOnUse">
            <stop stopColor="#22d3ee" stopOpacity="0.30" />
            <stop offset="0.55" stopColor="#3b82f6" stopOpacity="0.18" />
            <stop offset="1" stopColor="#34f5c5" stopOpacity="0.14" />
          </linearGradient>
          <linearGradient id="lg-assistant-line" x1="9" y1="6" x2="23" y2="26" gradientUnits="userSpaceOnUse">
            <stop stopColor="#a5f3fc" />
            <stop offset="0.5" stopColor="#67e8f9" />
            <stop offset="1" stopColor="#6ee7b7" />
          </linearGradient>
        </defs>
        <rect
          x="0.75"
          y="0.75"
          width="30.5"
          height="30.5"
          rx="9"
          fill="url(#lg-assistant-tile)"
          stroke="url(#lg-assistant-line)"
          strokeOpacity="0.5"
          strokeWidth="1.1"
        />
        <path
          d="M16 6.4l7.2 2.7v5.6c0 5.1-3 8.9-7.2 10.9-4.2-2-7.2-5.8-7.2-10.9V9.1z"
          stroke="url(#lg-assistant-line)"
          strokeWidth="1.35"
          strokeLinejoin="round"
        />
        <g className={active ? 'animate-pulse-soft' : undefined}>
          <path
            d="M16 11.2l1.45 3.35L20.8 16l-3.35 1.45L16 20.8l-1.45-3.35L11.2 16l3.35-1.45z"
            fill="url(#lg-assistant-line)"
          />
        </g>
      </svg>
    </span>
  )
}
