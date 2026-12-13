# Thankses phase 0

Status: approved on 12 Dec 2026. D1–D12 proposals are accepted. This file stays the architecture of record.

Sources read: `design/Thankses_Complete_Build_Prompt.md`, `design/prototype.css`, `design/prototype-logic-REFERENCE-ONLY.js`, and `design/screens/*.html`. The prototype is the source of truth for screens, copy, layout, and flows. The build prompt is the source of truth for behaviour, security, payments, and data. Where they disagree, section “Decisions needed before phase 1” names the conflict. Nothing in that section is treated as settled.

Library versions below were checked against npm and PyPI on 12 Dec 2026. They are the pins phase 1 will lock. Firebase client and Admin SDK versions are confirmed from their registries at phase 1, when the lockfiles are written.

---

## Adopted defaults

These are the section 17 defaults. They stay as written unless you change them.

| Topic | Default used from here on |
|---|---|
| Host payouts | All money is captured into the Thankses Razorpay account. `host_ledger` records each capture for a later payout. Razorpay Route is out of scope. |
| GST | Prices display “incl. GST” because that is the prototype copy. Until a GSTIN, legal name, and invoice series exist, the download is titled “Receipt” only. No tax-invoice line, and no “not a valid tax invoice” line. |
| Host approval | Off. `HOST_APPROVAL_REQUIRED` exists and defaults to false. Hosts publish immediately. The audit log still records the publish. |
| Online attendance | Host-marked list, plus a record when the attendee opens the join link. Admin can override. |
| Who a registration is for | One registration per account per workshop. A friend registers on their own account. |
| Apple sign-in | Off. `APPLE_SIGNIN_ENABLED` defaults to false. The Apple button is not rendered. |
| WhatsApp | No provider. Cancel shows a ready message and a `wa.me` link for the admin to send by hand. |
| “You’ll cover” | Plain lines, one per line, max 300 characters for the field. Not structured like sessions. |
| Legal text | The 12 clauses ship as the prototype text, with the visible line “Draft terms, pending legal review”, until you supply reviewed text. |

The host-share percentage is not in that table. The ledger cannot compute a share until you set it. See decision D3.

---

## Decisions needed before phase 1

These are unspecified, or the prototype and the build prompt disagree. Phase 1 should not start until each has an answer. Suggested handling is a proposal, not a rule already chosen.

| ID | Question | Why it matters | Proposal, if you want one |
|---|---|---|---|
| D1 | 14 Dec 2026 is a Monday. The prototype prints “Sat, 14 Dec”. Pixel tests require the same text. The build prompt says the weekday must be computed. | A correct Monday fails a 0.1% pixel compare on the When cell. | Render the real weekday everywhere. Put the When text on the visual-test allow-list. Add a pytest that 2026-12-14 in Asia/Kolkata is Monday. |
| D2 | The prototype hardcodes seat #42, pass `THX-WS-4082`, receipt `DEMO-4082`, “12,840 Thankses”, and “(demo)”. Production must generate these, and must not show demo labels. | Those strings are part of the screenshot oracle. | Seed a real registration whose generated seat is 42 and whose pass id is the production format. Allow-list the thanks count, the receipt reference, and the removed “(demo)” words. Do not insert 12,840 fake thanks. |
| D3 | What is the host’s share of a captured payment? | `host_ledger` is required, and no rate, fee, or GST split is specified. | Store `gross_paise` on every capture. Leave `host_share_paise` null until you set a basis-point rate. Do not invent a percentage. |
| D4 | When a host cancels their own workshop, do all paid registrations refund automatically? | F20 refunds every paid registration on cancel. The role table gives “refunds” to admin, and “cancel” to the host. | Host cancel runs the same F20 path, including full refunds. Admin keeps a separate refund action for one registration. |
| D5 | “Limited early bird seats” — is there a numeric cap, or only an end date? | The prototype has a date (`2026-12-10` 23:59:59 IST) and no separate cap. The banner copy says seats are limited. | Date window only, against the workshop’s one seat pool. The banner copy stays, because it is prototype text. |
| D6 | Which bot check do guests pass before a free thanks? | F9 requires a bot check and does not name a vendor. | Choose before phase 7. The API will take a server-verified token. No vendor is wired until you name one. |
| D7 | What counts as attended for a Hybrid workshop? | In person is staff check-in. Online is the host list plus join-link clicks. Hybrid is both shapes. | Attended if either the in-person check-in or the online rule succeeds. Admin override still applies. |
| D8 | Pass id and receipt reference formats. | Certificate id is specified (`THX-CERT-[number]`). Pass id and receipt reference are not, beyond “not DEMO-4082”. | Pass `THX-PASS-[number]`. Receipt `THX-RCT-[number]`. Public pass URL token is a separate unguessable random token, not the pass id. |
| D9 | Where do the four landing bullets (Learn live, Take it with you, Show it, Low risk) live? | They are on the prototype landing. The wizard’s content step has no field for them. Section 13.1’s editor lists up to 3 why-join points, not these four. | Seed them on the original workshop. Admin site content can edit them. The host wizard does not grow a new field. An empty list omits `<ul class="gains">`. |
| D10 | Numeric rate limits, and the minimum custom gift. | F9 specifies 1 free thanks per sender per host per day. Other limits are named but not numbered. Razorpay’s smallest unit is 100 paise. | Sign-in link 5/hour/email and 20/hour/IP. Appreciation-link resend 3/registration/day. Custom gift minimum 100 paise. |
| D11 | Staff check-in URL. | F23 requires the screen. Section 5 has no route. | `/checkin`. Staff and admin only. |
| D12 | Status when `HOST_APPROVAL_REQUIRED` is on. | The status list is draft, published, cancelled. A held publish needs a fourth value. | `pending_review`. Unused while the flag is off. |

