import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Collection, type Filters, type Product } from '../api'
import { ArcadeBorder, ArchWindow, Crest } from '../components/Motifs'
import ProductCard from '../components/ProductCard'
import ProductImage from '../components/ProductImage'
import { useChat } from '../chat'

const COLLECTION_STYLE: Record<string, { tone: string; label: string }> = {
  'campus-essentials': { tone: 'tone-ivory', label: 'For every day on campus' },
  'everyday-classics': { tone: 'tone-white', label: 'Timeless and easy' },
  'game-day': { tone: 'tone-blue', label: 'Bulldog spirit' },
  gifts: { tone: 'tone-gold', label: 'For the people who cheer you on' },
}

export default function Home() {
  const [featured, setFeatured] = useState<Product[]>([])
  const [collections, setCollections] = useState<Collection[]>([])
  const [filters, setFilters] = useState<Filters | null>(null)
  const [error, setError] = useState('')
  const chat = useChat()

  useEffect(() => {
    Promise.all([api.featured(), api.collections(), api.filters()])
      .then(([f, c, fl]) => {
        setFeatured(f.products)
        setCollections(c.collections)
        setFilters(fl)
      })
      .catch((e: Error) => setError(e.message))
  }, [])

  const heroImages = featured.slice(0, 3)

  return (
    <>
      <section className="hero">
        <ArchWindow className="hero-arch hero-arch-left" />
        <ArchWindow className="hero-arch hero-arch-right" />
        <div className="container hero-grid">
          <div className="hero-copy reveal">
            <span className="eyebrow eyebrow-gold">
              <Crest className="eyebrow-crest" /> Officially licensed Yale apparel
            </span>
            <h1>
              Wear your <em>Yale</em> story.
            </h1>
            <p>
              Heirloom-worthy crewnecks, residential college pride and gifts for the whole Bulldog family, for
              students, parents, alumni and everyone who calls New Haven a second home.
            </p>
            <div className="hero-actions">
              <Link to="/products" className="btn btn-gold">
                Shop the collection
              </Link>
              <button className="btn btn-outline-light" onClick={() => chat.setOpen(true)}>
                Ask the Bulldog Concierge
              </button>
            </div>
            <div className="hero-facts">
              <span>
                <strong>{filters?.product_count ?? '—'}</strong> styles
              </span>
              <span>
                <strong>XS–XXL</strong> live stock by size
              </span>
              <span>
                <strong>Personal</strong> shopping help
              </span>
            </div>
          </div>
          <div className="hero-art" aria-hidden="true">
            <div className="hero-window">
              <ArchWindow className="hero-window-frame" />
              {heroImages[0] && (
                <div className="hero-window-img">
                  <ProductImage src={heroImages[0].image_url} alt="" />
                </div>
              )}
            </div>
            {heroImages.slice(1).map((p, i) => (
              <div key={p.product_id} className={`hero-tile hero-tile-${i + 1}`}>
                <ProductImage src={p.image_url} alt="" />
              </div>
            ))}
          </div>
        </div>
        <ArcadeBorder className="hero-arcade" />
      </section>

      {error && (
        <div className="container">
          <div className="alert alert-error" role="alert">
            {error}
          </div>
        </div>
      )}

      <section className="section container">
        <div className="section-head">
          <div>
            <span className="eyebrow">Shop by category</span>
            <h2>Find your fit</h2>
          </div>
          <Link to="/products" className="text-link">
            View all {filters ? filters.product_count : ''} styles →
          </Link>
        </div>
        <div className="category-grid">
          {filters?.categories.map((c) => (
            <Link key={c.slug} to={`/products?category=${c.slug}`} className="category-tile">
              <div className="category-media">
                <ProductImage src={c.image_url} alt={c.name} />
              </div>
              <div className="category-label">
                <span>{c.name}</span>
                <small>{c.count} styles</small>
              </div>
            </Link>
          ))}
        </div>
      </section>

      {collections.map((c, idx) => {
        const style = COLLECTION_STYLE[c.slug] ?? { tone: 'tone-white', label: '' }
        return (
          <section key={c.slug} className={`collection ${style.tone}`} aria-labelledby={`col-${c.slug}`}>
            <div className="container">
              <div className={`collection-head ${idx % 2 ? 'flip' : ''}`}>
                <div>
                  <span className="eyebrow">{style.label}</span>
                  <h2 id={`col-${c.slug}`}>{c.name}</h2>
                  <p>{c.tagline}</p>
                </div>
                <Link to={`/products?collection=${c.slug}`} className="btn btn-outline">
                  Shop all {c.count}
                </Link>
              </div>
              <div className="product-grid product-grid-4">
                {c.products.map((p) => (
                  <ProductCard key={p.product_id} product={p} />
                ))}
              </div>
            </div>
          </section>
        )
      })}

      <section className="section container audience">
        {[
          ['Students', 'Everyday crewnecks, hoodies and tees to wear to class, the game and everywhere in between.', '/products?collection=campus-essentials'],
          ['Families', 'Mom, Dad and family designs to celebrate move-in day, family weekend and graduation.', '/products?collection=gifts'],
          ['Alumni', 'Residential college and school pieces that bring you right back to campus.', '/products?q=college'],
        ].map(([title, text, href]) => (
          <Link key={title} to={href} className="audience-card">
            <ArchWindow className="audience-arch" />
            <span className="eyebrow">For</span>
            <h3>{title}</h3>
            <p>{text}</p>
            <span className="text-link">Explore →</span>
          </Link>
        ))}
      </section>

      {featured.length > 3 && (
        <section className="section section-ivory">
          <div className="container">
            <div className="section-head">
              <div>
                <span className="eyebrow">Hand-picked</span>
                <h2>Campus favorites</h2>
              </div>
            </div>
            <div className="product-grid product-grid-4">
              {featured.slice(0, 8).map((p) => (
                <ProductCard key={p.product_id} product={p} />
              ))}
            </div>
          </div>
        </section>
      )}
    </>
  )
}
