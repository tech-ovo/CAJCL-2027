# Data Privacy, Security & Regulatory Compliance Specification

**Platform:** 72nd Annual CAJCL State Convention Platform (`state.uhsjcl.org`)  
**Operator:** California Junior Classical League (CAJCL), 501(c)(3) Non-Profit  
**Document Classification:** Regulatory & Operational Compliance Specification  
**Applicable Legal Frameworks:** COPPA (16 CFR Part 312), FERPA (34 CFR Part 99), SOPIPA (Cal. Bus. & Prof. Code § 22584), AB 1584 (Cal. Educ. Code § 49073.1), Cal. Civ. Code §§ 1798.81.5 & 1798.82  

---

## 0. What is true at launch (3 December 2026)

Where a later section describes something differently, **this section wins**
until that section is rewritten.

| Change | Detail |
|---|---|
| **Students: no contact data at all** | `guardian_name` and `guardian_phone` were removed from the schema. A delegate row cannot hold an email or a phone number (database `CHECK`). Emergency contacts are on the paper Medical Form only. |
| **Adults' phone numbers** | Collected for sponsors (by the Registration Chair at chapter creation) and other adults (their own form). Visible to their own chapter's sponsor and, through the audited **Phone lookup**, to the Registration and Logistics Chairs and `*`. |
| **Google Drive** | The Apps Script runs on state.uhsjcl@gmail.com. It sends email, and (since 6 December 2026) contest entries, convention photos and site pages are stored in a folder on that account's Drive once those features open. Since 8 December 2026 it also holds **each chapter's scanned forms** (below). |
| **Scanned forms (December 2026)** | Sponsors mail the signed CAJCL Waiver and Medical Form with the check AND upload a scan of each to their chapter's own folder ("17 — University High School [HS] — Irvine") under the root folder set in `drive.forms_root`. The folder is shared, as editor, only with that chapter's sponsors (their sign-in addresses; re-sharing is off, no notification email) and the Registration Chairs; a sponsor removed from the chapter loses access automatically. The website never reads, stores or shows the scans: chairs tick "scan received" (counts toward completion) and "paper received" on the roster. Covered by the existing parental consent on the waiver, which already allowed collection by the convention; nothing on the waiver changes. Every folder is trashed in the May 12, 2027 deletion (and by the demo reset). |
| **Pronunciation guide (December 2026)** | Optional "how to say your name", typed by a student or adult when joining. Shown on their chapter's roster to the sponsor and chairs, for reading names aloud. Blanked by redaction and the May 12 deletion. |
| **Approval locks; the privacy page (December 2026)** | A person may correct their own name, pronunciation, grade, Latin level and sheet until their sponsor approves their finished registration; after that only the sponsor or a chair changes it. The privacy page now shows the CAJCL Privacy Policy word for word, followed by this site's own practice. CAJCL's policy commits to no retention period; this site deletes **60 days after the convention (May 12, 2027)**. A Registration Chair may mark a paper form waived. Adults' volunteer roles carry their chosen days and rounds. |
| **Board role** | Every board member holds the `board` scope: signup COUNTS on the Board page (no names, no chapters) and the announcement banner. A global scope, so they get emailed sign-in codes. |
| **Not attending** | An administrator can mark a board member not attending: they keep sign-in and roles but leave every count, meal list, invoice and name tag. |
| **Certamen practice** | A site page for approved delegates with a submitted activity sheet. Its separate database holds only person and chapter ids, how many tossups each person answered and got right, and which questions they solved; no names. Deleted with the person on redaction. The old arena's own usernames and PINs are dropped. |
| **Substitutes** | After February 13 a person a sponsor adds is marked as a substitute (`people.is_substitute`). |
| **Automatic email** | Only the six-digit sign-in code and the "sponsor changed their sign-in address" alert to state@uhsjcl.org. The welcome email (login tokens, join code) and the "check arrived" email are drafted by the site and sent by a chair by hand. There is no automatic registration-confirmation email. |
| **Adults join with the join code** | As chaperone or SCL, pending until the sponsor approves, like students. A pending person may delete their own account. |
| **Public code** | The repository is public (open source). No secret or personal data is ever committed; secrets live in Modal and GitHub Actions. Confirmed by CAJCL on 3 December 2026. |
| **President sign-in** | A six-digit code to conventionpresident@cajcl.org (a constant in `backend/lib/site.py`) opens the `*` "Convention Presidents" account at `/_admin/`. |
| **Public site mode** | While registration is closed the public sees a static landing page with no script; the full site is at `/_admin/` (noindex). |

