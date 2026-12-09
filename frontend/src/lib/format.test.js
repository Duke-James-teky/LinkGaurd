import { describe, expect, it } from 'vitest'
import {
  classNames,
  formatNaira,
  initials,
  parseDate,
  percent,
  riskTone,
  truncate,
} from './format'

describe('LinkGuard formatting utilities', () => {
  it('formats NGN amounts using the Nigerian locale', () => {
    expect(formatNaira(2000)).toBe('₦2,000')
    expect(formatNaira(0)).toBe('₦0')
  })

  it('returns safe values for absent and invalid dates', () => {
    expect(parseDate(null)).toBeNull()
    expect(parseDate('not-a-date')).toBeNull()
    expect(parseDate('2026-12-09T10:00:00Z')).toBeInstanceOf(Date)
  })

  it('uses a neutral risk style for unknown scanner states', () => {
    expect(riskTone('unrecognised')).toEqual(riskTone('unknown'))
  })

  it('builds initials from at most two name parts', () => {
    expect(initials('Duke James')).toBe('DJ')
    expect(initials('Duke Godsgift James')).toBe('DG')
    expect(initials('')).toBe('LG')
  })

  it('normalizes simple display helpers', () => {
    expect(percent(93.7)).toBe('94%')
    expect(truncate('LinkGuard security', 10)).toBe('LinkGuard…')
    expect(classNames('base', false, 'active')).toBe('base active')
  })
})
