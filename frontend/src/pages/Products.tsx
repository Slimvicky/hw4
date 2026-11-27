import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, formatPrice, type Filters, type Product } from '../api'
import ProductCard from '../components/ProductCard'
import { useChat } from '../chat'

const PRICE_BANDS = [
  { value: '', label: 'Any price' },
  { value: '0-40', label: 'Under $40' },
  { value: '0-50', label: 'Under $50' },
  { value: '0-60', label: 'Under $60' },
  { value: '0-75', label: 'Under $75' },
  { value: '75-', label: '$75 and up' },
]

export default function Products() {
  const [params, setParams] = useSearchParams()
  const [filters, setFilters] = useState<Filters | null>(null)
  const [products, setProducts] = useState<Product[] | null>(null)
  const [error, setError] = useState('')
  const [search, setSearch] = useState(params.get('q') ?? '')
  const [reload, setReload] = useState(0)

  const q = params.get('q') ?? ''
  const category = params.get('category') ?? ''
  const color = params.get('color') ?? ''
  const price = params.get('price') ?? ''
  const sort = params.get('sort') ?? 'featured'
  const inStock = params.get('in_stock') === '1'
  const size = params.get('size') ?? ''
  const collection = params.get('collection') ?? ''
  const [collectionName, setCollectionName] = useState('')

  useEffect(() => {
    api.filters().then(setFilters).catch(() => setFilters(null))
  }, [reload])

  useEffect(() => setSearch(q), [q])

  useEffect(() => {
    const [min, max] = price.split('-')
    const query: Record<string, string> = { sort }
    if (q) query.q = q
    if (category) query.category = category
    if (color) query.color = color
    if (min) query.min_price = min
    if (max) query.max_price = String(Number(max) - 0.01)
    if (inStock) query.in_stock = 'true'
    if (size) query.size = size
    if (collection) query.collection = collection
    setError('')
    setProducts(null)
    api
      .products(query)
      .then((r) => setProducts(r.products))
      .catch((e: Error) => setError(e.message))
  }, [q, category, color, price, sort, inStock, size, collection, reload])

  useEffect(() => {
    if (!collection) return setCollectionName('')
    api.collections().then((r) => setCollectionName(r.collections.find((c) => c.slug === collection)?.name ?? '')).catch(() => undefined)
  }, [collection])

  const update = (key: string, value: string) => {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    setParams(next, { replace: true })
  }

  const clearAll = () => {
    setSearch('')
    setParams({}, { replace: true })
  }

  const chat = useChat()
  const assistantView = params.get('view') === 'assistant'

  if (assistantView) {
    const r = chat.results
    const backToCatalogue = () => {
      chat.clearResults()
      setParams({}, { replace: false })
    }
    return (
      <div className="container page">
        <header className="page-head assistant-head">
          <span className="eyebrow">
            <span className="dot dot-on" /> Found by your shopping assistant
          </span>
          <h1>{r ? r.heading : 'Assistant results'}</h1>
          <div className="assistant-meta">
            {r && (
              <span className="muted">
                {r.products.length} {r.products.length === 1 ? 'product matches' : 'products match'} “{r.query}”
              </span>
            )}
            <button className="btn btn-ghost btn-sm" onClick={backToCatalogue}>
              ← Back to full catalogue
            </button>
          </div>
        </header>
        {chat.sending && (
          <div className="updating" role="status">
            <span className="spinner" /> Your assistant is searching…
          </div>
        )}
        {!r ? (
          <div className="empty">
            <h3>No assistant results to show</h3>
            <p className="muted">Ask the shopping assistant to find something, and the matching products will appear here.</p>
            <button className="btn btn-primary" onClick={() => chat.setOpen(true)}>
              Open the assistant
            </button>
          </div>
        ) : r.products.length === 0 ? (
          <div className="empty">
            <h3>No matching products</h3>
            <p className="muted">We couldn't find anything for that request. Try asking another way, or browse everything.</p>
            <button className="btn btn-primary" onClick={backToCatalogue}>
              Browse the full catalogue
            </button>
          </div>
        ) : (
          <div className={`product-grid ${chat.sending ? 'is-updating' : ''}`}>
            {r.products.map((p) => (
              <ProductCard key={p.product_id} product={p} />
            ))}
          </div>
        )}
      </div>
    )
  }

  const active = [q, category, color, price, size, collection, inStock ? '1' : ''].filter(Boolean).length
  const catName = filters?.categories.find((c) => c.slug === category)?.name

  return (
    <div className="container page">
      <header className="page-head">
        <span className="eyebrow">The collection</span>
        <h1>{collectionName || catName || 'All products'}</h1>
        <p className="muted">
          {filters ? `${filters.product_count} pieces of Yale apparel, priced ${formatPrice(filters.price_min)} – ${formatPrice(filters.price_max)}.` : ' '}
        </p>
      </header>

      <form
        className="search-bar"
        role="search"
        onSubmit={(e) => {
          e.preventDefault()
          update('q', search.trim())
        }}
      >
        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search, e.g. “navy sweatshirt”, “dad”, “Davenport”"
          aria-label="Search products"
        />
        <button className="btn btn-primary" type="submit">
          Search
        </button>
      </form>

      <div className="filters">
        <div className="chip-row" role="group" aria-label="Category">
          <button className={`chip ${!category ? 'chip-on' : ''}`} onClick={() => update('category', '')}>
            All
          </button>
          {filters?.categories.map((c) => (
            <button
              key={c.slug}
              className={`chip ${category === c.slug ? 'chip-on' : ''}`}
              onClick={() => update('category', category === c.slug ? '' : c.slug)}
            >
              {c.name} <span className="chip-count">{c.count}</span>
            </button>
          ))}
        </div>
        <div className="filter-row">
          <label>
            Color
            <select value={color} onChange={(e) => update('color', e.target.value)}>
              <option value="">Any color</option>
              {filters?.colors.map((c) => (
                <option key={c.slug} value={c.slug}>
                  {c.name} ({c.count})
                </option>
              ))}
            </select>
          </label>
          <label>
            Size in stock
            <select value={size} onChange={(e) => update('size', e.target.value)}>
              <option value="">Any size</option>
              {['XS', 'S', 'M', 'L', 'XL', 'XXL'].map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>
          <label>
            Price
            <select value={price} onChange={(e) => update('price', e.target.value)}>
              {PRICE_BANDS.map((b) => (
                <option key={b.value} value={b.value}>
                  {b.label}
                </option>
              ))}
            </select>
          </label>
          <label>
            Sort
            <select value={sort} onChange={(e) => update('sort', e.target.value === 'featured' ? '' : e.target.value)}>
              <option value="featured">Name (A–Z)</option>
              <option value="price-asc">Price: low to high</option>
              <option value="price-desc">Price: high to low</option>
            </select>
          </label>
          <label className="check">
            <input type="checkbox" checked={inStock} onChange={(e) => update('in_stock', e.target.checked ? '1' : '')} />
            In stock only
          </label>
          {active > 0 && (
            <button className="btn btn-ghost btn-sm" onClick={clearAll}>
              Clear filters
            </button>
          )}
        </div>
      </div>

      {error ? (
        <div className="alert alert-error" role="alert">
          {error}{' '}
          <button className="btn btn-ghost btn-sm" onClick={() => setReload((n) => n + 1)}>
            Try again
          </button>
        </div>
      ) : products === null ? (
        <div className="product-grid">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="card skeleton" />
          ))}
        </div>
      ) : products.length === 0 ? (
        <div className="empty">
          <h3>No products match your search</h3>
          <p className="muted">Try a different word, or clear the filters to see everything.</p>
          <button className="btn btn-primary" onClick={clearAll}>
            Clear filters
          </button>
        </div>
      ) : (
        <>
          <p className="result-count">
            <strong>{products.length}</strong> {products.length === 1 ? 'product matches' : 'products match'}
            {active > 0 ? ' your selection' : ''}
          </p>
          <div className="product-grid">
            {products.map((p) => (
              <ProductCard key={p.product_id} product={p} />
            ))}
          </div>
        </>
      )}
    </div>
  )
}
