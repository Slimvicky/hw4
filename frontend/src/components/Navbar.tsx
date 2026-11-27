import { useEffect, useState } from 'react'
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'
import { useWishlist } from '../wishlist'
import { Crest } from './Motifs'

export default function Navbar() {
  const { user, ready, logout } = useAuth()
  const { ids } = useWishlist()
  const [open, setOpen] = useState(false)
  const { pathname } = useLocation()
  const navigate = useNavigate()

  useEffect(() => setOpen(false), [pathname])
  const [scrolled, setScrolled] = useState(false)
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24)
    onScroll()
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  const onLogout = async () => {
    await logout()
    navigate('/')
  }

  return (
    <header className={`site-header ${scrolled ? 'is-scrolled' : ''}`}>
      <div className="announcement">
        <span className="ann-long">Officially licensed Yale apparel · Live stock by size · Ask our Bulldog Concierge for gift ideas</span>
        <span className="ann-short">Officially licensed Yale apparel</span>
      </div>
      <nav className="nav container" aria-label="Main">
        <Link to="/" className="brand" aria-label="Campus Customs home">
          <span className="brand-mark">
            <Crest className="brand-crest" />
          </span>
          <span className="brand-text">
            <span className="brand-name">Campus Customs</span>
            <span className="brand-sub">New Haven · Yale</span>
          </span>
        </Link>

        <button
          className="nav-toggle"
          aria-expanded={open}
          aria-controls="nav-links"
          onClick={() => setOpen((o) => !o)}
        >
          <span className="sr-only">Menu</span>
          <span aria-hidden="true">{open ? '✕' : '☰'}</span>
        </button>

        <div id="nav-links" className={`nav-links ${open ? 'open' : ''}`}>
          <NavLink to="/" end>
            Home
          </NavLink>
          <NavLink to="/products">Products</NavLink>
          <NavLink to="/about">About Us</NavLink>
          <NavLink to="/wishlist" className="nav-wish" aria-label={`Wishlist, ${ids.length} saved`}>
            <svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true">
              <path d="M12 20.5s-7.5-4.6-9.3-9.4C1.5 7.9 3.6 4.5 7 4.5c2 0 3.6 1.1 5 2.9 1.4-1.8 3-2.9 5-2.9 3.4 0 5.5 3.4 4.3 6.6-1.8 4.8-9.3 9.4-9.3 9.4Z" fill={ids.length ? 'currentColor' : 'none'} stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
            </svg>
            Wishlist{ids.length > 0 && <span className="nav-count">{ids.length}</span>}
          </NavLink>
          <span className="nav-divider" aria-hidden="true" />
          {!ready ? null : user ? (
            <>
              <NavLink to="/account" className="nav-greeting">
                Hi, {user.first_name}
              </NavLink>
              <button className="btn btn-ghost btn-sm" onClick={onLogout}>
                Log out
              </button>
            </>
          ) : (
            <>
              <NavLink to="/login">Log in</NavLink>
              <NavLink to="/register" className="btn btn-primary btn-sm nav-cta">
                Create account
              </NavLink>
            </>
          )}
        </div>
      </nav>
    </header>
  )
}
