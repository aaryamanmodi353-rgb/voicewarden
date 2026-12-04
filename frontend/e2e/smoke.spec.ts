import { expect, test } from '@playwright/test'

test('operations console smoke flow', async ({ page }) => {
  await page.goto('/', { waitUntil: 'domcontentloaded' })
  await expect(page.getByRole('heading', { name: 'Safety operations' })).toBeVisible()
  await page.goto('/violations', { waitUntil: 'domcontentloaded' })
  await expect(page.getByText('synthetic-call-001')).toBeVisible()
  await page.getByRole('row', { name: /HIGH INV-001/ }).click()
  await expect(
    page.locator('#main-content').getByRole('heading', { name: 'Call detail' }),
  ).toBeVisible()
  await page.getByRole('button', { name: 'Minimize this call' }).click()
  await expect(page.getByText(/84 original events/)).toBeVisible()
  await page.goto('/ledger', { waitUntil: 'domcontentloaded' })
  await page.getByRole('button', { name: 'Verify chain' }).click()
  await expect(page.locator('#main-content').getByText('Ledger verified')).toBeVisible()
  await page.goto('/canary', { waitUntil: 'domcontentloaded' })
  await page.getByRole('button', { name: 'Run canary batch now' }).click()
  await page.getByRole('button', { name: 'Confirm run' }).click()
  await expect(page.getByText('Missed canaries')).toBeVisible()
  await page.goto('/policy', { waitUntil: 'domcontentloaded' })
  await page.getByRole('button', { name: 'Reload policy' }).click()
  await page.getByRole('button', { name: 'Confirm reload' }).click()
  await expect(page.getByText('Policy reloaded')).toBeVisible()
})
