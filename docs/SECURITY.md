# Information Security Architecture & Threat Model

**Platform:** 72nd Annual CAJCL State Convention Platform (`state.uhsjcl.org`)  
**Document Classification:** Technical Security Architecture & Threat Assessment  
**Audience:** Security Auditors, Technology Commissioners, System Architects  

---

## 1. Executive Summary & Security Principles

The CAJCL convention platform security model is built on five core architectural principles:
1. **Zero Cleartext Credentials:** The system stores zero plaintext passwords, login tokens, or session tokens.
2. **Strict Data Minimization & Paper-Only Health Forms:** High-risk elements (student emails, home addresses, dates of birth, payment cards, medical files) are never ingested into the digital database. Signed waivers and medical forms remain strictly on paper (mailed with the check; no Google Drive scanning).
3. **Role-Based Isolation (RBAC):** Every API endpoint enforces declarative permission scopes and strict institutional tenancy boundaries. Convention hosts see everything; sponsors see only their own chapter; logged-in students see only themselves; the public sees only schedule/map/aggregate counts (never student names or public awards lists).
4. **Open Code, Secret-Free & Vetted Vendors:** The code is public (open source). Nothing in it is a secret: the pepper, database credentials, Apps Script keys and GitHub tokens live only in Modal and GitHub Actions secrets, and security never depends on the code being hidden. All services with access to student PII must be vetted not to sell data or advertise to students.
5. **Automated Continuous Assurance:** Automated test suites validate that every API route enforces authentication and tenancy isolation before code merges.

---

## 2. Authentication & Credential Architecture

```mermaid
graph TD
    User([User Enters Code: DEL-K7M2N-9PQ4Z]) --> Normalize[Normalize Input: Strip dashes/spaces, uppercase, map O->0]
    Normalize --> Hash[Compute HMAC-SHA256 using CODE_PEPPER]
    Hash --> Query[(Lookup code_hmac in Turso DB)]
    Query -->|Found & Active| IssueToken[Generate 256-bit Random Token]
    Query -->|Not Found / Inactive| RateLimit[Increment Failed Attempt Counter]
    IssueToken --> StoreHash[(Store SHA-256 Token Hash in sessions)]
    IssueToken --> Client[Return Token to Browser localStorage]
```

### Login Token Cryptographic Design
- **Credential Format:** `PPP-XXXXX-XXXXX` (3-character role prefix + 9 Crockford Base32 characters + 1 modulo checksum symbol).
- **Entropy:** $9 \times \log_2(31) \approx 44.6\text{ bits}$ ($\approx 2.6 \times 10^{13}$ unique combinations).
- **Storage Protection:** Stored strictly as `HMAC-SHA256(CODE_PEPPER, normalized_code)`. The `CODE_PEPPER` resides exclusively in Modal Secrets and is never exposed to client applications or the database engine.
- **Session Tokens:** 256 bits of cryptographically secure randomness generated via `secrets.token_urlsafe(32)`. The database retains only the SHA-256 hash.

### Brute-Force Rate Limiting

| Protective Boundary | Threshold Limit | System Action | Threat Mitigated |
| :--- | :--- | :--- | :--- |
| **Per-Code Bucket** | 5 incorrect attempts per hour | Target login token temporarily disabled for 60 minutes. | Targeted guessing against a specific student or sponsor code. |
| **Per-IP Address Bucket** | 10 incorrect attempts per 15 minutes | Source IP locked out from authentication endpoints. | Automated distributed credential-stuffing sweeps. |

| **Join-Code Failures (per IP)** | 30 incorrect join codes per 15 minutes | Source IP refused further join attempts. | Walking the 8-character join-code space. Counted apart from sign-in failures (stored with a leading `j`), so a classroom typing one printed code cannot lock anyone out of signing in. |

*Join codes:* a chapter's 8-character join code (about 39 bits) is stored as plaintext, is distributed **only after** a student's parent-signed waiver and medical form are turned in, and is *not* a bearer credential: it can only create a **pending** account in that chapter, a sponsor can close or replace it at any moment, and a chapter accepts at most 150 pending students. Once a student sets their name, grade, and Latin level, only the sponsor can change those details.

*Emailed One-Time Codes (2FA):* Sponsors and every convention chair (any global scope: `*`, `registration`, `academics`, `awards`, `judge`, `activities`, `athletics`, `logistics`) enter a six-digit code emailed from `state@uhsjcl.org` after their login token, unless the browser was remembered within the last 14 days (`backend/lib/twofactor.py`). Codes are HMAC'd with the pepper and bound to one challenge; 10-minute lifetime, 5 wrong tries per challenge, resend every 30 s up to 5 times, 10 codes per account per hour. A sponsor may redirect the code to a different address only before their first successful code (chairs are alerted); afterwards the address is locked and only a Registration Chair changes it (`POST /admin/people/{id}/login-email`). Chairs can never change their own. The `auth.two_factor` setting turns it off for an email outage.

*Cryptographic Feasibility:* At the enforced rate limit of 960 attempts/day per IP, exhaustive search of 44.6 bits requires over 70 million years of continuous computation.

