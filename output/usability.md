# Usability Improvements (Problem 9)

Four improvements to make shopping easier and to turn more visitors into customers. This document was written
**before** building them (the plan, kept below as "What it should do") and then updated with what was actually
built, where to find it, and the test results.

| # | Improvement | Status | Where to find it |
|---|---|---|---|
| 1 | Product filtering and sorting | ✅ Built and tested | **Products** page (top of the page, under the search box) |
| 2 | Wishlist and favorites | ✅ Built and tested | ♡ on every product card and product page; **Wishlist** in the navigation bar (`/wishlist`) |
| 3 | Personalized recommendations | ✅ Built and tested | Chat button (bottom right), e.g. "something for my daughter, budget $75, size M" |
| 4 | Alternatives when unavailable | ✅ Built and tested | Chat, e.g. on a product page: "Do you have this in small?" then "anything similar?" |

---

## 1. Product filtering and sorting (website)
**What it should do:** on the Products page, let customers combine filters for clothing type, color, **size**, price
range and "in stock only", sort by price (low→high, high→low), see how many products match, and clear everything
without reloading the page. Filters work together, e.g. *blue sweatshirt, size M, under $50*.

**Why it helps:**
- **Customers:** with 102 products, nobody wants to scroll through everything. Narrowing to what fits their size and
  budget takes seconds.
- **Business:** shoppers who find something quickly are more likely to buy, and fewer leave in frustration.

## 2. Wishlist and favorites (website + backend)
**What it should do:** a heart on every product card and product page saves the item to a **Wishlist** page, linked
from the navigation bar. For signed-in customers, favorites are saved in the database and are still there after they
log out and come back. Guests can save favorites in their own browser for now.

**Why it helps:**
- **Customers:** they can keep track of items they like without deciding right away (comparing, waiting for a visit
  or an occasion).
- **Business:** a saved list gives customers a reason to come back, and shows which products people are interested in.

## 3. Personalized recommendations (chatbot)
**What it should do:** a new agent tool that recommends products from the database based on the customer's
**budget, preferred colors, clothing type, size and occasion** (when given). Every recommendation must exist, be
within budget and be in stock in the requested size. The chatbot briefly explains why each item was chosen, and the
products appear as cards on the website.

**Why it helps:**
- **Customers:** it works like a good sales associate, turning "something nice for my daughter, under $75" into a
  short, suitable list.
- **Business:** helping undecided shoppers make a choice turns browsing into purchases. Staying within the stated
  budget builds trust.

## 4. Alternatives when a product is unavailable (chatbot)
**What it should do:** a new agent tool that, when an item is sold out in the customer's size, finds **up to three**
similar products that *are* available in that size, matching clothing type, color, description and price. The
chatbot says clearly that the original is unavailable, then offers the alternatives with real prices and stock. If
nothing similar is available, it says so rather than suggesting something unrelated.

**Why it helps:**
- **Customers:** a sold-out size isn't a dead end.
- **Business:** instead of losing the sale, the customer gets another good reason to keep shopping.


---

## What was built

