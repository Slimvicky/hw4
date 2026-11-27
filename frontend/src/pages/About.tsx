import { Link } from 'react-router-dom'

// Facts used here were checked on yalebulldogblue.com (Nov 2026):
// - the store trades online as "Yale Bulldog Blue by Campus Customs"
// - it describes its range as officially licensed Yale merchandise
// - its collections include alumni and class-year items, the residential colleges,
//   Yale sports teams, graduate and professional schools, and family ("relatives") designs
// - it sells apparel, accessories, home goods and souvenirs
// Not stated on the site (so not claimed here): founding year, history, store hours.
export default function About() {
  return (
    <div className="about">
      <section className="about-hero">
        <div className="container narrow">
          <span className="eyebrow eyebrow-light">About us</span>
          <h1>More than merchandise</h1>
          <p>
            A crewneck can hold a lot: your first year in a residential college, a family weekend you won't forget, the
            day you walked at commencement. Campus Customs exists to help you carry those moments with you.
          </p>
        </div>
      </section>

      <section className="section container narrow prose">
        <h2>Who we are</h2>
        <p>
          Campus Customs is the team behind <strong>Yale Bulldog Blue</strong>, an online shop for officially licensed
          Yale apparel and gifts. Everything we offer is chosen with one idea in mind: Yale pride should feel personal.
        </p>

        <h2>Made for the whole Yale community</h2>
        <div className="about-grid">
          <div>
            <h3>Students</h3>
            <p>Comfortable everyday pieces, residential college colors and game-day gear for life on campus.</p>
          </div>
          <div>
            <h3>Families</h3>
            <p>Designs for moms, dads, grandparents and siblings, so the whole family can celebrate together.</p>
          </div>
          <div>
            <h3>Alumni</h3>
            <p>Class-year, school and college pieces that keep you connected long after graduation.</p>
          </div>
          <div>
            <h3>Fans &amp; visitors</h3>
            <p>Bulldog spirit for the stands, the commute, and anyone who loves Yale from near or far.</p>
          </div>
        </div>

        <h2>What you'll find</h2>
        <p>
          Our wider collection covers apparel, accessories, home goods and keepsakes, with dedicated collections for
          the residential colleges, Yale athletics, the graduate and professional schools, alumni and family members.
          This site features our apparel: crewnecks, hoodies, quarter-zips, jackets and tees.
        </p>

        <div className="about-cta">
          <Link to="/products" className="btn btn-primary">
            Explore the collection
          </Link>
          <a className="text-link" href="https://yalebulldogblue.com" target="_blank" rel="noreferrer">
            Visit Yale Bulldog Blue ↗
          </a>
        </div>
        <p className="fine-print">
          This is a class project demo site. Product, price and stock information comes from the course database and may
          differ from the live store.
        </p>
      </section>
    </div>
  )
}
