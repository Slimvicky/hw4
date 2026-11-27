import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, ApiError } from '../api'

type Fields = { first_name: string; last_name: string; email: string; password: string; confirm_password: string }
const EMPTY: Fields = { first_name: '', last_name: '', email: '', password: '', confirm_password: '' }
const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/

// Checked in the browser for quick feedback, and checked again on the server.
function validate(f: Fields): Partial<Record<keyof Fields, string>> {
  const e: Partial<Record<keyof Fields, string>> = {}
  if (!f.first_name.trim()) e.first_name = 'Please enter your first name.'
  if (!f.last_name.trim()) e.last_name = 'Please enter your last name.'
  if (!f.email.trim()) e.email = 'Please enter your email address.'
  else if (!EMAIL_RE.test(f.email.trim())) e.email = 'Please enter a valid email address.'
  if (!f.password) e.password = 'Please choose a password.'
  else if (f.password.length < 8) e.password = 'Your password needs at least 8 characters.'
  if (!f.confirm_password) e.confirm_password = 'Please confirm your password.'
  else if (f.password && f.password !== f.confirm_password) e.confirm_password = "Passwords don't match."
  return e
}

export default function Register() {
  const navigate = useNavigate()
  const [fields, setFields] = useState<Fields>(EMPTY)
  const [errors, setErrors] = useState<Partial<Record<keyof Fields, string>>>({})
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)

  const set = (k: keyof Fields) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setFields((f) => ({ ...f, [k]: e.target.value }))

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setFormError('')
    const found = validate(fields)
    setErrors(found)
    if (Object.keys(found).length) {
      setFormError('Please fix the highlighted fields.')
      return
    }
    setBusy(true)
    try {
      await api.register(fields)
      navigate('/login', { state: { registered: true, email: fields.email.trim() } })
    } catch (err) {
      if (err instanceof ApiError) {
        setErrors(err.fieldErrors as Partial<Record<keyof Fields, string>>)
        setFormError(err.message)
      } else setFormError('Something went wrong. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  const field = (k: keyof Fields, label: string, type = 'text', autoComplete?: string) => (
    <label className={`field ${errors[k] ? 'field-error' : ''}`}>
      <span>{label}</span>
      <input
        type={type}
        value={fields[k]}
        onChange={set(k)}
        autoComplete={autoComplete}
        aria-invalid={!!errors[k]}
        aria-describedby={errors[k] ? `${k}-error` : undefined}
      />
      {errors[k] && (
        <small id={`${k}-error`} className="field-msg">
          {errors[k]}
        </small>
      )}
    </label>
  )

  return (
    <div className="auth-page">
      <div className="auth-card">
        <span className="eyebrow">Join Campus Customs</span>
        <h1>Create account</h1>
        <p className="muted">Save time on every visit, and get personal help from our shopping assistant.</p>
        {formError && (
          <div className="alert alert-error" role="alert">
            {formError}
          </div>
        )}
        <form onSubmit={onSubmit} noValidate>
          <div className="field-row">
            {field('first_name', 'First name', 'text', 'given-name')}
            {field('last_name', 'Last name', 'text', 'family-name')}
          </div>
          {field('email', 'Email address', 'email', 'email')}
          {field('password', 'Password (at least 8 characters)', 'password', 'new-password')}
          {field('confirm_password', 'Confirm password', 'password', 'new-password')}
          <button className="btn btn-primary btn-block" type="submit" disabled={busy}>
            {busy ? 'Creating account…' : 'Create account'}
          </button>
        </form>
        <p className="auth-switch">
          Already have an account? <Link to="/login">Log in</Link>
        </p>
      </div>
    </div>
  )
}