---

## 1. Executive Summary & Governance Scope

This document defines the data privacy safeguards, architectural security boundaries, and regulatory compliance posture for the CAJCL State Convention digital platform under the **Parental-Consent-Gated Single-System Architecture** approved by CAJCL leadership (superseded prior ID-only proposals).

To run the convention cleanly in a single system, the platform stores the minimum attendee information needed (name, school/chapter, grade, Latin level, meal preference, and event selections) **strictly after verifiable parental consent** is collected on the updated **CAJCL Student Waiver and Permission Form**. Students without parental consent cannot attend and must not be given a chapter Join Code.

### Statutory Applicability Matrix

| Regulatory Framework | Jurisdiction / Entity Threshold | Platform Applicability Determination | Compliance Strategy |
| :--- | :--- | :--- | :--- |
| **COPPA** (16 CFR Part 312) | Operators collecting PII online from children under 13. Excludes 501(c)(3) entities under FTC Act §5. | **Voluntary Full Adherence:** Middle school delegates include students aged 11–12. CAJCL enforces COPPA standards as industry best practice. | Explicit parental consent clause on physical CAJCL Waiver **required before** distributing chapter Join Codes; zero student emails/phones/DOBs/addresses; dual-layer photo metadata stripping; May 12, 2027 purge. |
| **FERPA** (34 CFR Part 99) | Educational agencies receiving federal funding. | **Parental Consent & Role Isolation:** Student data is collected for CAJCL convention administration with explicit parent/guardian consent on the CAJCL Waiver. | Strict chapter tenancy isolation (sponsors see only their own students; logged-in students see only themselves; convention hosts see all; public sees zero student names); no commercial redisclosure. |
| **SOPIPA** (Cal. Bus. & Prof. Code § 22584) | Operators of sites designed, marketed, and used primarily for K–12 school purposes. | **Mandatory Compliance:** The system directly administers interscholastic K–12 academic competition activities. | Strict ban on selling data, targeted advertising, or commercial profiling; vetted infrastructure providers (Modal & Turso approved; other tools require adult sign-off); 10-day backup expiration and May 12, 2027 purge. |
| **AB 1584** (Cal. Educ. Code § 49073.1) | Contracts between California LEAs (school districts) and third-party digital providers. | **Standard Addendum Availability:** Provides required statutory terms in the Privacy Policy for participating districts. | Standard student records addendum incorporated into Privacy Policy (§10); aligned with CAJCL's official Privacy Policy authored by CAJCL State Co-Chair Fred Muth. |

---

## 2. End-to-End Data Flow Architecture

```mermaid
graph LR
    subgraph Client Layer
        Browser[Client Browser]
    end

    subgraph CDN & Static Edge
        GHP[GitHub Pages CDN]
    end

    subgraph Compute & Logic Tier
        Modal[Modal Serverless API]
        Worker[Asynchronous Workers]
    end

    subgraph Data & Storage Tier
        Turso[(Turso Database - Encrypted at Rest)]
        CertDB[(Certamen Isolated DB)]
        Drive[(Google Drive - Restricted Contests, Photos & Sheet Backups)]
    end

    Browser -->|Static HTTPS Request| GHP
    Browser -->|Authenticated API REST| Modal
    Modal -->|Connection Pool / TLS| Turso
    Modal -->|Isolated Context| CertDB
    Modal -->|Background Task| Worker
    Modal -->|HMAC Webhook| Drive
```