### 1. Filtering and sorting
- **Filters (all combine):** clothing type (6 category chips, with counts), color, **size in stock** (new: XS–XXL),
  price (**Under $40 / $50 / $60 / $75, or $75 and up**, written as budgets because that's how customers think), and
  **In stock only**.
- **Sort:** name A–Z, price low → high, price high → low.
- **Match count:** "**N** products match your selection".
- **Clear filters:** resets everything instantly, without reloading the page.
- **Shareable:** filters are kept in the page address, so a filtered view can be bookmarked or shared.
- **Backend:** `GET /api/products` gained a `size` parameter (only products with that size in stock).
- **Phone layout:** filters wrap into two columns; no sideways scrolling.

### 2. Wishlist and favorites
- **♡ button** on every product card (top right of the photo) and on every product page ("Save to wishlist" /
  "Saved to wishlist"). Clicking it again removes the item.
- **Wishlist page** (`/wishlist`), linked from the navigation bar with a count of saved items.
- **Signed-in customers:** favorites are saved in a new `wishlist` table in the database (`user_id`, `product_id`,
  `created_at`). The customer is identified by the login session, never by the browser. Favorites are still there
  after logging out and back in, even on another browser.
- **Guests:** favorites are saved in their own browser only (`localStorage`). **When they log in, their guest
  favorites are moved into their account** so nothing is lost.
- **After logging out**, the account's favorites are no longer shown on that browser.

### 3. Personalized recommendations: new agent tool `recommend_products`
- **Inputs:** budget, size, clothing type, color, occasion / recipient (e.g. "graduation gift daughter", "parent",
  "game day", "alumni").
- **Hard rules, checked in code:** every recommendation exists in the catalogue, is at or under the budget, and is
  in stock in the requested size (or in stock at all if no size was given).
- **Soft preferences:**
  - color is preferred; if nothing in that color fits, the tool says it relaxed the color;
  - the occasion favours suitable designs using a small, transparent word list (e.g. parent → "mom", "dad",
    "family" designs; game day → football and sports designs; alumni → college, school and crest designs);
  - variety: one item per clothing type first.
- **Explanations:** for each product, the tool returns fact-checked reasons ("within your $75 budget ($68.00)",
  "size M in stock (20)"), which the chatbot turns into a short explanation. The products appear as cards in the
  chat and on the Products page.

### 4. Alternatives when unavailable: new agent tool `find_alternatives`
- **Inputs:** the product and the customer's size.
- If the product is actually in stock in that size, it says so ("original available"), so the chatbot never claims
  something is sold out by mistake.
- Otherwise it scores products that **are in stock in that size**, using:
  - same clothing type (required);
  - shared colors;
  - similar design words in the name and description;
  - a price within $15.
- Returns **up to 3**, each with its real price and stock in that size and the reasons it's similar.
- If nothing is similar enough, it returns "no alternatives", and the chatbot says so honestly instead of suggesting
  something unrelated.

---

## Test results (real website, headless Chrome)

| # | Test | Result | Detail |
|---|---|---|---|
| 1a | Filters combine: Crewnecks & Sweatshirts → Blue → size M → Under $50 | ✅ | 29 → 2 → 2 → **1** (Yale Maplehouse Diana Mockneck), matching the database |
| 1b | Clear filters | ✅ | Back to all 102, without a page reload |
| 1c | Sort price low → high | ✅ | Starts at $32, ends at $98 |
| 1d | Sort price high → low | ✅ | Starts at $98 |
| 1e | In stock only | ✅ | 102 (every product has at least one size in stock) |
| 1f | Filters on a phone | ✅ | Usable, no sideways scrolling |
| 2a | Guest: hearts on cards and product page; wishlist page | ✅ | 3 items saved and shown; nav shows the count |
| 2b | Guest favorites survive a page refresh | ✅ | |
| 2c | Logging in moves guest favorites into the account | ✅ | 3 rows in the `wishlist` table for that customer |
| 2d | Signed in: add and remove update the database | ✅ | Boola Boola T-shirt added, Yale Dad Hoodie removed |
| 2e | After logout, the account's favorites aren't shown to the next person | ✅ | 0 shown |
| 2f | **Favorites still there after logging out and back in (fresh browser)** | ✅ | 3 items |
| 3a | "Visiting my daughter… budget $75… she wears a medium" | ✅ | Berkeley quarter-zip $72 (M: 25), Champion hoodie $68 (M: 20), Davenport crewneck $58 (M: 5). All ≤ $75 and in stock in M; three different types; each explained |
| 3b | Follow-up: "for her dad, under $40, size XL" | ✅ | Three $32 college T-shirts, all in stock in XL |
| 3c | Impossible request: jacket under $30 in medium | ✅ | Honest "couldn't find any…", with an offer to adjust; no cards |
| 4a | Champion Reverse Weave Crewneck (sold out in S): "Do you have this in small?" | ✅ | "Sorry, this… is sold out in small", then offers similar crewnecks |
| 4b | Alternatives are real, in stock in S, at most 3 | ✅ | Champion Men's Triumph Raglan Crew, $58, 15 in S |
| 4c | Dry Zone Long Sleeve in L (sold out; the only other long sleeve is also sold out in L) | ✅ | "…sold out in large, and I couldn't find any other long-sleeve shirts in large right now". No unrelated suggestions |

**Fixed during testing:** when the chatbot *recommended* products, the results page heading was blank. It now
says "Recommended for you" (or the chatbot's own heading).

**Limits:**
- The occasion matching is a simple word list. It can't judge style or taste, so a person may still prefer
  different picks.
- Guest favorites stay only in that browser until the guest logs in.
- In test 4a the chatbot answered the first question with a filtered search rather than the new alternatives tool.
  The suggestions were still correct and in stock.
