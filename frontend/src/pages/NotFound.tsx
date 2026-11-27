import { Link } from 'react-router-dom'

export default function NotFound() {
  return (
    <div className="container page empty">
      <span className="eyebrow">404</span>
      <h1>We couldn't find that page</h1>
      <p className="muted">It may have moved, or the link might be incorrect.</p>
      <Link to="/" className="btn btn-primary">
        Back to home
      </Link>
    </div>
  )
}
