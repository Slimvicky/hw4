import { Link } from 'react-router-dom'
import { formatPrice, type ChatProduct } from '../api'
import HeartButton from './HeartButton'
import ProductImage from './ProductImage'

export default function ProductCard({ product }: { product: ChatProduct }) {
  const soldOut = product.total_stock === 0
  const someSizesOut = !soldOut && product.sizes_in_stock.length < product.sizes.length
  return (
    <Link to={`/products/${product.product_id}`} className="card">
      <div className="card-media">
        <ProductImage src={product.image_url} alt={product.name} />
        <HeartButton productId={product.product_id} name={product.name} />
        {soldOut ? (
          <span className="badge badge-out">Sold out</span>
        ) : someSizesOut ? (
          <span className="badge">Limited sizes</span>
        ) : null}
      </div>
      <div className="card-body">
        <span className="eyebrow">{product.category_name}</span>
        <h3 className="card-title">{product.name}</h3>
        <p className="card-desc">{product.short_description}</p>
        <div className="card-foot">
          <span className="price">{formatPrice(product.price)}</span>
          <span className="card-link">View →</span>
        </div>
      </div>
    </Link>
  )
}
