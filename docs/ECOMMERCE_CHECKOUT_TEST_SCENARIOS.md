# E-Commerce Checkout — Comprehensive Test Scenarios

This document defines functional, edge, and security-oriented test cases for the checkout journey: **cart**, **discount codes**, **payment**, **order confirmation**, and **email notifications**. Each scenario lists **preconditions**, **steps**, **test data**, and **expected results**.

**Assumptions (adjust to your stack):**

- Checkout is server-authoritative (prices, tax, discounts computed on the backend).
- Payments use a PCI-compliant provider (tokenization); raw card data never persists in the application database.
- Session/cart is identified by authenticated user or opaque cart token (HttpOnly cookie).

---

## 1. Shared Test Data Catalog

| ID | Type | Value | Notes |
|----|------|--------|--------|
| P1 | Product | SKU `BOOK-001`, price `$19.99`, stock `100` | Physical good |
| P2 | Product | SKU `DIG-002`, price `$9.99`, stock `∞` (digital) | No shipping |
| P3 | Product | SKU `LOW-003`, price `$5.00`, stock `2` | Low stock boundary |
| U1 | User | `buyer@example.com` / known password | Verified email |
| U2 | User | `unverified@example.com` | Email not verified (if applicable) |
| DC10 | Discount | Code `SAVE10`, 10% off cart subtotal, max `$50` cap | Valid window |
| DC20FIX | Discount | Code `MINUS5`, `$5` off, min cart `$30` | Fixed amount |
| DCEXP | Discount | Code `OLD`, expired yesterday | Invalid by date |
| DCUSE | Discount | Code `ONCE`, single-use, already redeemed by U1 | Usage limit |
| PM_OK | Payment | Token `tok_visa_ok` (test) | Provider success |
| PM_DECL | Payment | Token `tok_charge_declined` (test) | Provider decline |
| PM_3DS | Payment | Token requiring 3DS / SCA (test) | Challenge flow |

---

## 2. Cart — Positive Scenarios

| TC-ID | Title | Preconditions | Steps | Test Data | Expected Results |
|--------|--------|---------------|-------|-----------|------------------|
| CART-P-01 | Add single in-stock item | Catalog available | Add P1 ×1 to cart | P1 | Cart line qty=1, line total `$19.99`, cart subtotal `$19.99` |
| CART-P-02 | Add multiple quantities | P3 stock ≥3 | Add P3 ×3 | P3 qty 3 | Qty 3, line `$15.00`, inventory reserved or decremented per business rules |
| CART-P-03 | Add second SKU | Empty cart | Add P1 ×1, then P2 ×1 | P1, P2 | Two lines; subtotal `$29.98` |
| CART-P-04 | Merge duplicate SKU | P1 already in cart qty 1 | Add P1 ×2 more | P1 +2 | Single line qty 3, line total `$59.97` |
| CART-P-05 | Update line quantity | P1 in cart | PATCH line qty to 2 | qty `2` | Line total `$39.98`; server recomputes totals |
| CART-P-06 | Remove one line, keep others | Multi-line cart | DELETE P2 line | — | P2 removed; totals reflect remaining lines |
| CART-P-07 | Clear cart | Non-empty cart | Clear cart endpoint or remove all lines | — | Cart empty; subtotal `0`; no orphan discount locks |

---

## 3. Cart — Negative & Edge Scenarios

| TC-ID | Title | Preconditions | Steps | Test Data | Expected Results |
|--------|--------|---------------|-------|-----------|------------------|
| CART-N-01 | Add unknown SKU | — | POST line with invalid SKU | `SKU-99999` | `404` or `422`; no cart mutation |
| CART-N-02 | Quantity zero or negative | P1 in cart | Set qty `0` or `-1` | `0`, `-1` | `422` validation error; qty unchanged or line removed per API contract |
| CART-E-01 | Empty cart checkout | Cart empty | Navigate to checkout / POST checkout | — | Blocked with clear message; no payment intent created |
| CART-E-02 | Exceed available stock | P3 stock 2 | Add P3 ×10 | qty `10` | `409` or `422`; qty clamped or request rejected; message references stock |
| CART-E-03 | Concurrent add race | P3 stock 1 | Two parallel requests each add P3 ×1 | parallel | At most one succeeds; other fails or waits; no negative stock |
| CART-E-04 | Price change mid-session | P1 price updated after add | Complete checkout | old cached UI price | Server uses **current** catalog price; order reflects server price; user notified if UI differed |
| CART-E-05 | Digital + physical mixed | — | Add P1 and P2 | — | Shipping section behavior correct (required for P1 only if applicable) |

---

## 4. Discount Codes — Positive Scenarios

