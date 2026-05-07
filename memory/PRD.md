# AZ DISTRIBUTION — Product Requirements (PRD)

## Original Problem Statement
Clone the GitHub repo `https://github.com/Langenhorner001/azdist-page` and rebuild it as a premium, conversion-focused, mobile-first landing page for the local business **AZ DISTRIBUTION** (wholesale / distribution / supply business in Mirpur, Azad Kashmir, Pakistan — specializing in authentic imported Iranian chocolates, confectionery, lava-shak sheets, and juices). Reuse the original repo's architecture, styling, animations, and design DNA. Adapt branding/content for AZ Distribution. Must be responsive, SEO-optimized, fast, and trust-building.

## User Choices (verbatim)
- Logo / Branding: **Text-based** (image logo to be added later)
- Contact form: **WhatsApp / mailto link primarily** (backend POST /api/contact also stores inquiries)
- Theme: **Dark + Light** with original repo's visual style
- Categories: **Read from existing seed code** (chocolates, confectionery, lava-shak, juices)

## User Personas
- **Retailers / Shopkeepers** in Mirpur AJK & Azad Kashmir looking for authentic Iranian wholesale stock
- **Bulk buyers / B2B partners** placing inventory orders
- **Corporate / gifting buyers** sourcing premium gift boxes
- **End consumers** discovering authentic Iranian products locally

## Tech Stack
- **Frontend:** React 19 + CRACO + TailwindCSS + lucide-react + framer-motion + shadcn/ui (Radix primitives)
- **Theming:** ThemeContext (light/dark, default dark) + LanguageContext (EN / UR with Urdu rtl)
- **Backend:** FastAPI + Motor (async MongoDB) + python-jose JWT for admin
- **Database:** MongoDB (`test_database`) — collections: `products`, `contact_inquiries`
- **Routing:** `react-router-dom` v7 — `/` (landing), `/admin` (admin login + panel)

## Architecture Overview
```
/app/frontend/src/
├── App.js                    # Routes /, /admin
├── App.css, index.css        # Theme vars, gold gradients, glass cards
├── context/
│   ├── ThemeContext.jsx      # Light/Dark
│   └── LanguageContext.jsx   # EN / UR
├── components/
│   ├── Navbar.jsx            # Sticky, theme/lang toggles, mobile menu, ORDER NOW CTA
│   ├── HeroSection.jsx       # Marble bg, gold gradient headline, CTAs
│   ├── SocialProof.jsx
│   ├── AboutSection.jsx
│   ├── ProductCatalog.jsx    # Fetches /api/products, category filter
│   ├── WhyChooseUs.jsx
│   ├── ServiceArea.jsx
│   ├── Testimonials.jsx
│   ├── WholesaleCTA.jsx
│   ├── ContactSection.jsx    # POST /api/contact + WhatsApp deep-link
│   ├── Footer.jsx
│   ├── FloatingWhatsApp.jsx  # Sticky floating CTA
│   ├── Analytics.jsx
│   ├── admin/ProductModal.jsx
│   └── ui/...                # shadcn primitives
├── pages/
│   ├── AdminLogin.jsx        # POST /api/admin/login
│   └── AdminPanel.jsx        # Stats + Products CRUD + Inquiries
└── utils/analytics.js

/app/backend/
├── server.py                 # All routes, JWT auth, seeds 20 products on startup
├── requirements.txt
└── .env                      # MONGO_URL, DB_NAME, ADMIN_PASSWORD, SECRET_KEY
```

## API Endpoints
| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | /api/health | – | Health check |
| GET | /api/products?category=... | – | List products (filter by category) |
| POST | /api/contact | – | Submit B2B inquiry |
| POST | /api/admin/login | – | JWT login (password-based) |
| GET | /api/admin/stats | Bearer | Dashboard counts + recent inquiries |
| GET | /api/admin/products | Bearer | Full product list |
| POST | /api/admin/products | Bearer | Create product |
| (additional admin CRUD endpoints exist in server.py) | | | |

## Core Features Implemented
- [2026-04-27] Premium dark/light themed landing page with gold gradient typography, marble/glass aesthetics, framer-motion entrance animations
- [2026-04-27] Bilingual EN/UR (Urdu) toggle with rtl support, language context provider
- [2026-04-27] Light/Dark theme toggle with persistence
- [2026-04-27] Sticky responsive Navbar with mobile sheet menu, "ORDER NOW" CTA → WhatsApp
- [2026-04-27] Hero section with animated headline, dual CTAs (Catalog + WhatsApp)
- [2026-04-27] Floating WhatsApp button (deep-links to +92-318-4214075)
- [2026-04-27] Contact form posts to `/api/contact` and stores inquiries in MongoDB
- [2026-04-27] Admin route `/admin` with JWT-protected dashboard, products CRUD, and recent inquiries view
- [2026-04-27] SEO: meta title/description, Open Graph, Twitter Card, schema.org `LocalBusiness` JSON-LD, canonical URL
- [2026-04-27] Tested end-to-end: 15/15 backend pytest cases pass, 100% frontend Playwright assertions pass
- [2026-05-07] **Imported all 50 real products from Daraz/AliExpress Excel exports** (basic, pricestock, skuimg, attribute, freight files). Old 20 default seeded products removed. Real product images, multi-currency PKR pricing (min-max range when SKU variations exist), stock counts, and SKU variations all stored. Backend `seed_products()` now drops & re-seeds on every startup from `/app/backend/data/products.json` (50 items)
- [2026-05-07] **5 new categories** based on real product mix: `chocolates` (24), `candies-toffees` (14), `chewing-gum` (2), `dates-dryfruits` (2), `accessories` (8). Old `confectionery / lava-shak / juices` categories removed across ProductCatalog.jsx, AdminPanel.jsx, ProductModal.jsx
- [2026-05-07] Product cards now show **PKR price** (e.g. "Rs 1,099 - Rs 1,699" for variations) above the WhatsApp inquiry button

## Backlog / Future Enhancements
### P1
- Replace text wordmark with a real AZ Distribution logo image (user will provide)
- Add product search bar inside the catalog
- Localize all section copy fully into Urdu (currently partially translated)
- Add a real Google Maps embed for Mirpur AJK location

### P2
- Migrate FastAPI startup events to `lifespan` context manager (deprecation warning)
- Add rate limiting (slowapi) on `/api/contact` and `/api/admin/login`
- Hash admin password with bcrypt instead of plaintext compare
- Split AdminPanel.jsx (400+ LOC) into ProductsTab/InquiriesTab components
- Optional: SendGrid/Resend email notification when a contact inquiry is submitted
- Optional: image uploads via existing `/static/uploads` for admin-added products

## Configuration
- Backend `.env`: `MONGO_URL`, `DB_NAME`, `CORS_ORIGINS`, `ADMIN_PASSWORD`, `SECRET_KEY`
- Frontend `.env`: `REACT_APP_BACKEND_URL`
- WhatsApp number in code: `+92-318-4214075`
- Email in code/SEO: `contactazdist@gmail.com`

## Status
✅ Fully functional, deploy-ready. No blocking issues. 0 console errors.
