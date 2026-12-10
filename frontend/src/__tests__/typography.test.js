import fs from 'node:fs'
import { describe, expect, it } from 'vitest'
import tailwindConfig from '../../tailwind.config.js'

function read(relative) {
  return fs.readFileSync(new URL(relative, import.meta.url), 'utf8')
}

const SYSTEM_STACK = ['ui-sans-serif', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI']

describe('typography system', () => {
  it('uses one native system font stack for the whole product', () => {
    expect(tailwindConfig.theme.extend.fontFamily.sans).toEqual([...SYSTEM_STACK, 'sans-serif'])
    // The display alias must not introduce a second typeface.
    expect(tailwindConfig.theme.extend.fontFamily.display).toEqual(
      tailwindConfig.theme.extend.fontFamily.sans,
    )
  })

  it('does not load external or decorative fonts', () => {
    const html = read('../../index.html')
    expect(html).not.toContain('fonts.googleapis.com')
    expect(html).not.toContain('fonts.gstatic.com')
    expect(html).not.toContain('Inter')
    expect(html).not.toContain('Space Grotesk')
    expect(html).toContain('font-family: ui-sans-serif, system-ui')
    expect(html).toContain('color-scheme: dark')

    const css = read('../index.css')
    expect(css).not.toContain('Inter')
    expect(css).not.toContain('Space Grotesk')
  })

  it('keeps body text at a comfortable size with roomy leading', () => {
    const { fontSize } = tailwindConfig.theme.extend
    expect(fontSize.sm[0]).toBe('0.9375rem')
    expect(parseFloat(fontSize.sm[1].lineHeight)).toBeGreaterThan(1.4)
    expect(fontSize.base[0]).toBe('1rem')
    expect(parseFloat(fontSize['2xl'][1].lineHeight)).toBeGreaterThan(1.3)
  })

  it('defines one readable scale for chat, code and captions', () => {
    const css = read('../index.css')
    expect(css).toContain('.prose-chat')
    expect(css).toContain('font-size: 0.9688rem')
    expect(css).toContain('line-height: 1.75')
    expect(css).toContain('.type-display')
    expect(css).toContain('.type-secondary')
    expect(css).toContain('.type-caption')
    expect(css).toContain('max-width: 46rem')
    expect(css).not.toContain('[data-theme="light"]')
  })
})