| TC-ID | Title | Preconditions | Steps | Test Data | Expected Results |
|--------|--------|---------------|-------|-----------|------------------|
| DISC-P-01 | Apply valid percentage | Subtotal `$100` | Apply DC10 | `SAVE10` | Discount `$10` (10%); subtotal after discount `$90` (pre-tax) |
| DISC-P-02 | Apply fixed amount above minimum | Cart `$40` | Apply DC20FIX | `MINUS5` | Discount `$5`; eligible |
| DISC-P-03 | Stack policy — single code only | Policy: one code | Apply second valid code | second code | First removed or second rejected per rules; totals consistent |
| DISC-P-04 | Remove discount | Code applied | Remove coupon | — | Totals revert; tax/shipping recomputed |

---

## 5. Discount Codes — Negative & Edge Scenarios

| TC-ID | Title | Preconditions | Steps | Test Data | Expected Results |
|--------|--------|---------------|-------|-----------|------------------|
| DISC-N-01 | Expired code | — | Apply DCEXP | `OLD` | `422`/`400`; no discount; user-safe message |
| DISC-N-02 | Unknown code | — | Apply `NOTREAL` | `NOTREAL` | `422`; no discount |
| DISC-N-03 | Below minimum spend | Cart `$20` | Apply DC20FIX (min `$30`) | `MINUS5` | Rejected; subtotal unchanged |
| DISC-N-04 | Usage exhausted | DCUSE consumed | Apply DCUSE | `ONCE` | Rejected; audit log if required |
| DISC-E-01 | Case sensitivity | Code stored uppercase | Enter `save10` | mixed case | Behavior per spec: either accept normalized match or reject consistently |
| DISC-E-02 | Whitespace trimming | — | Apply ` SAVE10 ` | padded | Trimmed match applies or consistent rejection |
| DISC-E-03 | Duplicate apply | Code already on cart | Apply same again | `SAVE10` | Idempotent success or clear “already applied” |

---

## 6. Payment Processing — Positive Scenarios

| TC-ID | Title | Preconditions | Steps | Test Data | Expected Results |
|--------|--------|---------------|-------|-----------|------------------|
| PAY-P-01 | Successful charge | Valid cart, totals | Create payment intent; confirm with PM_OK | `tok_visa_ok` | Provider returns success; order `paid` or `processing` |
| PAY-P-02 | Idempotent payment retry | Network flake after success | Retry same idempotency key | same `Idempotency-Key` | Single charge; duplicate request returns same outcome, no double charge |
| PAY-P-03 | 3DS / SCA success | Card requires challenge | Start payment; complete challenge | PM_3DS | Order completes after successful authentication |
| PAY-P-04 | Amount matches server total | Discount + tax | Pay exact server `amount_cents` | matching cents | Capture succeeds; mismatch rejected (see security) |

---

## 7. Payment Processing — Negative & Edge Scenarios

| TC-ID | Title | Preconditions | Steps | Test Data | Expected Results |
|--------|--------|---------------|-------|-----------|------------------|
| PAY-N-01 | Declined card | Valid cart | Pay with PM_DECL | decline token | Order not confirmed; cart intact; user message generic (“payment failed”) |
| PAY-N-02 | Invalid payment token | — | Submit malformed / unknown token | `tok_invalid` | `422`/`402`; no order |
| PAY-N-03 | Partial amount | Malicious client | Send amount less than order total | lower `amount` | Server rejects; no fulfillment |
| PAY-N-04 | Wrong currency | Order USD | Attempt EUR charge | `eur` | Rejected; no mismatched capture |
| PAY-E-01 | Timeout / webhook late | Provider slow | Complete UI; webhook arrives late | — | Final state reconciled via webhook; no duplicate shipments |
| PAY-E-02 | Double-submit checkout | User double-clicks Pay | Two submits without idempotency | — | At most one order; UI disables button; server enforces idempotency |

---

## 8. Order Confirmation — Positive Scenarios

| TC-ID | Title | Preconditions | Steps | Test Data | Expected Results |
|--------|--------|---------------|-------|-----------|------------------|
| ORD-P-01 | Confirmation page | Paid order | Open `/orders/{id}` | valid order id | Shows line items, prices, taxes, discounts, shipping, **masked** payment summary |
| ORD-P-02 | Confirmation API | Mobile app | GET order by id with auth | Bearer U1 | `200` + full server-computed breakdown |
| ORD-P-03 | Inventory decremented | Physical item | After payment success | P1 | Stock reduced; oversell impossible |

---

## 9. Order Confirmation — Negative & Edge Scenarios

| TC-ID | Title | Preconditions | Steps | Test Data | Expected Results |
|--------|--------|---------------|-------|-----------|------------------|
| ORD-N-01 | Other user’s order | U2 logged in | GET U1’s order id | cross-user id | `403` or `404` (no enumeration) |
| ORD-N-02 | Non-existent order | — | GET random UUID | fake id | `404` |
| ORD-E-01 | Replay paid session | Old success URL | Refresh POST pay | — | No new charge; shows idempotent result |