---

## 1. Architecture

### Shape

```mermaid
flowchart LR
  browser[Browser]
  web[Next.js]
  api[FastAPI]
  worker[Worker]
  pg[(PostgreSQL 16)]
  redis[(Redis)]
  s3[S3 or MinIO]
  fb[Firebase Auth]
  rzp[Razorpay]
  mail[Resend]

  browser --> web
  web -->|same origin /api/v1| api
  browser --> fb
  browser -->|Checkout.js overlay| rzp
  api --> pg
  api --> redis
  api --> s3
  api --> fb
  api --> rzp
  worker --> redis
  worker --> pg
  worker --> s3
  worker --> mail
  worker --> rzp
  rzp -->|signed webhook| api
  mail -->|signed webhook| api
```

The browser talks only to the Next.js origin. Next.js server-renders public pages and proxies `/api/v1` to FastAPI. The session cookie is first-party on that origin, which is what `SameSite=Lax` needs. FastAPI is not called cross-site from the browser.

Public workshop pages are server-rendered. Mutations go through the proxy. Razorpay Checkout opens as an overlay from the pay button’s click handler. The webhook, not the browser, is what confirms a payment.

### Processes

| Process | Role |
|---|---|
| `web` | Next.js. SSR, the proxied API, on-demand revalidation. |
| `api` | FastAPI. Auth, domain rules, Razorpay order create, webhook intake. |
| `worker` | Separate process, same backend code. Email, reminders, session-end, reconciliation, image derivatives, PDF and PNG. |
| `migrate` | One-shot Alembic upgrade, then exit. Compose runs it before `api` is healthy. |
| `postgres` | System of record. |
| `redis` | Session cache, rate limits, queue, thanks-count cache. |
| `minio` | S3 stand-in for local media. Production uses S3. Official Hub and Quay images are no longer anonymously pullable, so Compose uses the community rebuild `alpine/minio` RELEASE.2025-10-15T17-29-55Z and `pgsty/mc` RELEASE.2026-12-07T07-00-00Z. The MinIO process runs as root so it can write the data volume. |

`docker compose up` starts all of these. The API and web images are multi-stage and run as non-root. `GET /api/v1/health/live` is process liveness. `GET /api/v1/health/ready` checks Postgres and Redis.

### Repo layout phase 1 will create

```
frontend/          Next.js App Router
backend/           FastAPI application and the worker module
design/            already present; not deployed
docs/phase-0.md    this file
docker-compose.yml
.github/workflows/ci.yml
```

`design/prototype-logic-REFERENCE-ONLY.js` and `design/screens/_prototype-demo-bar-DO-NOT-SHIP.html` are never copied into `frontend/`.

The workspace already contains `.env` and `fire-base.json`. Phase 1 will gitignore both. They were not opened for this document.

### Frontend

- Next.js 16.5.1, React 19.3.1, TypeScript 6.0.3 strict, App Router. TypeScript 7.0.2 is the newest compiler, and Next 16.5.1's ESLint toolchain does not load it, so the project compiler is 6.0.3.
- Tailwind CSS 4.3.5 is installed and used only on screens the prototype does not contain: account, verify, terms page, 404, 500. Those screens use the prototype tokens (`--ink`, `--mute`, `--bg`, `--soft`, `--line`, `--red`, `--blue`, `--amber`, `--green`, `--mint`, `--lift`) and the existing classes (`.btn`, `.pill`, `.tabs`, `.field`, `.item`, `.veil`, `.dialog`, `.toast`, `.nbar`).
- Every prototype screen uses `prototype.css` unchanged, class names unchanged.
- `#app` is `container: app / size`, `width: 100vw`, `height: 100dvh`. Container queries and `cqw` / `cqh` stay. Viewport `@media` breakpoints do not replace them.
- Each page is one `.screen`: `height: 100%`, `overflow-y: auto`, header height 84px, entry animation kept. The phone frame and the black demo bar are not shipped. 406px remains a test width.
- Fonts: Inter 400/500/600/700, Inter Tight 600/700, Instrument Serif italic, `display=swap`.
- TanStack Query 5.108.7, React Hook Form 7.93.0, Zod 4.6.7. Phase 1 confirms the Zod 4 resolver before locking it.
- Light mode only.
- Data-driven templates. A blank section is omitted, not left as an empty gap. A 60-character title uses the same headline wrapping as the prototype.

### Auth

