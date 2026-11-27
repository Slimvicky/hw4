import { useState } from 'react'

// Shows the product photo; if it can't be loaded, shows a tidy placeholder instead of a broken image.
export default function ProductImage({ src, alt, className = '' }: { src: string; alt: string; className?: string }) {
  const [failed, setFailed] = useState(false)
  if (failed || !src) {
    return (
      <div className={`img-fallback ${className}`} role="img" aria-label={`${alt}: image unavailable`}>
        <span className="img-fallback-mark">C</span>
        <span>Image unavailable</span>
      </div>
    )
  }
  return <img src={src} alt={alt} className={className} loading="lazy" onError={() => setFailed(true)} />
}