---

## 10. Email Notifications — Scenarios

| TC-ID | Title | Preconditions | Steps | Test Data | Expected Results |
|--------|--------|---------------|-------|-----------|------------------|
| EM-P-01 | Order confirmation email | Successful checkout | Complete order | U1 | Email to U1: order number, summary, support link; **no** full PAN |
| EM-P-02 | Payment failed email (optional) | Decline flow | PM_DECL | U1 | Optional notification with retry guidance; no sensitive card data |
| EM-P-03 | BCC / internal ops (if used) | Feature on | Place order | — | Only non-sensitive data in internal copy |
| EM-N-01 | Invalid email domain | Registration allows typo | Checkout as guest with bad MX | `user@invalid-domain-12345.xyz` | Validation at capture or bounce handling per product policy |
| EM-E-01 | Rate limit abuse | — | Rapid repeated checkout attempts | — | Throttling; abuse signal without leaking account existence |

---

## 11. Security Test Scenarios

| TC-ID | Title | Preconditions | Steps | Test Data | Expected Results |
|--------|--------|---------------|-------|-----------|------------------|
| SEC-01 | Server-side price trust | Attacker edits client JSON | Submit checkout with line price `$0.01` | tampered `unitPrice` | **Ignored**; server uses DB/catalog price only |
| SEC-02 | Discount tampering | Attacker adds fake `discountTotal` | POST checkout body includes client discount | forged field | Server recomputes from applied coupon record; mismatch rejected |
| SEC-03 | SQL injection — coupon code | App uses parameterized queries | Apply code `'; DROP TABLE orders;--` | SQLi string | Treated as literal string; **no** DB error; request fails gracefully |
| SEC-04 | SQL injection — search/SKU | If SKU in raw query (anti-pattern) | Add to cart with malicious SKU | `' OR 1=1--` | Rejected or parameterized; no data leak |
| SEC-05 | Mass assignment | Extra JSON fields | `{"isAdmin": true}` on profile/cart | extra keys | Stripped or ignored; no privilege change |
| SEC-06 | CSRF on state-changing cart | Session cookie auth | POST without CSRF token (if cookie-based site) | — | `403` / rejected (N/A for pure token API) |
| SEC-07 | Broken access — another user’s cart | U2 session | PATCH U1’s cart id | foreign cart id | `403`/`404` |
| SEC-08 | Payment data logging | Pay with test PAN | Inspect app logs | test card | **No** full PAN/CVV in logs; only last4 + brand if needed |
| SEC-09 | Webhook signature | Fake webhook POST | Unsigned provider callback | forged body | `401`/`403`; order state unchanged |
| SEC-10 | Rate limit checkout | Anonymous | Burst checkout creates | high RPS | `429`; CAPTCHA or cooldown per policy |

---

## 12. PCI & Payment Data Validation (Security-Focused)

| TC-ID | Title | Steps | Test Data | Expected Results |
|--------|--------|-------|-----------|------------------|
| PCI-01 | No raw PAN in API responses | Complete checkout; capture traffic | — | Responses contain tokens / last4 only |
| PCI-02 | CVV not stored | Inspect DB after payment | CVV entered once | No CVV column populated |
| PCI-03 | TLS only | HTTP request to API | `http://` | Redirect blocked or refused |
| PCI-04 | Client sends PAN to your API (forbidden) | POST `/pay` with raw PAN | `4242424242424242` | `400` — instruct client to use provider.js / tokenization |

---

## 13. Suggested Automation Mapping (Example)

| Area | Suggested test type | Notes |
|------|---------------------|--------|
| Cart | API contract tests + concurrency test | Use unique session per test |
| Discounts | Parameterized tests for rules matrix | Table-driven from CSV/JSON |
| Payment | Provider test mode + webhook simulation | Mock provider in CI |
| Email | Outbox / Mailhog assertion | Assert subject + no PAN regex |
| Security | Fuzz SKUs/coupon fields + static analysis | Pair with ORM/query parameterization audit |

---

## 14. Traceability Checklist

- [ ] All cart totals computed server-side for every TC under **Cart** and **Discount**.
- [ ] Checkout blocked on empty cart (**CART-E-01**).
- [ ] At least one **declined** and one **successful** payment path.
- [ ] **Idempotency** verified for payment and order creation.
- [ ] **Cross-user** access denied for orders and carts.
- [ ] **SQLi** strings in coupon/SKU fields cause no DB exceptions or leaks.
- [ ] Confirmation email contains **no** sensitive payment artifacts.

---

*Document version: 1.0 — E-commerce checkout QA scenarios.*
