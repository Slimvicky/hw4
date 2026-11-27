import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Product } from '../api'
import { useAuth } from '../auth'
import ProductCard from '../components/ProductCard'
import { useWishlist } from '../wishlist'

export default function Wishlist() {
  const { ids, ready } = useWishlist()
  const { user } = useAuth()
  const [all, setAll] = useState<Product[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .products({})
      .then((r) => setAll(r.products))
      .catch((e: Error) => setError(e.message))
  }, [])

  const byId = new Map((all ?? []).map((p) => [p.product_id, p]))
  const items = ids.map((id) => byId.get(id)).filter((p): p is Product => !!p)

  return (
    <div className="container page">
      <header className="page-head">
        <span className="eyebrow">Saved for later</span>
        <h1>Your wishlist</h1>
        <p className="muted">
          {user
            ? 'Saved to your account, so it will be here next time you sign in.'
            : 'Saved in this browser only. Log in or create an account to keep your wishlist across visits.'}
        </p>
      </header>
      {error ? (
        <div className="alert alert-error">{error}</div>
      ) : !ready || all === null ? (
        <div className="product-grid">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="card skeleton" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="empty">
          <h3>Your wishlist is empty</h3>
          <p className="muted">Tap the heart on any product to save it here.</p>
          <Link to="/products" className="btn btn-primary">
            Browse products
          </Link>
        </div>
      ) : (
        <>
          <p className="result-count">
            {items.length} saved {items.length === 1 ? 'item' : 'items'}
          </p>
          <div className="product-grid">
            {items.map((p) => (
              <ProductCard key={p.product_id} product={p} />
            ))}
          </div>
        </>
      )}
    </div>
  )
}
