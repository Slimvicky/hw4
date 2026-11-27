import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, ApiError, formatPrice, type Product } from '../api'
import HeartButton from '../components/HeartButton'
import ProductImage from '../components/ProductImage'

export default function ProductDetail() {
  const { id = '' } = useParams()
  const [product, setProduct] = useState<Product | null>(null)
  const [error, setError] = useState<{ message: string; notFound: boolean } | null>(null)
  const [selected, setSelected] = useState('')

  useEffect(() => {
    setProduct(null)
    setError(null)
    setSelected('')
    api
      .product(id)
      .then(setProduct)
      .catch((e: ApiError) => setError({ message: e.message, notFound: e.status === 404 }))
  }, [id])

  if (error) {
    return (
      <div className="container page empty">
        <h1>{error.notFound ? 'Product not found' : 'Something went wrong'}</h1>
        <p className="muted">{error.message}</p>
        <Link to="/products" className="btn btn-primary">
          Back to all products
        </Link>
      </div>
    )
  }

  if (!product) {
    return (
      <div className="container page">
        <div className="detail-grid">
          <div className="detail-media skeleton" />
          <div className="skeleton" style={{ height: 320 }} />
        </div>
      </div>
    )
  }

  const chosen = product.sizes.find((s) => s.size === selected)
  const soldOut = product.total_stock === 0

  return (
    <div className="container page">
      <nav className="breadcrumbs" aria-label="Breadcrumb">
        <Link to="/products">Products</Link>
        <span>/</span>
        <Link to={`/products?category=${product.category}`}>{product.category_name}</Link>
        <span>/</span>
        <span aria-current="page">{product.name}</span>
      </nav>

      <div className="detail-grid">
        <div className="detail-media">
          <ProductImage src={product.image_url} alt={product.name} />
        </div>

        <div className="detail-info">
          <span className="eyebrow">{product.garment_type}</span>
          <h1>{product.name}</h1>
          <div className="detail-price-row">
            <div className="detail-price">{formatPrice(product.price)}</div>
            <HeartButton productId={product.product_id} name={product.name} large />
          </div>
          <p className={product.description_missing ? 'muted' : ''}>{product.description}</p>

          {product.colors.length > 0 && (
            <p className="detail-colors">
              <strong>Colors:</strong> {product.colors.join(', ')}
            </p>
          )}

          <div className="size-block">
            <div className="size-head">
              <strong>Size</strong>
              {soldOut ? (
                <span className="stock stock-out">Sold out in every size</span>
              ) : (
                <span className="muted">
                  {product.sizes_in_stock.length} of {product.sizes.length} sizes in stock
                </span>
              )}
            </div>
            {product.sizes.length === 0 ? (
              <p className="muted">Size and stock information isn't available for this product.</p>
            ) : (
              <div className="size-grid" role="radiogroup" aria-label="Choose a size">
                {product.sizes.map((s) => (
                  <button
                    key={s.size}
                    role="radio"
                    aria-checked={selected === s.size}
                    className={`size ${selected === s.size ? 'size-on' : ''} ${!s.in_stock ? 'size-out' : ''} ${s.low_stock ? 'size-low' : ''}`}
                    onClick={() => setSelected(s.size)}
                    title={s.in_stock ? `${s.quantity} in stock` : 'Sold out'}
                  >
                    <span>{s.size}</span>
                    <small>{s.in_stock ? (s.low_stock ? `Only ${s.quantity} left` : 'In stock') : 'Sold out'}</small>
                  </button>
                ))}
              </div>
            )}
            <div className="size-legend" aria-hidden="true">
              <span>
                <i style={{ background: 'var(--green)' }} />
                In stock
              </span>
              <span>
                <i style={{ background: 'var(--amber)' }} />
                Only a few left
              </span>
              <span>
                <i style={{ background: 'var(--sand)' }} />
                Sold out
              </span>
            </div>
            <div className="stock-line" aria-live="polite">
              {chosen ? (
                chosen.in_stock ? (
                  <span className={`stock ${chosen.low_stock ? 'stock-low' : 'stock-in'}`}>
                    Size {chosen.size}: {chosen.quantity} in stock{chosen.low_stock ? ' (almost gone)' : ''}
                  </span>
                ) : (
                  <span className="stock stock-out">Size {chosen.size} is currently sold out.</span>
                )
              ) : (
                !soldOut && <span className="muted">Select a size to see availability.</span>
              )}
            </div>
          </div>

          <div className="detail-note">
            Online checkout isn't available on this demo site yet. Questions about sizing or gifts? Ask our shopping
            assistant using the chat button.
          </div>
        </div>
      </div>
    </div>
  )
}