1. Google uses the Firebase client popup, with redirect if the popup is blocked.
2. Email sign-in is passwordless. The API asks Firebase Admin for the sign-in link and the worker sends it with Resend. Firebase’s own mail channel is not used.
3. The client posts the Firebase ID token to `POST /api/v1/auth/session`.
4. FastAPI verifies the token with the Admin SDK. Accounts with the same verified email become one `users` row.
5. The response sets `thx_session`: HttpOnly, Secure, SameSite=Lax, opaque id. The row lives in `sessions`. Redis caches it.
6. CSRF is a double-submit pair: cookie `thx_csrf` (Secure, SameSite=Lax, readable by the page) and header `X-CSRF-Token`. Unsafe methods require a match. Webhooks are exempt because they carry no session cookie; they are authenticated by their signatures.
7. After sign-in the user returns to the page they came from. Register form values stay in component state across the modal.
8. Escape and the × button close the sign-in modal.
9. Roles are rows in `user_roles`, checked on every protected route. A host can mutate only a workshop whose `host_id` belongs to them. The first admin is `python -m app.cli create-admin --email …`.
10. A signed-in user is an attendee. Host, admin, and staff are extra grants. One person can hold more than one.

### Money

- Currency is INR. Amounts are integers in paise. The browser never sends an amount that the server trusts.
- `POST /api/v1/registrations` locks the workshop row, checks the plan the server still considers valid, inserts a pending registration and a 10-minute seat hold, and creates the Razorpay order. The response is `{registration_id, order_id, amount, currency, key_id}`.
- Checkout.js loads from `https://checkout.razorpay.com/v1/checkout.js` and `open()` runs in the click handler. Prefill is name, email, contact. Notes carry the registration id. `modal.ondismiss` restores the button.
- The success handler posts the three Razorpay fields to `POST /api/v1/payments/verify`, which checks the HMAC. The webhook is still the source of truth and will confirm the seat if the tab is gone.
- Webhook `POST /api/v1/webhooks/razorpay` verifies `X-Razorpay-Signature` on the raw body, stores the event, ignores a duplicate event id, and accepts out-of-order delivery. Handled types: `payment.authorized`, `payment.captured`, `payment.failed`, `order.paid`, `refund.processed`, `refund.failed`, and the subscription events used for monthly gifts.
- Confirmation allocates the seat number, writes the pass and the receipt, and queues the email.
- A worker job re-fetches stale pending orders from the Razorpay API.
- Keys come from `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`. Only the key id reaches the browser. A key id starting with `rzp_test_` shows “Test mode, no real money” beside the pay button and in admin. A `rzp_live_` key id does not require a code change.
- Secrets, card data, and full webhook bodies are not written to logs. The event row keeps the payload so replay and support are possible.
- Gifts are their own orders, linked to a thanks row. The thanks count increments only after the webhook confirms the gift.
- Monthly gifts are Razorpay Subscriptions. One plan is reused per amount. Sign-in is required. Cancel is on `/account`.
- If the hold expires, or the workshop sells out after a late capture, the payment is refunded in full and an email is sent.
- One paid registration per user per workshop. The attendee name stays editable until the payment is confirmed. A second submit does not create a second order; the button reads “View your confirmation →”.

### Time

- Instants are stored in UTC.
- Display uses the workshop timezone, default `Asia/Kolkata`.
- Weekday and date text are computed from the stored date.
- Early bird is valid through 23:59:59 on the early-bird date in that timezone. After that the server rejects the plan and the chip is not rendered.
- The countdown targets the workshop start, using server time. Copy is “Countdown opens 24h before”, then `HH:MM:SS left`, then “Live now”.
- The seeded workshop is 14 Dec 2026, 10:00–13:00 Asia/Kolkata. Early bird ends 10 Dec 2026. 10 Dec 2026 is a Thursday, which matches the prototype. 14 Dec 2026 is a Monday, which does not. See D1.

### Seats

Available capacity is `seats − confirmed registrations − unexpired holds`, taken under a row lock. Two checkouts cannot hold the last seat. The seat number is assigned when the payment is confirmed, not when the hold starts. A hold lasts 10 minutes.

Editing seats cannot go below the confirmed count. A price change applies only to new orders. A change to date, time, venue, or meeting link requires confirmation and emails every confirmed attendee.

### Content

