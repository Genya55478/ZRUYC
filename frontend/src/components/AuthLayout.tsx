import type { ReactNode } from 'react'
import Logo from './Logo'

// Shared frame for /login and /signup: dark panel on the left, card with tabs on the right.
// The tabs are plain links, so each page keeps its own address.
export default function AuthLayout({ tab, children }: { tab: 'login' | 'signup', children: ReactNode }) {
  return (
    <div className="auth">
      <aside className="auth-side">
        <Logo light />
        <div>
          <h1>One account, one chatbot, all your answers.</h1>
          <p>Sign up, upload your documents, and your chatbot is ready to go on your website in a few minutes.</p>
        </div>
        <p className="auth-note">Your files and conversations are visible only to you.</p>
      </aside>
      <main className="auth-main">
        <div className="auth-card">
          <nav className="tabs">
            <a className={tab === 'login' ? 'tab active' : 'tab'} href="/login">Log in</a>
            <a className={tab === 'signup' ? 'tab active' : 'tab'} href="/signup">Sign up</a>
          </nav>
          {children}
        </div>
      </main>
    </div>
  )
}
