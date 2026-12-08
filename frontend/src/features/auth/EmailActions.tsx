import { AuthPanel } from './AuthPanel'
import { useEffect, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Link, useLocation } from 'react-router'
import { emailApi } from '@/api/http'
import { ApiError, type LoginInput, type VerificationRequired } from '@/api/types'
import { isMock } from '@/api'
import { Button } from '@/components/ui/button'
import { PasswordInput } from './form-fields'

export function EmailError({ error }: { error: Error | null }) {
  const { t } = useTranslation()
  return error ? <p role="alert">{t('error.' + (error instanceof ApiError ? error.code : 'unknown'), { defaultValue: t('error.unknown') })}</p> : null
}

export function VerificationNotice({ credentials, delivery, children }: {
  credentials: LoginInput
  delivery?: VerificationRequired['email_delivery']
  children: React.ReactNode
}) {
  const { t } = useTranslation()
  const mutation = useMutation({ mutationFn: () => emailApi.resend(credentials), gcTime: 0 })
  return <section className="email-notice" aria-labelledby="verification-heading">
    <h2 id="verification-heading" className="text-xl font-semibold">{t('email.verifyTitle')}</h2>
    <p className="break-all text-sm">{credentials.email}</p>
    <p role="status">{t(mutation.isSuccess || (delivery === 'sent' && !mutation.isError) ? 'email.sent' : 'email.verifyNotice')}</p>
    {delivery === 'failed' && mutation.isIdle && <p role="alert">{t('error.mail_unavailable')}</p>}
    <EmailError error={mutation.error} />
    <div className="flex flex-wrap items-center gap-3">
      <Button variant="outline" disabled={mutation.isPending} onClick={() => mutation.mutate()}>{t(mutation.isPending ? 'auth.submitting' : 'email.resend')}</Button>
      {children}
    </div>
  </section>
}

export function EmailTokenPage({ reset = false }: { reset?: boolean }) {
  const { t } = useTranslation()
  const location = useLocation()
  const client = useQueryClient()
  const [token, setToken] = useState(() => new URLSearchParams(location.hash.slice(1)).get('token') || '')
  useEffect(() => { if (token) window.history.replaceState(window.history.state, '', location.pathname + location.search) }, [token, location.pathname, location.search])
  const [password, setPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const mutation = useMutation({
    mutationFn: () => reset ? emailApi.reset(token, password) : emailApi.verify(token),
    onSuccess: async () => {
      window.history.replaceState(window.history.state, '', location.pathname)
      await client.cancelQueries({ queryKey: ['account'] })
      client.removeQueries({ queryKey: ['account'] })
      await client.cancelQueries({ queryKey: ['session'] })
      if (reset) client.setQueryData(['session'], null)
      else await client.invalidateQueries({ queryKey: ['session'] })
    },
  })
  const resetMutation = mutation.reset
  useEffect(() => {
    const readNewLink = () => {
      const nextToken = new URLSearchParams(window.location.hash.slice(1)).get('token')
      if (!nextToken) return
      setToken(nextToken)
      setPassword('')
      setConfirmation('')
      resetMutation()
      window.history.replaceState(window.history.state, '', window.location.pathname + window.location.search)
    }
    window.addEventListener('hashchange', readNewLink)
    return () => window.removeEventListener('hashchange', readNewLink)
  }, [resetMutation])
  return <AuthPanel title={t(reset ? 'email.resetTitle' : 'email.verifyTitle')} description={t(reset ? 'email.resetDescription' : 'email.verifyDescription')}>
    {isMock ? <p>{t('email.httpOnly')}</p> : mutation.isSuccess ? <p className="auth-success" role="status">{t(reset ? 'email.resetDone' : 'email.verified')}</p> : <form onSubmit={event => { event.preventDefault(); mutation.mutate() }}>
      {reset && <><div><label className="field-label" htmlFor="new-password">{t('auth.password')}</label><PasswordInput id="new-password" required minLength={8} maxLength={128} autoComplete="new-password" value={password} disabled={mutation.isPending} onChange={e => setPassword(e.target.value)} /></div>
        <div><label className="field-label" htmlFor="confirm-password">{t('auth.confirmPassword')}</label><PasswordInput id="confirm-password" required minLength={8} maxLength={128} autoComplete="new-password" value={confirmation} disabled={mutation.isPending} onChange={e => setConfirmation(e.target.value)} /></div>
        {confirmation && confirmation !== password && <p role="alert">{t('auth.passwordMismatch')}</p>}</>}
      {!token && <p role="alert">{t('error.invalid_token')}</p>}
      <Button className="mt-5" disabled={!token || mutation.isPending || (reset && (!password.trim() || password !== confirmation))}>{t(reset ? 'email.resetAction' : 'email.verifyAction')}</Button>
      <EmailError error={mutation.error} />
    </form>}
    {reset && !mutation.isSuccess && <Link className="training-link" to="/recover">{t('email.recoverAction')}</Link>}
    <Link className="training-link" to="/login">{t('auth.login')}</Link>
  </AuthPanel>
}
