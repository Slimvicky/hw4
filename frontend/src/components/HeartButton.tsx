import { useWishlist } from '../wishlist'

export default function HeartButton({ productId, name, large = false }: { productId: string; name: string; large?: boolean }) {
  const { has, toggle } = useWishlist()
  const on = has(productId)
  return (
    <button
      type="button"
      className={`heart ${on ? 'heart-on' : ''} ${large ? 'heart-lg' : ''}`}
      aria-pressed={on}
      aria-label={on ? `Remove ${name} from wishlist` : `Save ${name} to wishlist`}
      title={on ? 'Saved to wishlist' : 'Save to wishlist'}
      onClick={(e) => {
        e.preventDefault() // the heart sits on a link to the product page
        e.stopPropagation()
        void toggle(productId)
      }}
    >
      <svg viewBox="0 0 24 24" width={large ? 22 : 18} height={large ? 22 : 18} aria-hidden="true">
        <path
          d="M12 20.5s-7.5-4.6-9.3-9.4C1.5 7.9 3.6 4.5 7 4.5c2 0 3.6 1.1 5 2.9 1.4-1.8 3-2.9 5-2.9 3.4 0 5.5 3.4 4.3 6.6-1.8 4.8-9.3 9.4-9.3 9.4Z"
          fill={on ? 'currentColor' : 'none'}
          stroke="currentColor"
          strokeWidth="1.7"
          strokeLinejoin="round"
        />
      </svg>
      {large && <span>{on ? 'Saved to wishlist' : 'Save to wishlist'}</span>}
    </button>
  )
}
