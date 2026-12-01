import clsx from 'clsx'
import { riskTone } from '../lib/format'

export default function RiskScore({ score = 0, band = 'unknown', size = 132, className }) {
  const tone = riskTone(band)
  const value = Math.min(Math.max(Number(score) || 0, 0), 100)
  const radius = 52
  const circumference = 2 * Math.PI * radius
  const offset = circumference - (value / 100) * circumference

  return (
    <div className={clsx('relative inline-flex shrink-0 items-center justify-center', className)}>
      <div
        className="pointer-events-none absolute inset-2 rounded-full opacity-40 blur-2xl"
        style={{ backgroundColor: tone.solid }}
        aria-hidden="true"
      />
      <svg
        width={size}
        height={size}
        viewBox="0 0 120 120"
        role="img"
        aria-label={`Risk score ${value} out of 100, ${tone.label}`}
        className="relative"
      >
        <circle cx="60" cy="60" r={radius} fill="none" stroke="rgba(255,255,255,0.07)" strokeWidth="9" />
        <circle
          cx="60"
          cy="60"
          r={radius}
          fill="none"
          stroke={tone.solid}
          strokeWidth="9"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          transform="rotate(-90 60 60)"
          style={{ filter: `drop-shadow(0 0 6px ${tone.solid})`, transition: 'stroke-dashoffset 0.6s ease' }}
        />
        <text
          x="60"
          y="60"
          textAnchor="middle"
          fontSize="30"
          fontWeight="700"
          fill="#ffffff"
          fontFamily="Space Grotesk, Inter, sans-serif"
        >
          {value}
        </text>
        <text x="60" y="78" textAnchor="middle" fontSize="8.5" letterSpacing="1.4" fill="#8fa2bf">
          RISK SCORE
        </text>
      </svg>
    </div>
  )
}
