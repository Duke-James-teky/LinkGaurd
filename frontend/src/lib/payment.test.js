import { describe, expect, it } from 'vitest'
import { isTrustedPaystackCheckoutUrl } from './payment'

describe('isTrustedPaystackCheckoutUrl', () => {
  it('accepts the official HTTPS Paystack checkout origin', () => {
    expect(isTrustedPaystackCheckoutUrl('https://checkout.paystack.com/abc123')).toBe(true)
  })

  it('rejects non-HTTPS checkout destinations', () => {
    expect(isTrustedPaystackCheckoutUrl('http://checkout.paystack.com/abc123')).toBe(false)
  })

  it('rejects lookalike and attacker-controlled hosts', () => {
    expect(isTrustedPaystackCheckoutUrl('https://checkout.paystack.com.attacker.example/')).toBe(false)
    expect(isTrustedPaystackCheckoutUrl('https://attacker.example/')).toBe(false)
  })

  it('rejects credential-bearing and non-standard-port URLs', () => {
    expect(isTrustedPaystackCheckoutUrl('https://user:password@checkout.paystack.com/')).toBe(false)
    expect(isTrustedPaystackCheckoutUrl('https://checkout.paystack.com:8443/')).toBe(false)
  })

  it('allows the standard HTTPS port but rejects URL fragments', () => {
    expect(isTrustedPaystackCheckoutUrl('https://checkout.paystack.com:443/abc123')).toBe(true)
    expect(isTrustedPaystackCheckoutUrl('https://checkout.paystack.com/abc123#other-site')).toBe(false)
  })

  it('rejects invalid or empty values', () => {
    expect(isTrustedPaystackCheckoutUrl('')).toBe(false)
    expect(isTrustedPaystackCheckoutUrl('not a URL')).toBe(false)
    expect(isTrustedPaystackCheckoutUrl(null)).toBe(false)
  })
})
