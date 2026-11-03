import { AuthPanel } from './AuthPanel'
import { useEffect, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Link, useLocation } from 'react-router'
import { emailApi } from '@/api/http'
import { ApiError } from '@/api/types'
import { isMock } from '@/api'
import { Button } from '@/components/ui/button'
import { PasswordInput } from './form-fields'
import { useSession } from './session'

export function EmailError({ error }: { error: Error | null }) {
  const { t } = useTranslation()
  return error ? <p role="alert">{t('error.' + (error instanceof ApiError ? error.code : 'unknown'), { defaultValue: t('error.unknown') })}</p> : null
}

export function EmailNotice() {
  const { t } = useTranslation()
  const session = useSession()
  const mutation = useMutation({ mutationFn: emailApi.resend })
  if (isMock || !session.data || session.data.email_verified_at) return null
  return <div className="email-notice"><p>{t('email.verifyNotice')}</p>
    {session.data.email_delivery === 'failed' && !mutation.isSuccess && <p role="alert">{t('error.mail_unavailable')}</p>}
    <Button variant="outline" disabled={mutation.isPending} onClick={() => mutation.mutate()}>{t('email.resend')}</Button>
    {mutation.isSuccess && <p role="status">{t('email.sent')}</p>}<EmailError error={mutation.error} />
  </div>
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
    {!mutation.isSuccess && <Link className="training-link" to={reset ? '/recover' : '/account/profile'}>{t(reset ? 'email.recoverAction' : 'email.resend')}</Link>}
    <Link className="training-link" to={reset ? '/login' : '/account'}>{t(reset ? 'auth.login' : 'nav.account')}</Link>
  </AuthPanel>
}