- Public reads use the published columns.
- Each save writes a new `content_revisions` snapshot and bumps `workshops.version`.
- A live workshop’s “Save changes” publishes that revision immediately and asks Next.js to revalidate the affected paths.
- A draft’s “Preview page” stores the draft and opens `/preview/[workshopId]`.
- Rollback copies an older snapshot forward as a new revision. It does not rewrite history.
- Two saves with the same version return 409 and the message “Someone else changed this, review their changes”.
- User-entered text is escaped. Links must be `https`. A meeting link must be Google Meet or Zoom (`meet.google.com`, `zoom.us`, `zoom.com`). Anything else returns “Use a Google Meet or Zoom link (https://…)”.
- The meeting link may be empty at publish. The Join tab then shows “Meet link not yet issued” and a disabled button. The validation string fires only when a link is present and wrong. There is no validation string for a missing link.
- The no-guarantee sentence is fixed on every How it helps section and is not a content field.

### Media

JPG, PNG, WebP, and sanitised SVG. Type is detected from bytes. Max 5 MB. EXIF and location are stripped. Derivatives are WebP and AVIF plus a blur placeholder, content-hashed, long cache. An asset that still has a `media_usages` row cannot be deleted; the API offers replace. Replace keeps the usage rows and changes the hashed URL, then revalidates.

### Documents

Pass, receipt, joining details, and certificate PDF and PNG are rendered on the worker with headless Chromium from the same CSS as the page. The pass image includes the signed QR. The client canvas path from the prototype is not used.

The QR payload is `v1.{pass_id}.{exp}.{hmac}` with HMAC-SHA256 and `CHECKIN_QR_SECRET`. The public `/pass/[token]` page has no QR, email, phone, or payment data.

### Email

The worker sends, with retries and an idempotency key on `email_logs`. Templates are editable in admin, including a test send. Resend delivery, bounce, and complaint webhooks are signature-checked. Subjects and bodies for the catalogue in section 12 of the build prompt are seeded from that list. No WhatsApp or SMS backup is described in any template.

### Deploy target

Production is AWS ECS in ap-south-1: the three app services, private RDS Postgres, ElastiCache Redis, S3, and an HTTPS load balancer. GitHub Actions runs lint, type-check, test, build, push, migrate, deploy staging, then production. Rollback steps are written in phase 10, not here.

Logs are JSON with a request id and no personal data. Error tracking vendor is chosen in phase 10 (D-deferred). Backups and a tested restore are part of phase 10.

---

## 2. Data model

UUID primary keys. Foreign keys. `created_at` and `updated_at` on mutable rows. Checks and unique constraints below are part of the schema, not application-only checks. Alembic is the only way the schema changes.

```mermaid
erDiagram
  users ||--o{ user_roles : has
  users ||--o{ sessions : has
  users ||--o| hosts : owns
  hosts ||--o{ workshops : hosts
  workshops ||--|| workshop_content : has
  workshops ||--o{ workshop_sessions : has
  workshop_sessions ||--o{ session_bullets : has
  workshops ||--o{ cover_items : has
  workshops ||--o{ faq_items : has
  workshops ||--o{ workshop_points : has
  workshops ||--o{ content_revisions : versions
  workshops ||--o{ slug_redirects : old_slug
  workshops ||--o{ registrations : receives
  users ||--o{ registrations : makes
  registrations ||--o{ seat_holds : holds
  registrations ||--o| passes : issues
  registrations ||--o| orders : pays
  orders ||--o{ payments : has
  payments ||--o{ refunds : has
  passes ||--o{ checkins : scanned
  registrations ||--o| attendance : records
  registrations ||--o| feedback : unlocks
  registrations ||--o| certificates : earns
  hosts ||--o{ thanks : receives
  thanks ||--o| orders : gift
  users ||--o{ subscriptions : pays
  hosts ||--o{ host_ledger : earns
  media_assets ||--o{ media_usages : used_by
  registrations ||--o{ terms_acceptances : accepts
  registrations ||--o| testimonial_consents : consents
```

### Identity

| Table | Columns that matter | Constraints |
|---|---|---|
| `users` | firebase_uid, email, email_verified, name, phone_e164, deleted_at | unique firebase_uid; unique email |
| `user_roles` | user_id, role | role in attendee, host, admin, staff; unique (user_id, role) |
| `sessions` | user_id, secret_hash, expires_at, revoked_at | lookup by hash |
| `hosts` | user_id nullable until the person signs in, name, headline, bio, email, phone_e164, linkedin, github, x, youtube, website, photo_asset_id, focal_x, focal_y, initials, slug, added_by | unique slug; unique email; added_by in self, admin |

Phone numbers are stored E.164. A national number with no country code is parsed as +91.

### Workshop

| Table | Columns that matter | Constraints |
|---|---|---|
| `workshops` | host_id, slug, status, created_by, timezone, title, description, starts_at, ends_at, seats, mode, venue, map_url, meet_url, language, standard_paise, early_paise, early_bird_ends_at, whatsapp_url, terms_version_id, refund_cutoff_hours, version, ended_early_at | status in draft, published, cancelled, pending_review; mode in in_person, online, hybrid; created_by in host, admin; unique slug; early_paise < standard_paise; early_bird_ends_at ≤ starts_at date; ends_at > starts_at; description ≤ 240 chars |
| `slug_redirects` | workshop_id, slug | unique slug |
| `workshop_content` | badge, why_headline, why_intro, help_headline, help_intro, certificate_headline, share_text, seo_title, seo_description | 1:1 with workshop |
| `workshop_points` | kind, position, kicker, title, body, footnote | kind in why, help, gain; at most 3 why, 3 help, 4 gain |
| `workshop_sessions` | position, title, summary, starts_at, duration_minutes, prerequisite, icon, hidden | unique (workshop_id, position) among visible ordering |
| `session_bullets` | session_id, position, text | 1 to 6 per session |
| `cover_items` | position, text | plain lines |
| `faq_items` | position, question, answer, hidden | |
| `content_revisions` | version, snapshot, author_id, published | unique (workshop_id, version) |
| `host_revisions` | same shape for a host | |

Headline convention: text before the first `. ` is the upright part; the rest is the italic accent. A headline with no `. ` renders entirely upright.

Empty why, help, sessions, cover, or FAQ data is not rendered.

### Commerce

| Table | Columns that matter | Constraints |
|---|---|---|
| `registrations` | user_id, workshop_id, plan, amount_paise, status, attendee_name, email, phone_e164, seat_number, price_locked_at | one non-void registration per (user_id, workshop_id); status in pending, paid, failed, expired, refunded, cancelled |
| `seat_holds` | registration_id, workshop_id, expires_at, state | state in held, consumed, released, expired |
| `orders` | purpose, registration_id nullable, thanks_id nullable, razorpay_order_id, receipt, amount_paise, currency, status | unique razorpay_order_id; unique receipt; purpose in registration, gift, subscription |
| `payments` | order_id, razorpay_payment_id, status, amount_paise | unique razorpay_payment_id |
| `refunds` | payment_id, razorpay_refund_id, amount_paise, reason, status | unique razorpay_refund_id |
| `subscriptions` | user_id, host_id, thanks_id, razorpay_subscription_id, plan_amount_paise, status | unique razorpay_subscription_id |
| `passes` | registration_id, public_token, pass_code | unique public_token; unique pass_code |
| `checkins` | pass_id, staff_user_id, at | one successful check-in per pass |
| `attendance` | registration_id, source, override_by | unique registration_id; source in checkin, host_list, join_click, admin |
| `host_ledger` | host_id, payment_id, gross_paise, host_share_paise nullable, kind | one ledger row per payment |

Void statuses (failed, expired, refunded, cancelled) do not occupy the unique registration slot, so a failed checkout can be retried. Paid does occupy it.

### Appreciation, certificates, legal

| Table | Columns that matter | Constraints |
|---|---|---|
| `thanks` | host_id, user_id nullable, rating, message, chips, kind, status, guest_ip_hash, device_id | kind in free, gift, monthly; message ≤ 200; rating 1–5; free thanks count only when status is confirmed |
| `feedback` | registration_id, rating, message, chips | unique registration_id; rating required |
| `certificates` | registration_id, code, issued_at | unique code; unique registration_id; code `THX-CERT-[number]` |
| `testimonial_consents` | registration_id, consented_at, withdrawn_at, ip | only stored when the early-bird checkbox is on |
| `terms_versions` | version, draft_banner | |
| `terms_clauses` | version_id, position, heading, body | 12 rows per version until you replace them |
| `terms_acceptances` | registration_id, version_id, accepted_at, ip | |
| `notifications` | workshop_id, kind, reason, email_on, whatsapp_on, announce_on | kind in cancel, schedule_change |
| `webhook_events` | provider, event_id, type, payload, received_at | unique (provider, event_id) |
| `email_logs` | template, to_address, idempotency_key, status, provider_id | unique idempotency_key |
| `email_templates` | key, subject, body | |
| `site_settings` | key, value | nav labels, footer, disclaimers, share text, certificate design, SEO defaults |
| `media_assets` | hash, mime, alt, width, height, bytes | unique hash |
| `media_usages` | asset_id, target_type, target_id, slot | |
| `audit_logs` | actor_id, action, entity, version, diff, request_id, ip | append-only |
| `pages_content_versions` | same revision shape for site-wide strings | |

Thanks count on the page is `COUNT` of confirmed thanks for that host, cached in Redis and invalidated on confirm.

Guest free-thanks dedupe uses a hash of the IP and a first-party device cookie, plus the bot token from D6. This is an identification method, not a browser fingerprint library.

---

## 3. Route map

| URL | Who | Notes |
|---|---|---|
| `/w/[slug]` | public | Landing. Seeded workshop also answers `/claude-workshop`. |
| `/w/[slug]#helps` `/w/[slug]#share` | public | Scroll. |
| `/w/[slug]/register` | public | Web: side card. Under 760px container width: bottom sheet. |
| `/w/[slug]/register?plan=early` | public | Early Bird selected when the server says it is still valid. |
| `/w/[slug]/register#sessions` `#faq` `#terms` | public | Scroll. |
| `/registrations/[id]` | owner, admin | Tabs Pass, Receipt, Join, Certificate. |
| `/registrations/[id]/certificate` | owner, admin | Opens on the Certificate tab. |
| `/registrations/[id]/feedback` | owner, via signed link | Feedback mode. |
| `/hosts/[hostSlug]/appreciate` | public | Back link returns to landing, register, or confirmation, from the referrer the page stored. |
| `/host` | signed-in host or new host | Wizard step 1 and the workshop list. |
| `/host/workshops/[id]/edit` | that host | Opens on step 2. |
| `/admin` | admin | Hosts and Workshops tabs. |
| `/admin/workshops/new` | admin | Host on behalf. |
| `/admin/hosts/new` | admin | Add-new chip selected. |
| `/admin/hosts/[id]` | admin | Profile and images. |
| `/admin/hosts/[id]/workshops/new` | admin | Existing host selected. |
| `/admin/workshops/[id]/edit` | admin | Opens on step 2. |
| `/preview/[workshopId]` | owner, admin | Draft or cancelled. Bar: “Preview · Draft”, Edit, Publish. |
| `/pass/[token]` | public | Event info and “Confirmed” only. |
| `/signin` | public | Same dialog as the modal, for a direct visit. |
| `/account` | signed-in | Registrations, thanks, subscriptions. |
| `/verify/[certificateId]` | public | Name, workshop, host, date. |
| `/terms` | public | The 12 clauses. |
| `/checkin` | staff, admin | Proposed in D11. |
| 404, 500 | public | Prototype components, no new visual style. |

Slugs come from the title: lower case, non-alphanumerics become hyphens, trimmed, cut at 40 characters to match the prototype’s `slugOf`. A collision appends `-2`, `-3`. After publish, the slug changes only when an admin changes it, and the old slug is a redirect row.

Cancelled workshops that were public stay on `/w/[slug]` with the banner and with registration closed. Drafts are not on `/w/[slug]`.

---

## 4. API

Base path `/api/v1`. OpenAPI is generated from FastAPI. The TypeScript client is generated from that schema in CI.

Error body, every non-2xx:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Add the title, date and timings",
    "fields": {},
    "request_id": "req_…"
  }
}
```

Wizard failures use the exact strings in section 8 of the build prompt as `message`. List endpoints use cursor pagination: `limit`, `cursor`, `next_cursor`.

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/auth/session` | Firebase ID token | Verify, merge, set cookie |
| POST | `/auth/sign-out` | session | Revoke session |
| POST | `/auth/email-link` | public, rate limited | Create the Firebase link and queue Resend |
| GET | `/me` | session | Profile and roles |
| PATCH | `/me` | session | Name, phone |
| POST | `/me/export` | session | Queue a personal-data export |
| POST | `/me/delete` | session | Queue deletion |
| GET | `/me/registrations` | session | Account list |
| GET | `/me/thanks` | session | Thanks sent |
| GET | `/me/subscriptions` | session | Monthly gifts |
| POST | `/me/subscriptions/{id}/cancel` | session | Cancel at Razorpay |
| POST | `/hosts` | session | Self-register as host. Email must match the account |
| GET | `/hosts/me` | host | Own profile |
| PATCH | `/hosts/me` | host | Own profile |
| GET | `/hosts/me/workshops` | host | Own list |
| GET | `/hosts/{slug}` | public | Appreciate header |
| POST | `/hosts/{slug}/thanks` | public or session | Free, or start a gift / subscription |
| GET | `/workshops/{slug}` | public | Published landing payload. 404 for drafts |
| GET | `/workshops` | public | Sitemap source |
| POST | `/host/workshops` | host | Create draft |
| GET | `/host/workshops/{id}` | owner | Editor payload, including version |
| PATCH | `/host/workshops/{id}` | owner | Save. Requires `version`. 409 on conflict |
| POST | `/host/workshops/{id}/publish` | owner | Publish, or request review when the flag is on |
| POST | `/host/workshops/{id}/unpublish` | owner | Back to draft |
| POST | `/host/workshops/{id}/cancel` | owner | F20 |
| POST | `/host/workshops/{id}/reinstate` | owner | Reopen. Does not undo refunds |
| POST | `/host/workshops/{id}/end` | owner | Mark session ended |
| PUT | `/host/workshops/{id}/sessions` | owner | Replace the ordered session list |
| GET | `/preview/{id}` | owner, admin | Draft or cancelled payload plus bar |
| POST | `/registrations` | session | Hold seat, create order |
| GET | `/registrations/{id}` | owner, admin | Confirmation payload |
| POST | `/registrations/{id}/cancel` | owner | Attendee refund inside the window |
| GET | `/registrations/{id}/status` | owner | Poll up to 30s |
| POST | `/payments/verify` | owner | HMAC check, then redirect target |
| POST | `/webhooks/razorpay` | signature | Source of truth |
| POST | `/webhooks/resend` | signature | Delivery, bounce, complaint |
| GET | `/passes/{token}` | public | Redacted pass |
| GET | `/registrations/{id}/calendar.ics` | owner, admin | UTC ICS |
| GET | `/registrations/{id}/documents/{kind}.{ext}` | owner, admin | kind: pass, receipt, join, certificate. ext: pdf, png |
| POST | `/registrations/{id}/feedback` | owner or signed link | Unlock path |
| POST | `/registrations/{id}/appreciation-link` | owner | Resend, rate limited |
| GET | `/verify/{certificateId}` | public | Name, workshop, host, date |
| POST | `/checkin` | staff, admin | QR or manual code |
| GET | `/health/live` | public | Process up |
| GET | `/health/ready` | public | Postgres and Redis |
| GET | `/admin/summary` | admin | Hosts, Live, Other |
| GET | `/admin/hosts` | admin | |
| POST | `/admin/hosts` | admin | Add host |
| GET | `/admin/hosts/{id}` | admin | |
| PATCH | `/admin/hosts/{id}` | admin | |
| POST | `/admin/hosts/{id}/workshops` | admin | created_by admin |
| GET | `/admin/workshops` | admin | |
| POST | `/admin/workshops/{id}/refunds` | admin | One registration, outside of cancel |
| GET | `/admin/registrations` | admin | Search, filter |
| POST | `/admin/registrations/export` | admin | CSV, formula-injection safe |
| POST | `/admin/registrations/{id}/resend` | admin | |
| GET | `/admin/payments` | admin | |
| GET | `/admin/thanks` | admin | Moderation |
| GET | `/admin/feedback` | admin | |
| POST | `/admin/consents/{id}/withdraw` | admin | |
| GET | `/admin/users` | admin | |
| PUT | `/admin/users/{id}/roles` | admin | |
| GET | `/admin/audit` | admin | |
| GET | `/admin/email-templates` | admin | |
| PUT | `/admin/email-templates/{key}` | admin | |
| POST | `/admin/email-templates/{key}/test` | admin | |
| GET | `/admin/site` | admin | |
| PUT | `/admin/site` | admin | Versioned. 409 on conflict |
| GET | `/admin/media` | admin, or host for own assets | Filter used or unused |
| POST | `/admin/media` | admin, or host for own slots | Upload |
| POST | `/admin/media/{id}/replace` | same | |
| DELETE | `/admin/media/{id}` | same | 409 when a usage exists |
| POST | `/admin/revisions/{id}/rollback` | admin, or host for own | |

