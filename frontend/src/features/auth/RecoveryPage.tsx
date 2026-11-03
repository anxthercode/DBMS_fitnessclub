import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Link } from 'react-router'
import { useTranslation } from 'react-i18next'
import { api, isMock } from '@/api'
import { emailApi } from '@/api/http'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { AuthPanel } from './AuthPanel'
import { EmailError } from './EmailActions'

export function RecoveryPage() {
  const { t } = useTranslation()
  const [email, setEmail] = useState('')
  const mutation = useMutation({ mutationFn: () => isMock ? api.recoverDemoPassword(email) : emailApi.forgot(email) })
  return <AuthPanel title={t('auth.recovery')} description={t('email.recoveryNote')}>
    {mutation.isSuccess ? <p className="auth-success" role="status">{t('email.recoveryAccepted')}</p> : <form onSubmit={e => { e.preventDefault(); mutation.mutate() }}>
      <div><label className="field-label" htmlFor="recovery-email">{t('auth.email')}</label><Input id="recovery-email" type="email" required maxLength={254} autoComplete="email" autoCapitalize="none" disabled={mutation.isPending} value={email} onChange={e => { setEmail(e.target.value); mutation.reset() }} /></div>
      <EmailError error={mutation.error} /><Button disabled={mutation.isPending}>{t(mutation.isPending ? 'auth.submitting' : 'email.recoverAction')}</Button>
    </form>}
    <Link className="training-link" to="/login">{t('auth.login')}</Link>
  </AuthPanel>
}
