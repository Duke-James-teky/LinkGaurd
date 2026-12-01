export function parseDate(value) {
  if (!value) return null
  if (value instanceof Date) return value
  const text = typeof value === 'string' ? value : String(value)
  const hasZone = /[zZ]|[+-]\d{2}:?\d{2}$/.test(text)
  const date = new Date(hasZone ? text : `${text}Z`)
  return Number.isNaN(date.getTime()) ? null : date
}

export function formatDate(value, options = {}) {
  const date = parseDate(value)
  if (!date) return '—'
  return date.toLocaleDateString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    ...options,
  })
}

export function formatDateTime(value) {
  const date = parseDate(value)
  if (!date) return '—'
  return date.toLocaleString(undefined, {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function timeAgo(value) {
  const date = parseDate(value)
  if (!date) return '—'
  const seconds = Math.round((Date.now() - date.getTime()) / 1000)
  if (Math.abs(seconds) < 60) return 'just now'
  const units = [
    ['year', 31536000],
    ['month', 2592000],
    ['week', 604800],
    ['day', 86400],
    ['hour', 3600],
    ['minute', 60],
  ]
  for (const [unit, size] of units) {
    const amount = Math.floor(Math.abs(seconds) / size)
    if (amount >= 1) return `${amount} ${unit}${amount > 1 ? 's' : ''} ago`
  }
  return 'just now'
}

export function formatNaira(value) {
  const amount = Number(value || 0)
  return `₦${amount.toLocaleString('en-NG')}`
}

export function initials(name = '') {
  return (
    name
      .split(' ')
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part[0]?.toUpperCase())
      .join('') || 'LG'
  )
}

export const RISK_TONES = {
  low: {
    label: 'Low risk',
    text: 'text-emerald-700',
    bg: 'bg-emerald-50',
    border: 'border-emerald-200',
    solid: '#34d399',
    badge: 'success',
  },
  moderate: {
    label: 'Moderate risk',
    text: 'text-sky-700',
    bg: 'bg-sky-50',
    border: 'border-sky-200',
    solid: '#38bdf8',
    badge: 'info',
  },
  suspicious: {
    label: 'Suspicious',
    text: 'text-amber-800',
    bg: 'bg-amber-50',
    border: 'border-amber-200',
    solid: '#fbbf24',
    badge: 'warning',
  },
  high: {
    label: 'High risk',
    text: 'text-orange-700',
    bg: 'bg-orange-50',
    border: 'border-orange-200',
    solid: '#fb923c',
    badge: 'warning',
  },
  critical: {
    label: 'Critical risk',
    text: 'text-red-700',
    bg: 'bg-red-50',
    border: 'border-danger',
    solid: '#f87171',
    badge: 'danger',
  },
  unknown: {
    label: 'Not enough information',
    text: 'text-slate-600',
    bg: 'bg-white/[0.06]',
    border: 'border-line',
    solid: '#94a3b8',
    badge: 'neutral',
  },
}

export const SEVERITY_TONES = {
  critical: 'danger',
  high: 'warning',
  medium: 'caution',
  low: 'info',
  info: 'neutral',
}

export function riskTone(band) {
  return RISK_TONES[band] || RISK_TONES.unknown
}

export function percent(value) {
  return `${Number(value || 0).toFixed(0)}%`
}

export function truncate(value = '', length = 60) {
  return value.length > length ? `${value.slice(0, length - 1)}…` : value
}

export function classNames(...values) {
  return values.filter(Boolean).join(' ')
}
