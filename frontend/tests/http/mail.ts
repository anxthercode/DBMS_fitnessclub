import { createHash } from 'node:crypto'
import { readFile } from 'node:fs/promises'
import { expect, type Page } from '@playwright/test'

export async function letter(email: string, purpose: string) {
  const filename = '../backend/.local/browser-mail/' + createHash('sha256').update(email).digest('hex') + '.json'
  let result: { purpose: string; token: string } | undefined
  await expect.poll(async () => {
    try { result = JSON.parse(await readFile(filename, 'utf8')); return result?.purpose } catch { return '' }
  }).toBe(purpose)
  return result!
}

export async function confirmEmail(page: Page, email: string) {
  const message = await letter(email, 'verify')
  await page.goto('/verify-email#token=' + message.token)
  await expect(page).toHaveURL(/\/verify-email$/)
  await page.getByRole('button', { name: 'Подтвердить email', exact: true }).click()
  await expect(page.getByRole('status')).toContainText('Почта подтверждена')
}

export async function fillLogin(page: Page, email: string, password: string) {
  await page.getByLabel('Электронная почта').fill(email)
  await page.getByLabel('Пароль', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Войти в аккаунт' }).click()
}
