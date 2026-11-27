import { Link } from 'react-router-dom'

export default function Footer() {
  return (
    <footer className="site-footer">
      <div className="container footer-grid">
        <div>
          <div className="footer-brand">Campus Customs</div>
          <p className="muted-light">Officially licensed Yale apparel and gifts, from residential college crewnecks to family favorites.</p>
        </div>
        <div>
          <h4>Shop</h4>
          <Link to="/products?category=sweatshirts">Crewnecks &amp; Sweatshirts</Link>
          <Link to="/products?category=hoodies">Hoodies</Link>
          <Link to="/products?category=t-shirts">T-Shirts</Link>
          <Link to="/products">All products</Link>
        </div>
        <div>
          <h4>Campus Customs</h4>
          <Link to="/about">About us</Link>
          <Link to="/login">Log in</Link>
          <Link to="/register">Create account</Link>
        </div>
      </div>
      <div className="container footer-bottom">
        <span>© {new Date().getFullYear()} Campus Customs · Class project demo site</span>
      </div>
    </footer>
  )
}
