/**
 * Accept only Paystack's HTTPS hosted checkout URL.
 * Prevents a compromised/malformed API response from redirecting users to another origin.
 */
export function isTrustedPaystackCheckoutUrl(value) {
  try {
    const url = new URL(value)
    return (
      url.protocol === 'https:' &&
      url.hostname === 'checkout.paystack.com' &&
      (url.port === '' || url.port === '443') &&
      !url.username &&
      !url.password &&
      !url.hash
    )
  } catch {
    return false
  }
}
