import { Component, type ReactNode } from 'react'

// If one page hits an unexpected error, show a friendly message instead of a blank site.
// The header, footer and chat keep working.
export default class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    if (!this.state.failed) return this.props.children
    return (
      <div className="container page empty">
        <h1>Something went wrong</h1>
        <p className="muted">This page couldn't be displayed. Please refresh, or go back to the home page.</p>
        <a className="btn btn-primary" href="/">
          Back to home
        </a>
      </div>
    )
  }
}
