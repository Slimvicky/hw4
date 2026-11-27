# Design: Premium Collegiate Boutique (Problem 10)

**Goal:** a first-time visitor should feel they've walked into a premium Yale boutique, not a merchandise catalogue.
The design should create an emotional connection with Yale and make browsing effortless.
All screenshots below come from the running site.

## 1. Look and feel
| Change | Why | How it helps sales |
|---|---|---|
| **Palette:** Yale blue (#00356B), **ivory** (#F8F4EA), white, with **subtle gold** (#B08D57) for accents (eyebrow labels, heading rules, the main button, the concierge avatar) | Blue keeps the Yale identity; ivory and gold say "heritage" and "quality" rather than "bookstore" | A premium look supports the premium prices ($58–$98) and makes items feel gift-worthy |
| **Typography:** Cormorant Garamond (elegant serif) for headings, prices left in Inter (clean sans-serif) for clarity; navigation and descriptions in Inter | Serif headings feel timeless and collegiate; sans-serif keeps body text, sizes and prices easy to read | Easier reading means less effort to decide |
| **Architecture-inspired details:** hand-drawn line art of a **Collegiate Gothic pointed-arch window** (frames the hero product), a **row of small arches** under the banner, a simple **open-book crest** in the logo, the chat avatar and the hero label (an original drawing, not Yale's trademark), and arches on the audience cards | Echoes Yale's campus buildings without copying any official artwork | Creates the "feels like Yale" emotional cue that a plain grid can't |
| **White space:** larger section padding, roomier cards, one idea per section | Calm, uncluttered pages feel high-end | Shoppers stay longer when pages are pleasant to scan |

## 2. Homepage
- **Banner:** "**Wear your Yale story.**" on a deep Yale-blue gradient. The best-selling crewneck sits inside a gold
  arch-window frame, two more products are layered beside it, and gold buttons say **Shop the collection** and
  **Ask the Bulldog Concierge** (opens the chat). Three trust points sit underneath: 102 styles · live stock by size
  · personal shopping help.
- **Four curated sections, each with its own look, built from real catalogue products** by simple rules (backend
  `GET /api/collections`, `catalogue.COLLECTIONS`):

  | Section | Background | Rule (from the database) | Products |
  |---|---|---|---|
  | Campus Essentials | Ivory | Hoodies and crewnecks that aren't sports or family designs | 23 |
  | Everyday Classics | White | T-shirts, quarter-zips and long sleeves that aren't sports or family designs | 23 |
  | Game Day Favorites | **Yale blue** | Sports, football, "The Game"/Harvard and team designs | 36 |
  | Gifts for Yale Lovers | **Soft gold** | Family designs (Mom, Dad, Aunt, Brother…) first, then premium brands (Champion, Brooks Brothers, Hype and Vice) and jackets | 28 |

  Each shows 4 products and a **Shop all N** button that opens the Products page filtered to that section
  (`/products?collection=…`), with the section name as the heading.
- **Shop by category** tiles, **For Students / Families / Alumni** cards, and **Campus favorites**, so every audience
  has an obvious first click.

## 3. Product presentation
- **Cards:** identical sizes everywhere. Each photo sits in a fixed frame, so a tall image can no longer stretch
  one card (a bug found and fixed during testing). Gold category label, serif name, clear price.
- **Hover effects:** the card lifts, gets a soft shadow, the photo zooms gently and "View →" slides in.
- **Product page:** large framed photo; serif name; prominent price; ♡ Save to wishlist; easy-to-read description;
  and a **size grid with availability dots** (green = in stock, amber = only a few left, crossed out = sold out),
  with a small legend. Picking a size states its exact stock.

## 4. The chat: "Your Bulldog Concierge"
- **Personality:** named **Your Bulldog Concierge**, with a gold crest avatar, an "Online" status and a warm welcome
  ("Tell me who you're shopping for, your size or your budget…").
- **Conversation starters:** **Help me find a gift**, **Show me items under $50**, **Find something for game day**,
  **What's available in my size?**
- **Messages:** typing indicator (three bouncing dots); customer messages in a blue gradient on the right; concierge
  messages in white on the left; product cards inside the chat.
- **Motion:** smooth open and close animations (it scales and fades in, and animates out before disappearing). The
  chat button turns into an ✕ when open.
- **Doesn't block the page:** on phones the chat opens as a **bottom sheet** (at most 68% of the screen), so the page
  header and product title stay visible. On computers it sits in the corner beside the content.

## 5. Motion and navigation
- **Subtle movement:** pages fade in on navigation; smooth scrolling; buttons lift slightly on hover; the hero text
  fades in.
- **Reduced motion respected:** with the device's "reduce motion" setting on, all animations and smooth scrolling are
  switched off.
- **Header:** stays at the top while scrolling, gets slimmer and gains a soft shadow, so navigation is always one tap
  away. On phones the announcement bar shortens to one line.
- **Responsive:** checked at **1440 px (computer), 820 px (tablet) and 390 px (phone)**. Product grids go 4 → 3 → 2
  columns. No sideways scrolling, no broken images.

## 6. Why this should help people browse longer and buy
1. **Emotional pull:** heritage colours and Gothic-arch motifs connect the products to memories of campus, which is
   what parents, alumni and visitors are really buying.
2. **Curated entry points:** four themed sections answer "where do I start?" for every type of visitor, without
   scrolling 102 products.
3. **Confidence:** clear prices, availability dots and a concierge with real stock information reduce hesitation.
4. **Polish signals quality:** consistent cards, gentle motion and generous space make the store feel trustworthy and
   the prices feel justified.

## 7. Testing after the redesign
| Check | Result |
|---|---|
| Broken images (computer, tablet, phone) | ✅ 0 |
| Sideways scrolling / overlapping elements | ✅ None at any size. One card-stretching issue found and fixed (equal card heights on every row) |
| Unreadable text | ✅ Found and fixed: the "Ask the Bulldog Concierge" button was white-on-white (browser default background); now transparent with a light outline |
| Navigation links | ✅ All 5 work |
| Website regression suite (Problem 3) | ✅ 22 of 22 (the one "hoodies under $40" line is a known quirk in my test script: 0 results is correct) |
| Accounts (Problem 4) | ✅ 22 of 22 |
| Filters, wishlist, recommendations, alternatives (Problem 9) | ✅ 18 of 18 (wishlist rechecked with a fresh account) |
| Customer memory + product-page context (Problem 8) | ✅ after a fix: with a long saved conversation, "this" was linked to earlier products instead of the page on screen. The page is now attached to each message and takes priority |
| Chat opens and closes with animation | ✅ |
