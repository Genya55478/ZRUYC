import { useState, type SubmitEvent } from 'react'
import AuthLayout from '../components/AuthLayout'

export default function SignupPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState<string | null>(null)
  const [createdEmail, setCreatedEmail] = useState<string | null>(null)

  async function handleSubmit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault()
    setMessage(null)
    try {
      const res = await fetch('/api/signup', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({email, password}),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail)
      setCreatedEmail(data.email)
    } catch (err) {
      setMessage(err instanceof Error ? err.message : String(err))
    }
  }

  return (
    <AuthLayout tab="signup">
      <div className="auth-head">
        <h2>Create your account</h2>
        <p className="muted">One account, one chatbot for your company.</p>
      </div>
      {createdEmail ? (
        <div className="form">
          <p className="alert alert-success">Account created for <strong>{createdEmail}</strong>.</p>
          <a className="btn btn-primary btn-block" href="/login">Log in now</a>
        </div>
      ) : (
        <form className="form" onSubmit={handleSubmit}>
          <label className="field">
            <span>Email</span>
            <input
              className="input"
              type="email"
              placeholder="you@company.com"
              value={email}
              onChange={(e) => {
                setEmail(e.target.value)
                e.target.setCustomValidity('')
              }}
              // same rule as the server (auth.py EMAIL_RE): needs a dot and an ending like .com
              pattern="[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}"
              maxLength={254}
              onInvalid={(e) => e.currentTarget.setCustomValidity('Please enter a valid email address, like name@company.com')}
              required
            />
          </label>
          <label className="field">
            <span>Password</span>
            <input
              className="input"
              type="password"
              placeholder="At least 8 characters"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              minLength={8}
              required
            />
          </label>
          {message && <p className="alert">{message}</p>}
          <button type="submit" className="btn btn-primary btn-block">Create account</button>
        </form>
      )}
    </AuthLayout>
  )
}