### Data Flow Lifecycle Stages
1. **Public Browsing:** Anonymous visitors access pre-rendered HTML/CSS from GitHub Pages CDN. Public pages expose **only** the convention schedule, map, informational pages, and pre-aggregated integer counts (`/public/stats`) — **never** student names or public awards lists. Public links are distributed via physical QR codes or emails to registered attendees, not widely on social media.
2. **Authentication & Sponsor One-Time Codes:** Attendees enter their login token (`PPP-XXXXX-XXXXX`). Modal validates against `HMAC-SHA256(pepper, code)` in Turso. To secure student data, **sponsors and every convention chair (any global scope) are emailed a six-digit one-time code** from `state@uhsjcl.org` (Apps Script / GmailApp) when they sign in on a browser not remembered in the last 14 days (`backend/lib/twofactor.py`, migration 016). Delegates and ordinary adults never receive one. On success, a 256-bit cryptographically secure session token is issued; only its SHA-256 hash is retained.
3. **Consent-Gated Join Code Registration:** Sponsors first distribute and collect signed paper **Medical Forms** (all attendees) and **CAJCL Waivers** (students only, containing parental consent for online data use). **Only after a student's waiver and medical form are submitted** does the sponsor distribute the chapter Join Code sheet (also specified in the Convention Book for adults: SCL, Sponsors, and Chaperones). Students enter their name, grade, and Latin level; once set, **only the sponsor can change those details**. Sponsors can observe and edit all student-entered data, approve/remove students, reset their join code, and enable/disable joining.
4. **Digital Activity Sheets & Deadlines:** Registration opens in **mid-December 2026** (chapters start on the CAJCL Database from December 1). Activity sheets lock after **February 13, 2027**. Substitutions are permitted through **February 26, 2027** (with updated paper forms mailed or brought to Friday check-in).
5. **Digital Contest Uploads:** Pre-convention creative submissions (Digital Art/Poster, Latin Slogan, English Slogan, Modern Myth, Original Poetry), Scrapbook Pictures, and Publicity Portfolio are due **March 6, 2027** on the website (Digital Scrapbook due **March 13 at 10:00 AM**). Files transmit via Modal to Google Drive via an authenticated webhook puppet.
5a. **At-Convention Photo Contest:** During convention, delegates may upload one photo per open category (`#/photos`), with an optional caption, from their phone. The browser (`frontend/public/js/pages/photos.js`) re-draws each photo onto an HTML5 canvas (≤2400 px JPEG + 480 px thumbnail), removing location, camera, and time metadata; the server (`backend/lib/photos.py`) verifies magic bytes and strips JPEG `APP1` (EXIF/XMP), `APP13` (IPTC), and `COM` segments as well as PNG `eXIf`, `tEXt`, `iTXt`, `zTXt`, and `tIME` chunks. Only the Activities Chair (`activities` scope) and Convention Presidents see photos inside the portal. A photo is deleted (Drive trash) when withdrawn, taken down, when its category is deleted, or when the student is redacted.
5b. **Olympika Sign-Ups and the Convention Schedule:** Delegates sign up for Olympika events (`#/olympika`). The master convention schedule (`#/schedule`) is public and contains no personal data: Olympika appears on it only as event, heat or round, time, and place.
5c. **Activities Potluck:** The Activities Chair posts activities that need help. A chapter's sponsor or chapter leader signs the chapter up (no individual names); the Activities Chair sees the chapters and their sponsors' names and emails. Sign-ups are deleted with everything else on May 12, 2027; redacting the person who signed up removes their name from it.
6. **Double-Blind Judging:** Evaluators holding the `judge` role access contest files anonymized as `Entry N`. Student names, school chapters, and source filenames are programmatically stripped from judging views.
7. **Waiver & Medical Documentation (Paper, with a scan in the chapter's Drive folder):** Signed liability waivers and medical forms are mailed to **University High School c/o Mark Michalak, 4771 Campus Drive, Irvine, CA 92612** in the same package as the chapter's registration check by **February 13, 2027** (updated forms for substitutions may be mailed or brought to Friday check-in). As in past years, sponsors also upload a scan of each form to their chapter's private Google Drive folder, in case a shipment is lost (`backend/lib/formsfolder.py`). The folder is shared only with that chapter's sponsors and the Registration Chairs. **No health information enters the application database**: the site records only whether a scan and the paper have been received.
8. **Reliable Secondary Backup & Post-Convention Data Purge:** Critical operational data (all registration data and the schedule) is exported/synced to a restricted, reliable secondary backup (e.g., a private Google Sheet / rolling Drive backups) in case of a tool outage, with rolling backups automatically deleted after **10 days**. Exactly 30 days post-convention (**May 12, 2027**), all student and adult PII, authentication credentials, uploaded contest/photo files, and Google Sheet backups are permanently expunged, retaining only a de-identified statistical archive (badge/person number, chapter, grade, Latin level, placements).

---

## 3. Information Classification & Data Inventory

| Classification Category | Data Fields Captured | Target Subjects | Ingestion Method | Retention Period |
| :--- | :--- | :--- | :--- | :--- |
| **Student Delegate Records** | Legal Name, Chapter & Division (MS/HS), Academic Grade (6–12), Latin Level, Meal Preference, Attendance Status (`active`, `cancelled`, `cancelled_paid`) | Student Delegates (Grades 6–12) | Consent-gated Join Code (`#/join`) or Sponsor Roster Import (`#/roster`) after paper waiver & medical form submission | Operational PII purged **May 12, 2027** (rolling backups expire in 10 days); de-identified archive retained |
| **Academic & Event Data** | Testing Categories, Creative/Graphic Arts, Olympika Sign-Ups, Ludi Sign-Ups, Contest Submissions, Potluck Sign-Ups (by chapter) | Student Delegates | Delegate or Sponsor Form | Purged **May 12, 2027** (De-identified counts & placements archived) |
| **Photo Contest Entries** | Photograph (all EXIF/XMP/IPTC/GPS metadata stripped in browser and server), Optional Caption, Category | Student Delegates | Student's own upload at convention | Purged **May 12, 2027** (Drive `Photo Contest` folder deleted); removed at once on withdrawal, takedown, or redaction |
| **Adult Contact Info** | Full Legal Name, Role (`SPO`, `VOL`, SCL, Board), Email Address (for sign-in codes), Phone (visible to own sponsor and, audited, to Registration/Logistics Chairs), Latin Competency, Meal Preference, Volunteer Availability | Sponsors, Chaperones, SCL, Board Advisors | Sponsor Provisioning / Adult Sheet | Purged **May 12, 2027** |
| **Cryptographic Auth** | Code HMAC, emailed one-time code HMAC (`login_challenges`), trusted-browser token SHA-256 hash (`trusted_browsers`, 14 days), Session Token SHA-256 Hash, Hashed IP, User-Agent | All Registrants | Automated / System Generated | Purged **May 12, 2027** |
| **Chair Sign-In Email** | `people.login_email` for a STUDENT convention chair (board member) only: the one address their sign-in codes go to. Set by the Registration Chairs, never by the student. Not shown on any roster or export to other chapters. | Student board members holding a chair role | `board.json` / Registration Chair | Removed when the chair role ends or by redaction; purged **May 12, 2027** |
| **Public Information Pages** | Text written in Google Docs and published on the site (hotel list, white book, instructions). Contains NO registrant data; embedded images have metadata stripped via `photos.strip_metadata` | Board members (authors) | Administrator pastes Doc link; Apps Script converts it | Kept until the page is removed; not personal data |
| **Scanned Paper Forms** | Scans of the signed CAJCL Waiver and Medical Form (including the health and emergency-contact information on them) | Every attendee | Sponsor uploads to the chapter's Google Drive folder; the site stores only received/not received | Folders trashed **May 12, 2027**; removed sponsors lose access at once |
| **Financial Accounting** | Chapter Name, Check Number, Ledger Amount, Discounts, Remittance Notes | Sponsoring Chapters | Administrative Entry | Retained for 501(c)(3) tax audit requirements (7 years; zero student PII) |

### Explicitly Excluded Data Elements (Deliberate Non-Collection)
- **Student Email Addresses & Phone Numbers:** System architecture strictly rejects delegate contact details; all communications route through adult sponsors. The ONE exception is a student convention chair's own sign-in email (above), needed because chairs can see other students' records and must receive emailed codes.
- **Home Addresses & Social Security Numbers:** Never requested or accepted.
- **Birth Dates:** Student eligibility is governed strictly by academic grade (6–12).
- **Payment Card Data:** System accepts no electronic card processing; all fees remit via a single physical institutional check.
- **Digital Health Records:** No medical data is typed into or stored in the web database. Scans of the signed forms live only in each chapter's Drive folder (above), never in the database, never shown by the site.

---

## 4. Vendor Risk Assessment & Sub-Processor Matrix

Per CAJCL leadership guidelines, **all websites and tools with access to student PII must not sell data or advertise to students**, and an adult leader must vet any new site or tool before use. Modal and Turso have been reviewed and approved by CAJCL leadership; other tools (including any third-party convention game tools) require adult verification before use with student PII.

| Sub-Processor | Service Role | Security Certification | Vetting Status | Data Transferred |
| :--- | :--- | :--- | :--- | :--- |
| **Modal Labs, Inc.** | Serverless Compute Backend, Asynchronous Workers | SOC 2 Type II, TLS 1.3, Encrypted at Rest | **Approved by CAJCL leadership** (no data selling / no ads) | Ephemeral compute payloads, API execution context |
| **Turso (ChiselStrike)** | Distributed libSQL (SQLite) Relational Database | SOC 2 Type II, AES-256 Volume Encryption | **Approved by CAJCL leadership** (no data selling / no ads) | Operational attendee rows, chapter invoices, authentication HMACs, `audit_log` |
| **GitHub, Inc.** | Public (open-source) code repository, Static Frontend Hosting (Pages), CI/CD (Actions) | SOC 1/2/3, ISO 27001 | Static frontend only (zero attendee PII); no secrets in the repository | Static HTML/CSS/JS assets, public schedule/counts |
| **Google LLC** | Google Drive / Sheets / Apps Script (Contests, Photos, 2FA, Reliable Backups) | ISO 27001/27018, SOC 2/3 (Workspace infrastructure) | Confirm official `cajcl.org` Workspace & adult sign-off | Contest digital files, photo contest images, sponsor 2FA emails, restricted backup Sheets (NO medical/waiver scans) |

---

## 5. Technical & Organizational Safeguards (TOMs)

### Authentication, Access Control & Code Privacy
- **Open-Source Code, No Secrets in It:** The website's code is **public (open source)**; that is safe because no secret, password, or attendee information is ever in the repository (secrets live in Modal and GitHub Actions secrets). CAJCL confirmed on 3 December 2026 that the code stays public.
- **Zero Cleartext Credentials:** Login tokens are salted and hashed using `HMAC-SHA256(CODE_PEPPER, code)`. The pepper resides exclusively in Modal Secrets.
- **Emailed One-Time Code (2FA):** Sponsors and convention chairs enter a six-digit code emailed to their sign-in address after their login token, unless the browser was remembered in the last 14 days. A code lasts 10 minutes and 5 wrong tries; at most 10 codes per account per hour. A sponsor may give a different address on their FIRST sign-in only (the chairs are emailed to confirm it); after that the address is locked and only a Registration Chair can change it. Chairs can never change their own.
- **Strict Role-Based Access Control:**
  - **Convention Hosts / Board (`*`, `registration`, `academics`, `awards`):** Full operational access needed to run convention.
  - **Chapter Sponsors (`sponsor`):** Strictly isolated to their own school's students (`school_id`).
  - **Student Delegates (`delegate`):** Strictly isolated to their own record.
  - **Contest Judges (`judge`):** Double-blind `Entry N` only (no names or chapters).
  - **Public Visitors:** Schedule, map, informational pages, and aggregate counts only — zero student names or public awards lists.
- **Session Security:** Bearer tokens represent 256 bits of cryptographically secure pseudorandom entropy (`secrets.token_urlsafe(32)`), verified via SHA-256 hashing.
- **Brute-Force Rate Limiting:** Enforces 5 failed authentication attempts per code per hour, 10 failed attempts per IP per 15 minutes, and 30 wrong join codes per IP per 15 minutes.

### Network & Application Hardening
- **End-to-End Encryption:** Strict HTTPS enforcement across all endpoints with modern TLS 1.3 ciphers; AES-256 volume encryption at rest on Turso.
- **Security Headers:** Enforces `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, and strict `Content-Security-Policy`.
- **SQL Injection Prevention:** 100% of relational queries utilize prepared, parameterized statements loaded from isolated `.sql` definitions in `backend/queries/`.
- **Cross-Site Scripting (XSS) Mitigation:** Frontend avoids `innerHTML` manipulation; dynamic content is injected via safe DOM text node assignments (`document.createTextNode`) and HTML allowlist sanitization (`backend/lib/htmlclean.py`).
- **Immutable Transaction Logging:** Relational mutations enforce database-level checks requiring associated audit log generation (`audit_log`).

---

## 6. Written Data Retention, Reliable Backup, & Purge Policy

Pursuant to COPPA § 312.10, SOPIPA § 22584(d)(2), and CAJCL leadership guidelines:
- **Backups (`backend/lib/backup.py`):** a full copy of the database (gzipped SQL) goes every night to `Backups/` in the convention's Google Drive folder (and every 10 minutes during the convention if live grading is on). Backups older than **10 days** are moved to Drive's trash, which Google empties after 30 days, so a redacted person leaves every backup within about 40 days. The folder holds personal data and is never shared.
- **The deletion (`backend/lib/retention.py`, Settings → Retention), on May 12, 2027:** a President previews exactly what will go and types DELETE. Every name, email, phone number, sign-in email, login token, session, note, pasted roster, contest entry's work, photo and potluck sign-up is deleted; uploaded files are trashed; every log sentence is replaced by "REDACTED"; every older backup and every chapter's scanned-forms folder is trashed; an anonymous archive (person number, chapter, grade, Latin level, choices, placings, payments) is saved to `Archive/` in Drive; the site switches to "See you next year". It cannot run before the convention ends, and one reminder is emailed to state@uhsjcl.org and conventionpresident@cajcl.org a week before the date. Paper forms are outside the system: the Host School Sponsors return or destroy them.
- **No Public Awards Lists:** Post-convention awards and test scores are distributed privately to chapter sponsors (and on the authenticated portal), never posted as public lists with student names.

---

## 7. Written Information Security Program (WISP)

The Written Information Security Program required by Cal. Civ. Code § 1798.81.5 and COPPA § 312.8 is overseen by the **Host School Sponsors** (Mark Michalak, `MarkMichalak@iusd.org` / `state@uhsjcl.org`, and John Conant, `JohnConant@iusd.org`) in coordination with CAJCL State Leadership (Matthew Davis and Fred Muth), covering annual security reviews, access controls, vendor vetting, retention/deletion verification, and incident response.

---

## 8. Incident Response & Breach Notification Protocol (Cal. Civ. Code § 1798.82)

In accordance with California Civil Code § 1798.82:
1. **Phase 1: Containment (Within 1 Hour)** — Invalidate compromised login tokens or session tokens and rotate secrets (`CODE_PEPPER`, Turso tokens, Modal tokens, Apps Script keys, and GitHub tokens).
2. **Phase 2: Forensic Impact Assessment (Within 24 Hours)** — Audit immutable `audit_log` records to identify exact records viewed or exfiltrated.
3. **Phase 3: Remediation & Isolation** — Patch discovered vulnerability and deploy verified hotfix via automated CI/CD pipeline.
4. **Phase 4: Legal, Institutional, & California Attorney General Notification (Within 30 Days)** — If unencrypted personal identifying information is confirmed exfiltrated, CAJCL will notify affected school district sponsors and families in writing without unreasonable delay, not to exceed 30 days. Pursuant to **Cal. Civ. Code § 1798.82(f)**, if a single breach requires notifying **more than 500 California residents**, CAJCL will also electronically submit a single sample copy of the breach notification notice (excluding PII) to the **California Attorney General**.