---

## 3. Authorization & Tenancy Isolation (RBAC)

The platform enforces strict role-based access control across all 86 API routes:

```text
person_roles  ──>  roles  ──>  role_scopes  ──>  [Route Guard Evaluation]
```

- **Declarative Route Guards:** Every backend endpoint declares its mandatory permission scope. Unit tests (`test_endpoints.py`) exhaustively query every route with unauthenticated tokens, invalid scopes, and cross-chapter credentials; unannotated routes fail CI automatically.
- **Tenancy Boundary Enforcement:** 
  - `sponsor`, `delegate`, and `chapter` scopes are strictly constrained by the caller's assigned `school_id`. Cross-chapter data access is rejected with HTTP 403 Forbidden.
  - Administrative scopes (`registration`, `academics`, `awards`, `*`) are restricted to verified Convention Board members.
  - `judge` scope permits evaluation of contest submissions blinded as `Entry N`. Author names, school affiliations, and source filenames are programmatically stripped. Users holding `academics` scope are barred from holding `judge` roles to prevent bias.
  - `athletics` scope (role `athletics_director`) runs Olympika: events, every sign-up with a name, heats, brackets and results. `logistics` scope (role `logistics_chair`) keeps the master convention schedule and sees no people. Both are global but NOT administrative (`auth.ADMIN_SCOPES`, grouped in `auth.CONVENTION_SCOPES`), so neither reaches a roster. Heats and games the Director schedules are written onto the master schedule by `lib/olympika.sync_schedule` in the same transaction (`source = 'olympika'`) and the Logistics endpoints refuse to edit or delete them, so the Logistics chair cannot alter athletics. The one unauthenticated read is `GET /public/schedule`, which returns published entries only and no names.
  - **Site pages (Google Docs).** The `registration` and `academics` scopes (and `*`) keep `site_pages` and press Publish (`/admin/pages*`). `GET /public/pages` is a second unauthenticated read: titles and public Drive links only. Trust boundary: the converted HTML lives in a Drive file shared with anyone who has the link, so the site build never trusts it. `scripts/build_pages.py` re-parses every file with the `lib/htmlclean.py` allowlist (no scripts, styles, event handlers, forms or non-http(s)/mailto/tel links; the only images kept are embedded `data:` png/jpeg/gif, which are re-checked by their first bytes, stripped of location/camera metadata and saved as the site's own files; only `href`, `colspan`, `rowspan` and an image's `alt` survive), and the page's CSP allows no script except the theme hash and no network at all. A new secret, `GITHUB_DISPATCH_TOKEN` (fine-grained, this repo, Actions read/write only), lets Modal start the rebuild; it can run workflows but not read or push code. Its worst case is spurious rebuilds; rotate it by replacing the Modal secret.
  - `activities` scope (role `activities_chair`) runs the at-convention photo contest: categories, and every photo with its delegate and chapter. Like `judge` it is global but NOT administrative (`auth.ADMIN_SCOPES`), so it reaches no roster. Uploaded photos are type-checked from their bytes (JPG/PNG only), re-encoded by the browser, and stripped server-side of Exif/XMP/IPTC metadata (location) before they reach Drive. It also keeps the activities potluck (`#/potluck`) and sees only approved helpers by name and chapter; a delegate's potluck pick is approved by their own chapter's sponsor (`require_person_in_scope`), never by the chair.

---

## 4. Cryptographic Implementation & Storage Security

### Encryption Standards
- **In-Transit:** Mandatory TLS 1.3 across all communication links (Browser ↔ CDN, Browser ↔ Modal API, Modal ↔ Turso Engine). Client-side credentials are never transmitted over unencrypted protocols.
- **At-Rest:** Turso database storage volumes are encrypted using AES-256.
- **Network Telemetry Anonymization:** Client IP addresses logged for security auditing are transformed via `HMAC-SHA256(CODE_PEPPER, ip_address)` to prevent bulk reverse-mapping of IPv4 addresses.

### Deliberate Architectural Boundary: Unencrypted Directory Data
- Database volume encryption protects data at rest against physical storage theft.
- However, application-level column encryption is deliberately omitted for attendee names and emergency contact details to maintain high-performance SQL indexing, sorting, and reporting. Security relies on API route authorization, secret isolation, and login token hashing.

---

## 5. Application Hardening & Vulnerability Mitigation

