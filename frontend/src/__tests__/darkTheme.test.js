import fs from 'node:fs'
import { describe, expect, it } from 'vitest'

function read(relative) {
  return fs.readFileSync(new URL(relative, import.meta.url), 'utf8')
}

describe('dark-only appearance', () => {
  it('keeps the document dark before React loads', () => {
    const html = read('../../index.html')
    expect(html).toContain('color-scheme: dark')
    expect(html).toContain('#04070f')
    expect(html).not.toContain('lg-theme')
  })

  it('has no light theme tokens left in the stylesheet', () => {
    const css = read('../index.css')
    expect(css).not.toContain('[data-theme="light"]')
    expect(css).not.toContain('prefers-color-scheme: light')
  })
})
