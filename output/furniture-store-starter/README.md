# Furniture & Decor Store Management System

Coursework topic: **«Автоматизированная информационная система управления интернет-магазином мебели и декора»**.
A web application for product accounting, order processing, warehouse operations and sales analytics, with a customer storefront and an administrator workspace.
**Status:** project brief; implementation has not started. The brand name is provisional.

## Stack and architecture

- Frontend: React + TypeScript + Vite; React Router, TanStack Query, React Hook Form + Zod, react-i18next, Tailwind CSS and selected shadcn/ui components.
- Backend: Python + FastAPI + Pydantic v2; asyncpg, Argon2id and SMTP.
- Database: PostgreSQL as a local Windows service. Alembic runs handwritten SQL via `op.execute`; SQLAlchemy is only its migration dependency, never an application ORM.
- Files: JSON/CSV standard-library tools, defusedxml, python-docx, openpyxl and ReportLab.
- Checks: pytest + HTTPX, Vitest, Playwright, TypeScript and production builds.

Architecture: **React → FastAPI REST API → PostgreSQL**, one modular monolith. Separate router, schemas, service and repository; share one asyncpg pool through application lifespan. No ORM, Django, CRM, Access, Firebird, SQLite, desktop application, Docker, Redis, Celery or microservices.

## Functional scope

Two account roles: `CUSTOMER` and `ADMIN`; a guest is an unauthenticated visitor.

| Area | Required features |
| --- | --- |
| Storefront | Home, categories, catalogue, search, filters, sorting, pagination and product details with photos, price, description, material, colour, style, dimensions and availability. |
| Customer | Registration/login, profile, password recovery, cart quantities, checkout, order history/details, permitted cancellation, notifications and product reviews. |
| Administration | Create/edit/archive products and categories, manage customer activation, process orders and returns, manage discounts and exchange rates, moderate reviews. |
| Warehouse | One warehouse: stock receipts, adjustments with reasons, reservations, dispatch and accepted returns; movement history and low-stock list. |
| Email | SMTP confirmation, password recovery and order confirmation; email verification does not block purchases. |
| Commerce | Simulated payment success/failure, one percentage promo code per order, BYN base prices and BYN/USD/EUR display and simulated payment totals. No real charges or real card details. |
| Data exchange | Administrator product/category import and export in JSON, XML and CSV, with validation and useful error messages. |
| Reports | One sales report for a date range, exported from the same dataset to Word, Excel and PDF. |
| Analytics | Sales by date, best-selling products, category sales and low-stock items; clear tables and up to two useful charts. |
| Languages | Russian and English across storefront, forms, errors and administrator screens; remember the selected language. |

Categories: sofas, armchairs, tables, chairs, storage furniture, lighting and decor. Prepare 24–36 sample products. Each purchasable colour/size combination is a separate SKU.

## Core rules

- Persist business data in PostgreSQL. Keep mock data in a separate typed API adapter; merge guest carts after login without losing items.
- Carts do not reserve stock. Successful simulated payment reserves it; dispatch reduces physical and reserved stock. Cancellation before dispatch releases it; an accepted full return restores it once and records a simulated refund.
- Prevent overselling and repeated payment/stock effects using transactions, row locks and idempotency. Available stock equals physical stock minus reservations and cannot be negative. Keep stock changes and movement history atomic.
- Compute money on the server with decimals. Snapshot order items, prices, discounts, currencies and exchange rates. Changed prices require review; paid history stays immutable. Reports use stored BYN amounts and account for refunds.
- Use normalized tables, cart/order line items, PK/FK, UNIQUE, CHECK, NOT NULL and indexes. Separate payment/order states and define allowed transitions. Archive referenced records; delete only unused records where safe.
- Enforce backend roles/ownership, Argon2id hashes, protected sessions and parameterized SQL. Use expiring single-use email tokens; password reset revokes sessions. Keep secrets in ignored environment files. SMTP failure must not undo a purchase.
- Imports are validated before an atomic commit and cannot rewrite stock or financial history. Reviews require completed purchases. Log administrator and warehouse changes.

## Visual direction

Create an expressive, cohesive furniture storefront with strong photography and clear shopping flows. The palette, fonts, button shapes and final page compositions are **not yet selected**. In the new chat, inspect current reference sites and discuss 2–3 concrete design directions with the user before implementing the visual system.

| Reference | What to study and adapt |
| --- | --- |
| [Article](https://www.article.com/) | Prominent header search, account/cart actions, room-based browsing and focused photographic promotions. |
| [Hem](https://hem.com/en-us/furniture) | Compact category/material/colour filters, separate sorting and expressive accents within a restrained interface. |
| [Floyd](https://floydhome.com/) | Large interior photographs, concise navigation and presentation of furniture collections in real rooms. |
| [Finnish Design Shop](https://www.finnishdesignshop.com/en-us/) | Furniture/decor category hierarchy, visible search and editorial selections linked to shopping. |
| [IKEA](https://www.ikea.com/us/en/) | Discoverable search, product/room navigation, illustrated category shortcuts and clear account/cart controls. |

These are design references, not templates to clone or automatically licensed image sources. Compare home, catalogue and product pages: control placement, purchase-action hierarchy, filters, photo galleries, colour use, typography, spacing and motion. Adapt useful patterns to this project's scope; do not inherit unrelated features. Keep consistent accessible controls, concise copy and desktop/laptop acceptance at 1280–1920px. Administration uses clear tables and section navigation.

## Photography

Independently find and select high-quality existing photographs online; **do not generate images with AI**. Prefer free photographs with explicit reuse permission, such as suitable assets from [Pexels](https://www.pexels.com/license/) and [Unsplash's free collection](https://unsplash.com/license), or other verifiably licensed sources. Public visibility alone is not permission. Check each source's terms and record the source URL, author and licence in `docs/asset-credits.md`. Use coherent lighting/crops, no watermarks or stretched/upscaled thumbnails; aim for 1920px-wide hero originals and 1000px product originals. Product photos must match the depicted item/variant; unrelated interiors belong in inspiration sections. Download permitted assets locally, optimize delivery sizes and provide alt text. If suitable reusable product photos cannot be found, report the gap rather than generating substitutes.

## Implementation plan

1. Review supplied materials; resolve material contradictions. Create the data model, API contracts and detailed `docs/project-specification.md`. Preserve original diagrams.
2. Discuss reference-based design directions and agree the visual system; then build storefront and customer screens using the mock API, including loading, empty and error states.
3. Implement PostgreSQL, migrations, authentication, SMTP, catalogue, cart and transactional purchases. Make HTTP/PostgreSQL the default.
4. Complete administration, warehouse, discounts/currencies, reviews, exchange, reports and analytics.
5. Test access control, concurrent purchases, repeated operations, price changes, email failures and import rollback. Check browser flows, RU/EN and exported reports. Provide sample data and one root `npm.cmd run dev` command for frontend/backend.

Communicate in Russian; write instructions/identifiers in English. State steps and affected files before each milestone; report actual checks afterward. Keep README concise with real status/setup; put detailed rules in the specification. Preserve existing work. Ask before changing agreed decisions or diagrams. Deployment, real payments and writing the coursework report require a separate request.
