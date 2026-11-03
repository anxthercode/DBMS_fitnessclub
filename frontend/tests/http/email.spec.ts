import { createHash, randomUUID } from 'node:crypto'
import { readFile } from 'node:fs/promises'
import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'

async function letter(email: string, purpose: string) {
  const filename = '../backend/.local/browser-mail/' + createHash('sha256').update(email).digest('hex') + '.json'
  let result: { purpose: string; token: string } | undefined
  await expect.poll(async () => {
    try { result = JSON.parse(await readFile(filename, 'utf8')); return result?.purpose } catch { return '' }
  }).toBe(purpose)
  return result!
}

test('email verification and password recovery use single-use links and revoke the old session', async ({ page }, testInfo) => {
  test.setTimeout(90_000)
  await page.setViewportSize({ width: 1440, height: 1000 })
  const email = `mail-${randomUUID()}@example.com`
  const password = 'Mail-test-2026!'
  await page.goto('/register')
  await page.getByLabel('Имя', { exact: true }).fill('Почтовый')
  await page.getByLabel('Фамилия', { exact: true }).fill('Тест')
  await page.getByLabel('Электронная почта').fill(email)
  await page.getByLabel('Пароль', { exact: true }).fill(password)
  await page.getByLabel('Повторите пароль', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Создать аккаунт', exact: true }).click()
  await expect(page).toHaveURL(/\/account$/)
  const verification = await letter(email, 'verify')
  await page.goto('/verify-email#token=' + verification.token)
  await expect(page).toHaveURL(/\/verify-email$/)
  await page.getByRole('button', { name: 'Подтвердить email', exact: true }).click()
  await expect(page.getByRole('status')).toContainText('Почта подтверждена')
  await page.goto('/account/profile')
  await expect(page.getByText('Почта подтверждена', { exact: true })).toBeVisible()
  await expect(page.locator('.email-notice')).toHaveCount(0)
  const oldSession = (await page.context().cookies()).find(cookie => cookie.name === 'northside_session')!.value
  await page.context().clearCookies()
  await page.goto('/login')
  await page.getByRole('link', { name: 'Забыли пароль?', exact: true }).click()
  await page.getByLabel('Электронная почта').fill(email)
  await page.getByRole('button', { name: 'Отправить ссылку', exact: true }).click()
  await expect(page.getByRole('status')).toContainText('Если аккаунт существует')
  const recovery = await letter(email, 'reset')
  await page.goto('/reset-password#token=' + recovery.token)
  await page.getByLabel('Пароль', { exact: true }).fill('Changed-mail-2026!')
  await page.getByLabel('Повторите пароль', { exact: true }).fill('Does-not-match!')
  await expect(page.getByRole('button', { name: 'Изменить пароль', exact: true })).toBeDisabled()
  await page.getByLabel('Повторите пароль', { exact: true }).fill('Changed-mail-2026!')
  await page.screenshot({ path: testInfo.outputPath('reset-password-desktop.png'), fullPage: true })
  const scan = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()
  expect(scan.violations.map(v => v.id)).toEqual([])
  await page.getByRole('button', { name: 'Изменить пароль', exact: true }).click()
  await expect(page.getByRole('status')).toContainText('Пароль изменён')
  const revoked = await page.request.get('http://127.0.0.1:8001/api/v1/auth/session', { headers: { Cookie: 'northside_session=' + oldSession } })
  expect(revoked.status()).toBe(401)
  await page.goto('/reset-password#token=' + recovery.token)
  await page.getByLabel('Пароль', { exact: true }).fill('Replayed-password!')
  await page.getByLabel('Повторите пароль', { exact: true }).fill('Replayed-password!')
  await page.getByRole('button', { name: 'Изменить пароль', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText('Ссылка недействительна')
  await page.goto('/login')
  await page.getByLabel('Электронная почта').fill(email)
  await page.getByLabel('Пароль', { exact: true }).fill('Changed-mail-2026!')
  await page.getByRole('button', { name: 'Войти в аккаунт' }).click()
  await expect(page).toHaveURL(/\/account$/)
})