| Attack Vector | Defense Mechanism | Implementation Details |
| :--- | :--- | :--- |
| **SQL Injection (SQLi)** | 100% Parameterized Statements | Queries are stored in isolated `.sql` files (`backend/queries/`). CI tests reject dynamic string formatting or concatenations. |
| **Cross-Site Scripting (XSS)** | Text-Node DOM Injection & CSP | Client-side JavaScript injects dynamic values exclusively via safe text nodes (`document.createTextNode`). HTML meta tag enforces strict Content Security Policy. |
| **Clickjacking / Framing** | HTTP Security Headers | API emits `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and `frame-ancestors 'none'`. |
| **Resource Exhaustion (DoS)** | Strict Content Caps | Non-upload API requests enforce a 1 MB body-size limit. Creative contest file uploads enforce a strict 20 MB cap with MIME-type verification. |
| **Tampering & Audit Gaps** | Database Audit Triggers | Database mutations require an accompanying insert into `audit_log`. Administrative updates and payments are strictly append-only. |

---

## 6. Threat Modeling & Failure Mode Analysis

| Threat Scenario | Exploitation Vector | Blast Radius | Automated Mitigation / Recovery |
| :--- | :--- | :--- | :--- |
| **Leaked Join Code** | Handout photographed or posted publicly. | Spam *pending* accounts in one chapter (never billed, counted or shown publicly; capped at 150). | Sponsor closes joining or replaces the code; denies spam entries (full redaction). |
| **Misplaced Physical Packet** | Paper sheet left in classroom or photographed. | Exposure of 1 chapter roster (~30 delegate names). | Sponsor or admin clicks **Reissue Code**; voids former code and terminates active sessions immediately. |
| **Administrative Credential Leak** | Board login token exposed. | State-wide roster and reporting access. | System admin revokes compromised board role; regenerates login token; audits transaction log for unauthorized actions. |
| **Shared Terminal Session Abandonment** | User forgets to sign out on a shared Chromebook. | Unauthorized access via active session. | Global sign-out control revokes session token server-side; account dashboard permits selective remote revocation. |
| **Turso Database Token Exfiltration** | Database connection string compromised. | Relational database compromised; login tokens remain protected by HMAC. | Immediately rotate `TURSO_AUTH_TOKEN` in Turso and update Modal Secret bundle. |
| **President sign-in abused** | Someone presses "Convention President sign-in" repeatedly, or gains access to the conventionpresident@cajcl.org mailbox. | Spam: at most 10 codes an hour to that inbox. Mailbox takeover: full `*` access. | The address is a constant in `backend/lib/site.py` (changing it takes a reviewed commit, never a form). Codes expire in minutes and allow 5 tries. Protect that mailbox with its own 2-step verification; every President sign-in is in the audit log. |
| **Phone lookup misuse** | A chair searches phone numbers without need. | Adult phone numbers (no students' exist). | Only `registration`, `logistics`, `*`; every lookup is an audit entry. |
| **Public `/_admin/` copy** | While Coming soon, the full site sits at `/_admin/`. | None beyond the public site: every page still needs a login token. | Marked `noindex`; nothing on the landing page links to it. |
| **Modal Secrets Exfiltration** | Complete secret bundle exposed (`CODE_PEPPER` + DB tokens). | Database access plus ability to brute-force login tokens. | Critical incident: Regenerate pepper, rebuild database credentials, batch-reissue all convention credentials system-wide. |

---

## 7. Security Audit Findings & Hardening Status

### Remediated Security Enhancements
- **Salted IP Telemetry:** Replaced plain SHA-256 IP hashing with keyed HMAC-SHA256, mitigating pre-computed rainbow table attacks against IPv4 spaces.
- **Hardened HTTP Headers:** Emitted comprehensive security headers across all API responses, preventing iframe injection and MIME-sniffing exploits.
- **CSP Meta Enforcement:** Introduced strict Content Security Policy meta directives across the static application shell.

### Open Security Roadmap Items
1. **Session Longevity Reduction:** Current sessions persist for 180 days. A planned reduction to 72 hours for administrative accounts is scheduled alongside two-factor deployment.
2. **Two-Factor Authentication (2FA):** Built (`backend/lib/twofactor.py`) and tested. Live once the Apps Script `send` op is deployed (`.github/workflows/apps-script.yml`, `apps-script/README.md`) and a real code has reached a school-district inbox.
3. **Secret Hygiene in a Public Repository:** Before every commit, nothing secret or personal (`board.json`, `codes.txt`, `.clasprc.json`, `*.db`) may be staged; all are gitignored. If a secret is ever committed, rotate it, do not just delete it.

---

## 8. Certamen Practice Arena Security Gap Analysis

**Planned fix (after launch, `docs/carl/launch-plan.md` F1):** rebuild the arena as an ordinary page of the site behind the normal sign-in, in the main database, and delete the routes below. Until then:

The Certamen practice arena (`certamen-bot/`, `/certamen/*` endpoints) operates as an auxiliary service with a separate security baseline:

| Identified Vulnerability | Root Cause Analysis | Remediation Milestone |
| :--- | :--- | :--- |
| **Insecure Profile Override** | `POST /certamen/sync-user` updates user profiles without verifying existing PIN credentials. | Require current PIN validation before profile updates. |
| **Plaintext PIN Storage** | PIN values are stored unhashed in the auxiliary database. | Implement Argon2id / HMAC-SHA256 PIN hashing; remove PIN reflection from API responses. |
| **Unauthenticated Question Erasure** | `POST /certamen/questions/batch` with `replace=true` executes unauthenticated table truncation. | Restrict question management endpoints to verified `academics` or `*` scopes. |
| **Audit Logging Exemption** | Certamen database transactions bypass standard `Tx` auditing logic. | Route Certamen state mutations through standard transactional logging. |