Staff who call a content route receive 403. A host who calls another host’s id receives 403.

---

## 5. Flows

Each row is the acceptance of that flow. None are done. Phase 0 only names them.

| ID | Flow | Done when |
|---|---|---|
| F1 | Sign-in | Google and email link set the cookie, refresh keeps it, sign-out clears it, return path and form values survive, Esc and × close the modal. Apple is absent. |
| F2 | Browse and share | WhatsApp, LinkedIn, X, Facebook, and Copy use `https://thankses.com/w/[slug]`. Missing WhatsApp group toasts “WhatsApp group link coming soon”. The privacy note is shown. Nobody is added to a group by the app. |
| F3 | Register and pay | Server picks the valid plans. Signed-out users go through F1 and return. Checkout opens as an overlay. Processing, success, failed, dismissed, expired, sold-out, already-registered, and slow-confirmation each have their own UI. |
| F4 | Seats and early bird | 10-minute hold, row lock, no oversell. Early bird ends 23:59:59 in the workshop timezone. After that the chip is gone and the API rejects the plan. |
| F5 | Confirmation | Owner or admin only. Four tabs. |
| F6 | Calendar | ICS in UTC for that workshop’s own start and end, plus a Google Calendar link. Button becomes “✓ Calendar file”. |
| F7 | Share pass | Native share, otherwise copy `https://thankses.com/pass/[token]`. Public page has no personal data and no check-in QR. |
| F8 | Downloads | Server PDF and PNG for the active tab. Pass includes the signed QR. |
| F9 | Appreciate | 1 free thanks per sender per host per day. Guests need the bot check. Gift and monthly charge through Razorpay and count only after confirmation. Success: “✓ Thanks sent to {first name}!” and the heart burst. |
| F10 | Feedback | Rating required, or the toast “Please rate the session to unlock your certificate”. Then “✓ Feedback sent. Unlocking certificate…” and the Certificate tab. A gift never blocks the unlock. |
| F11 | Session end | Worker emails the signed feedback link at end time. Checklist copy matches the three states. Host and admin can mark the session ended early. Resend shows “Link sent again on request (N×)”. |
| F12 | Certificate | Issued only if the session has ended, feedback exists, and attendance or an admin override exists. `/verify/[id]` shows name, workshop, host, and date. The demo disclaimer is gone. |
| F13 | Join | In person: venue, “Show your pass at the entrance”, Get directions. Online or Hybrid: platform from the link. Missing link: “Meet link not yet issued”. The link is never on a public page. It is in the 24-hour and 1-hour emails. |
| F14 | Terms | 12 clauses on the register page and `/terms`, draft banner kept. Pay stores version, time, and IP. Required checkbox: “I am 18 or older, or I am a parent or guardian registering for a minor”. |
| F15 | Host sign-up | Copy matches the prototype for new and returning hosts. Email matches the Firebase account. List actions: View, Edit, Publish or Cancel or Reinstate. |
| F16 | Admin hosts on behalf | Existing host chip or “+ Add new host”. `/admin/hosts/new` starts on Add new. `created_by` is admin. |
| F17 | Wizard | Steps 1–4. Tabs jump backward only. Continue toasts the first section 8 error. Preview saves a draft and shows the bar. Publish shows the dialog with the public URL. Live edit says “Save changes” and toasts “Changes saved · the live page is updated”. |
| F18 | Edit with registrations | Seats cannot drop below the confirmed count. Schedule changes confirm, then email. New prices do not rewrite old orders. Early bird end is on or before the workshop date. |
| F19 | Admin console | Counters Hosts, Live, Other. Workshop pills Live, Draft, Cancelled. Actions match the prompt. |
| F20 | Cancel and reinstate | Dialog copy, 160-character reason, three toggles default on. Email is Resend. WhatsApp is a manual `wa.me` link, and the UI says so. Banner text follows the announce toggle. Full refunds. Reinstate reopens and tells the admin that refunds already issued stay issued. |
| F21 | Time | UTC storage, timezone display, computed weekday, server-time countdown. |
| F22 | Account | Registrations, cancel and refund inside the window, thanks, cancel subscription. |
| F23 | Check-in | Camera plus manual code. Second scan, refunded, cancelled, and invalid each get a clear rejection. A successful scan writes attendance. |
| F24 | Attendee refund | Full refund at least 24 hours before start, window stored per workshop, seat released, pass void, email sent. |

