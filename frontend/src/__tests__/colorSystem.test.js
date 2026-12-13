import fs from 'node:fs'
import path from 'node:path'
import { describe, expect, it } from 'vitest'
import tailwindConfig from '../../tailwind.config.js'

const SOURCE_ROOT = path.resolve(process.cwd(), 'src')

function relativeLuminance(rgb) {
  const channels = rgb.map((value) => {
    const normalized = value / 255
    return normalized <= 0.04045
      ? normalized / 12.92
      : ((normalized + 0.055) / 1.055) ** 2.4
  })
  return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]
}

function sourceFiles(directory) {
  return fs.readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const fullPath = path.join(directory, entry.name)
    if (entry.isDirectory()) {
      return entry.name === '__tests__' ? [] : sourceFiles(fullPath)
    }
    return /\.(jsx|js|css)$/.test(entry.name) ? [fs.readFileSync(fullPath, 'utf8')] : []
  })
}

describe('LinkGuard color system', () => {
  it('keeps the text-neutral ramp in a consistent light-to-dark order', () => {
    const css = fs.readFileSync(path.join(SOURCE_ROOT, 'index.css'), 'utf8')
    const tokens = new Map(
      [...css.matchAll(/--slate-(100|200|300|400|500|600|700|800):\s*(\d+)\s+(\d+)\s+(\d+);/g)]
        .map((match) => [Number(match[1]), match.slice(2, 5).map(Number)]),
    )

    const shades = [100, 200, 300, 400, 500, 600, 700, 800]
    expect([...tokens.keys()].sort((a, b) => a - b)).toEqual(shades)
    for (let index = 0; index < shades.length - 1; index += 1) {
      expect(relativeLuminance(tokens.get(shades[index]))).toBeGreaterThan(
        relativeLuminance(tokens.get(shades[index + 1])),
      )
    }
  })

  it('uses a single cyan accent ramp with no legacy light-theme utility combinations', () => {
    const accent = tailwindConfig.theme.extend.colors.accent
    expect(accent[200]).toBe('#a5f3fc')
    expect(accent[300]).toBe('#67e8f9')
    expect(accent[400]).toBe('#22d3ee')
    expect(accent[500]).toBe('#06b6d4')

    const source = sourceFiles(SOURCE_ROOT).join('\n')
    expect(source).not.toMatch(/\btext-slate-(600|700|800)\b/)
    expect(source).not.toMatch(/\btext-accent-(600|700|800)\b/)
    expect(source).not.toMatch(/\bbg-accent-50(?:\/(50|60))?\b/)
    expect(source).not.toMatch(/\bborder-accent-200\b/)\n    expect(source).not.toMatch(/\bborder-accent-100\b/)\n    expect(source).not.toMatch(/\bborder-accent-100\b/)
  })
})
