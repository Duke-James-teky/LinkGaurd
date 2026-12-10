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

test('registration blocks a weak password before sending an API request', async ({ page }) => {
  let registrationRequests = 0
  page.on('request', (request) => {
    if (request.method() === 'POST' && request.url().includes('/auth/register')) {
      registrationRequests += 1
    }
  })

  await page.goto('/register')
  await page.getByLabel('Full name').fill('Test Member')
  await page.getByLabel('Email address').fill('member@example.com')
  await page.getByLabel('Password', { exact: true }).fill('weak')
  await page.getByLabel('Confirm password').fill('weak')
  await page.getByRole('checkbox').first().check()
  await page.getByRole('button', { name: 'Create account' }).click()

  await expect(
    page.getByText('Choose a password that meets every requirement below.'),
  ).toBeVisible()
  expect(registrationRequests).toBe(0)
})

test('sign-in displays a safe message when credentials are rejected', async ({ page }) => {
  await page.route('**/api/v1/auth/login', async (route) => {
    await route.fulfill({
      status: 401,
      contentType: 'application/json',
      body: JSON.stringify({
        error: { code: 'invalid_credentials', message: 'Email or password is incorrect.' },
      }),
    })
  })

  await page.goto('/signin')
  await page.getByLabel('Email address').fill('member@example.com')
  await page.getByLabel('Password', { exact: true }).fill('WrongPassword123')
  await page.getByRole('button', { name: 'Sign in' }).click()

  await expect(page.getByText('Email or password is incorrect.')).toBeVisible()
  await expect(page).toHaveURL(/\/signin$/)
})
