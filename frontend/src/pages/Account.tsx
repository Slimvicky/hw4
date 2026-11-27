import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../api'
import { useAuth } from '../auth'

// A page that only works when signed in. The server checks the session on every request.
export default function Account() {
  const { user, ready } = useAuth()
  const [state, setState] = useState<'loading' | 'ok' | 'signed-out' | 'error'>('loading')
  const [name, setName] = useState('')

  useEffect(() => {
    if (!ready) return
    api
      .account()
      .then((r) => {
        setName(r.first_name)
        setState('ok')
      })
      .catch((e: ApiError) => setState(e.status === 401 ? 'signed-out' : 'error'))
  }, [ready, user])

  if (state === 'loading') return <div className="container page" />
  if (state === 'signed-out')
    return (
      <div className="auth-page">
        <div className="auth-card">
          <h1>Please log in</h1>
          <p className="muted">You need to be signed in to view your account.</p>
          <Link to="/login" className="btn btn-primary btn-block">
            Log in
          </Link>
        </div>
      </div>
    )
  if (state === 'error')
    return (
      <div className="container page empty">
        <h1>Something went wrong</h1>
        <p className="muted">We couldn't load your account. Please try again.</p>
      </div>
    )
  return (
    <div className="auth-page">
      <div className="auth-card">
        <span className="eyebrow">Your account</span>
        <h1>Welcome, {name}</h1>
        <p className="muted">You're signed in. Your session stays active as you browse, until you log out.</p>
        <Link to="/products" className="btn btn-primary btn-block">
          Continue shopping
        </Link>
      </div>
    </div>
  )
}