Coverage names from section 19, each mapped onto a flow above: sign-in, browse, share, WhatsApp group, early-bird register, standard register, already-registered, pay, fail, dismiss, expire, sold out, confirmation, pass, receipt, join (3 modes), calendar, share pass, downloads, appreciate free, appreciate gift, monthly, feedback, session-end email, resend link, certificate, verify, terms, host sign-up, admin hosts for host, add host, wizard steps 1–4, preview, publish, edit live, cancel, reinstate, refunds, schedule change, account, check-in, attendee refund, admin content, roles, audit log.

### Wizard validation strings

Shown as the first toast, unchanged:

- “Select a host or add a new one”
- “Add the host's name, email and phone”
- “Enter a valid email”
- “Add the title, date and timings”
- “End time must be after the start”
- “Add the venue”
- “Map link must start with https://”
- “Add the standard and early bird prices”
- “Early bird must be lower than standard”
- “Early bird must end on or before the workshop date”
- “Use a Google Meet or Zoom link (https://…)”

Both prices are required, because that string requires both. Map link is optional and must be `https` when present. Venue is required unless mode is Online.

### Seed workshop

Used so public pages can be compared with the prototype. Display strings that D1 and D2 allow-list are the only intentional text differences.

| Field | Value |
|---|---|
| Title | Master Claude.ai, Claude Code & Claude Ship |
| Slug | `claude-workshop` |
| Host | Jobin Selvanose, headline “AI Expert Engineer”, added by admin |
| When | 2026-12-14 10:00–13:00 Asia/Kolkata |
| Mode | Hybrid |
| Venue | Indiranagar, BLR |
| Language | Malayalam + English |
| Seats | 100 |
| Prices | ₹249 standard, ₹199 early, early ends 2026-12-10 |
| Second host | Meera Nair, added by self, so the admin Hosts tab has two rows |

Sessions, why-join, how-it-helps, the four gain bullets, FAQ, and the 12 clauses are copied from the screen HTML into seed rows. Images: `design/host-photo.png` and `design/logo.png` go to `frontend/public/brand/` and into `media_assets` in phase 3.

---

## 6. Architecture choices

These are implementation choices. They do not add product rules. Say if you want a different one.

| Choice | What phase 1 will do |
|---|---|
| Same-origin API | Next.js proxies `/api/v1`. FastAPI is not a second public origin for the browser. |
| Session store | Postgres `sessions`, Redis cache. Cookie holds an opaque id. |
| CSRF | Double-submit cookie and `X-CSRF-Token`. |
| Queue | Redis, consumed by a separate Python process in the backend package. The library is pinned in phase 1 to a maintained async Redis worker. If that pin is unhealthy, the worker uses Redis Streams in-repo. |
| Documents | Headless Chromium on the worker, same CSS as the page. |
| Pagination | Opaque cursors. |
| Identifiers | Pass code, receipt code, and certificate code from database sequences. Public pass token is random. |
| Guest dedupe | IP hash plus a first-party device cookie. |
| Image pipeline | Decode, strip EXIF, write hashed derivatives to S3 or MinIO. |
| Revalidation | FastAPI calls Next.js with `REVALIDATE_SECRET` after publish, rollback, and media replace. |
| Pins | next 16.5.1, react 19.3.1, typescript 6.0.3, tailwindcss 4.3.5, firebase 13.5.0, @tanstack/react-query 5.108.7, react-hook-form 7.93.0, zod 4.6.7, fastapi 0.168.0, pydantic 2.14.4, SQLAlchemy 2.1.10, alembic 1.20.1, firebase-admin 7.8.0, Python 3.13, PostgreSQL 16. |

### Security bar carried into later phases

Object-level checks on every mutating route. Parameterised queries only. CORS allowlist is the web origin. CSP allows Firebase, `checkout.razorpay.com`, `api.razorpay.com`, and Google Maps embeds in `script-src`, `frame-src`, and `connect-src` as each one requires. Rate limits live in Redis. Secrets come from the environment. Personal data collected is name, email, and phone, plus the consents the person actually ticks. Export and delete exist on `/account`.

### What will not be copied from the prototype

Simulated pay. Hardcoded seat, pass, receipt, and thanks count in the UI. A changed name or email starting a second payment. Early-bird chip left on after expiry. Hardcoded “Sat, 14 Dec”. Gift amount, monthly flag, and message dropped on submit. Certificate without attendance. Cancel via `mailto:` only. “Demo prototype, not a valid certificate.” Instant publish with no audit row. Non-unique slugs. Apple button shown by default. Unescaped host text. Pages built by string replacement. The black demo bar, phone frame, “(demo)”, “Demo only”, “DEMO-4082”, `localStorage` demo state, hash routing, and canvas downloads.

---

## 7. Phase gates

Work stops at the end of each phase until you approve it.

| Phase | Delivers | Approval looks like |
|---|---|---|
| 0 | This document | You answer D1–D12, or accept the proposals |
| 1 | Repo, Compose, config, Postgres, Alembic, CI | `docker compose up` migrates and answers live and ready |
| 2 | Firebase session, roles, account shell | Sign-in survives refresh. First admin comes from the CLI |
| 3 | CSS, fonts, icons, four public pages, visual suite for those pages | DOM allow-list and pixel threshold, screenshot gallery |
| 4 | Hosts, wizard, preview, publish, edit, admin console | A workshop goes draft → preview → live → edit |
| 5 | Seats, Razorpay test, webhooks, passes, documents, calendar | Two browsers cannot buy the last seat twice |
| 6 | Email, reminders, session-end | Closing the tab still confirms, and the mail sends |
| 7 | Thanks, feedback, attendance, certificates, verify | Unlock rules hold, including a non-attendee |
| 8 | Cancel, reinstate, refunds, schedule-change | Banner, refunds, and the reinstate warning |
| 9 | Admin content, session editor, media, versions | Edit session 2, reorder, replace a photo, rollback, 409 on a stale version |
| 10 | Hardening, observability, ECS, runbook | CI green, rollback written, restore tested |

Phase 3’s visual suite is a gate of its own. Widths: 375, 406, 768, 1024, 1280, 1440, 1920. Heights: 667, 844, 900. States are the list in section 3.5 of the build prompt. Threshold stays at 0.1% differing pixels and 1px of shift. Diffs are CI artifacts. The threshold does not move. Allow-listed data differences are only the ones you accept in D1 and D2.
