import { useId } from 'react'
import clsx from 'clsx'

export default function ShieldOrb({ className, compact = false }) {
  const uid = useId().replace(/:/g, '')
  const shieldGradient = `shield-${uid}`
  const ringGradient = `ring-${uid}`
  const glowGradient = `glow-${uid}`

  return (
    <div
      className={clsx('relative mx-auto flex aspect-square w-full items-center justify-center', compact ? 'max-w-[300px]' : 'max-w-[440px]', className)}
      aria-hidden="true"
    >
      <div className="absolute inset-[14%] rounded-full bg-signal-blue/20 blur-3xl" />
      <div className="absolute inset-[24%] rounded-full bg-accent-400/10 blur-2xl" />

      <svg viewBox="0 0 400 400" className="relative h-full w-full overflow-visible">
        <defs>
          <linearGradient id={shieldGradient} x1="110" y1="90" x2="290" y2="320" gradientUnits="userSpaceOnUse">
            <stop stopColor="#67e8f9" />
            <stop offset="0.45" stopColor="#0ea5e9" />
            <stop offset="1" stopColor="#2dd4bf" />
          </linearGradient>
          <linearGradient id={ringGradient} x1="40" y1="60" x2="360" y2="340" gradientUnits="userSpaceOnUse">
            <stop stopColor="#22d3ee" stopOpacity="0.9" />
            <stop offset="0.5" stopColor="#0ea5e9" stopOpacity="0.25" />
            <stop offset="1" stopColor="#2dd4bf" stopOpacity="0.85" />
          </linearGradient>
          <radialGradient id={glowGradient} cx="50%" cy="45%" r="50%">
            <stop stopColor="#22d3ee" stopOpacity="0.35" />
            <stop offset="0.6" stopColor="#0ea5e9" stopOpacity="0.1" />
            <stop offset="1" stopColor="#050a12" stopOpacity="0" />
          </radialGradient>
        </defs>

        <circle cx="200" cy="200" r="150" fill={`url(#${glowGradient})`} />

        <g className="origin-center animate-spin-slow">
          <ellipse
            cx="200"
            cy="200"
            rx="178"
            ry="62"
            fill="none"
            stroke={`url(#${ringGradient})`}
            strokeWidth="1.1"
            strokeDasharray="3 9"
            transform="rotate(-24 200 200)"
            opacity="0.8"
          />
          <ellipse
            cx="200"
            cy="200"
            rx="164"
            ry="46"
            fill="none"
            stroke="rgba(34,211,238,0.22)"
            strokeWidth="0.9"
            transform="rotate(28 200 200)"
          />
          <circle cx="46" cy="228" r="3.2" fill="#67e8f9" />
          <circle cx="332" cy="156" r="2.4" fill="#2dd4bf" />
        </g>

        <g className="origin-center animate-spin-reverse">
          <circle
            cx="200"
            cy="200"
            r="136"
            fill="none"
            stroke="rgba(14,165,233,0.24)"
            strokeWidth="1"
            strokeDasharray="1 7"
          />
          <circle cx="200" cy="64" r="2.2" fill="#93c5fd" />
          <circle cx="310" cy="270" r="1.8" fill="#67e8f9" />
        </g>

        <g className="animate-float">
          <path
            d="M200 104l64 23v52c0 45-27 79-64 94-37-15-64-49-64-94v-52z"
            fill="rgba(11,22,37,0.88)"
            stroke={`url(#${shieldGradient})`}
            strokeWidth="3.6"
            strokeLinejoin="round"
          />
          <path
            d="M200 122l48 17v42c0 36-21 63-48 75-27-12-48-39-48-75v-42z"
            fill="none"
            stroke="rgba(103,232,249,0.18)"
            strokeWidth="1"
          />
          <rect x="178" y="190" width="44" height="34" rx="8" fill="rgba(34,211,238,0.14)" stroke="#67e8f9" strokeWidth="2.4" />
          <path d="M187 190v-8a13 13 0 0126 0v8" fill="none" stroke="#67e8f9" strokeWidth="2.4" strokeLinecap="round" />
          <circle cx="200" cy="206" r="3.4" fill="#e8f0fa" />
          <path d="M200 209v6" stroke="#e8f0fa" strokeWidth="2.4" strokeLinecap="round" />
          <path d="M163 150l37-13 37 13" stroke="rgba(45,212,191,0.5)" strokeWidth="1" fill="none" />
        </g>

        <g stroke="rgba(34,211,238,0.5)" strokeWidth="1">
          <path d="M74 126l16-6" />
          <path d="M316 288l14-6" />
          <path d="M322 116l12 10" />
          <path d="M70 290l12 10" />
        </g>
        <circle cx="74" cy="126" r="2" fill="#67e8f9" />
        <circle cx="316" cy="288" r="2" fill="#2dd4bf" />
        <circle cx="322" cy="116" r="1.6" fill="#93c5fd" />
        <circle cx="70" cy="290" r="1.6" fill="#93c5fd" />
      </svg>

      <div className="absolute bottom-[4%] h-px w-2/3 bg-gradient-to-r from-transparent via-accent-400/60 to-transparent" />
      <div className="absolute bottom-[2%] h-16 w-2/3 rounded-[100%] bg-accent-400/10 blur-2xl" />
    </div>
  )
}
