import { expect, test } from '@playwright/test'

test.beforeEach(async ({ page }) => {
  // Keep browser smoke tests deterministic and independent of live API services.
  await page.route('**/api/v1/**', async (route) => {
    const requestUrl = new URL(route.request().url())
    if (requestUrl.pathname.endsWith('/auth/me')) {
      await route.fulfill({
        status: 401,
        contentType: 'application/json',
        body: JSON.stringify({
          error: { code: 'unauthorized', message: 'Please sign in to continue.' },
        }),
      })
      return
    }

    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ items: [] }),
    })
  })
})

test('public homepage renders the LinkGuard safety message', async ({ page }) => {
  await page.goto('/')
  await expect(
    page.getByRole('heading', { level: 1, name: /Check Before You Click/i }),
  ).toBeVisible()
  await expect(page.getByLabel('Paste a link to inspect')).toBeVisible()
})

test('public navigation opens the How it works page', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: 'How it works' }).first().click()
  await expect(page).toHaveURL(/\/how-it-works$/)
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
})
