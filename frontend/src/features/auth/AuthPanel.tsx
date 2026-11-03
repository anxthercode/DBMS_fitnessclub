import type { ReactNode } from 'react'
import './auth.css'

export function AuthPanel({ title, description, children }: { title: string; description?: string; children: ReactNode }) {
  return <section className="container-shell page-section auth-section"><div className="auth-panel">
    <h1 className="page-title">{title}</h1>
    {description && <p className="auth-description">{description}</p>}
    <div className="auth-panel-content">{children}</div>
  </div></section>
}
