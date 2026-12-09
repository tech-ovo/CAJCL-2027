# Registration Chair Standard Operating Procedure (SOP)

**Platform:** `state.uhsjcl.org`  
**Target Event:** 72nd Annual CAJCL State Convention (March 12–13, 2027)  
**Audience:** Registration Chairs, Convention Presidents, Chapter Administrators  

---

## 1. System Overview & Authentication

The CAJCL Registration Platform operates entirely without conventional username/password pairs. Access control uses deterministic, cryptographically hashed login tokens.

### Credential Format
Every attendee is provisioned a unique 13-character identifier formatted as `PPP-XXXXX-XXXXX`:
- **`PPP` (Entity Prefix):** Identifies registrant classification.
  - `SPO`: Chapter Sponsor / Primary Teacher Contact
  - `VOL`: Adult Volunteer / Chaperone
  - `DEL`: Student Delegate (Grades 6–12)
- **`XXXXX-XXXXX`:** Nine Crockford Base32 characters plus a checksum symbol. Ambiguous characters (`I`, `L`, `O`, `Z`) are excluded.

### Access Protocols
1. **Desktop/Direct Entry:** Attendees input their login token at [state.uhsjcl.org](https://state.uhsjcl.org).
2. **Sponsor Two-Factor Authentication (One-Time Code):** To secure student data, chapter sponsors receive a one-time verification code each time they sign in alongside their `SPO-XXXXX-XXXXX` login token.
3. **Mobile / QR Scanning:** Attendee sheets feature a QR code that encodes the credential in the URL fragment (`#DEL-...`), ensuring credentials bypass intermediate web server logs.
4. **Session Persistence:** Authenticated sessions persist via client-side storage tokens (see `docs/SECURITY.md` for session lifespans).
5. **Credential Reissuance:** Raw codes are never stored in plaintext (stored exclusively as `HMAC-SHA256`). Lost codes cannot be recovered; they must be reissued, immediately invalidating former active sessions.

---

## 2. Navigation Architecture

Upon authentication, registration chairs have access to the administrative workspace:

| Navigation Item | Functional Scope |
| :--- | :--- |
| **Welcome** | Public portal view and live convention statistics. |
| **Registration** | Your own registration form. |
| **Overview** | Executive KPI summary (aggregate headcounts, completion rates, financial balances). |
| **Chapters** | Chapter directory, roster operations, payment logging, and credential management. |
| **Check-in** | Friday on-site registration desk workflow. |
| **Resources** | The convention's documents (Convention Book, Medical Form, Waiver, White Book, hotels) and practice links. |

Registration and Logistics Chairs also have a **Phone lookup** on Overview and Chapters: type a chapter, a person, or part of a number to find an adult's phone. Every lookup is logged.

---

## 3. Adding a Chapter (and its sponsors)

A chapter is added only after its sponsor has started Convention registration on
the **CAJCL Database** (https://n442.fmphost.com/fmi/webd#) and is confirmed in
good standing (questions about standing: Ms. Masoni, treasurer@cajcl.org). The
sign-in page tells sponsors to expect your email **within 24 hours** of that.

Go to **Chapters → Add a chapter** and copy from the database:

1. **Chapter name**, e.g. *University High School*.
2. **Level**: middle school or high school. A school sending both registers as
   two chapters.
3. **City**: only if another chapter has the same name. Otherwise leave it blank.
4. **Sponsors**: for each one, first and last name, **email** (required: their
   sign-in codes go there) and phone (optional, for emergencies). Use **Add a
   sponsor** for a second or third.

Press **Add the chapter**. The next screen is shown **once**:

- each sponsor's login token (`SPO-XXXXX-XXXXX`);
- the chapter's join code (`XXXX-XXXX`), with **Download the join sheet
  (PDF)** and **Print the join sheet**;
- a **drafted welcome email**, addressed to all the chapter's sponsors at once,
  with copy buttons for To, Subject and Body.

Send that email yourself from **state@uhsjcl.org**, with the join sheet PDF
attached. The site does not send it. Copy it before leaving the screen: login
tokens cannot be shown again (if lost, issue new ones from the roster).

Everything else (students, adults, meals, events, invoice) the sponsors do
themselves. Discounts and "not billed" are on **Chapters → Edit**, including a
**New school: 75% off** shortcut.

To add a sponsor later: open the chapter's **Roster → Add the sponsor**. You get
that sponsor's token and a draft addressed to them alone.

## 4. The Welcome Email

The wording is the `sponsor_welcome_email` document (**Settings → Printed
wording**); its title is the subject line. Placeholders the site fills in:
`{greeting}` (Salvē / Salvēte), `{sponsor_names}`, `{chapter}`, `{site}`,
`{tokens}` (one block per sponsor: login token and the address their codes go
to), `{join_code}`, `{payment_deadline}` and `{chair_name}`.

The only emails the site sends **by itself** are the six-digit sign-in codes and
the alert to state@uhsjcl.org when a sponsor changes their sign-in address the
first time they sign in. If you get that alert, check with the sponsor that the
new address is right; if it is wrong, set it with **Roster → Sign-in email**.

---

## 5. Registration Metrics & Status Criteria

The **Overview** dashboard aggregates live convention metrics:

| Metric | Business Logic & Criteria |
| :--- | :--- |
| **Chapters** | Total active chapters and count of chapters with populated rosters. |
| **Delegates** | Total active student registrations (Grades 6–12). |
| **Adults** | Total attending adult count, segmented by Sponsors and Chaperones. |
| **Forms Completed** | Count of fully validated attendees: <br>• **Delegate:** Online form submitted AND Sponsor attestation of physical waiver and medical forms confirmed.<br>• **Adult:** Online form submitted AND Sponsor attestation of physical medical form confirmed. |
| **Financial Balance** | Total billed fees minus verified cash/check receipts across all chapters. |

*Note: SCL members (adult type SCL, inside a chapter) are never billed and do not count against the one-free-adult-per-ten ratio.*

---

## 6. Financial Ledger & Reconciliation SOP

The platform maintains an immutable audit ledger for all accounting actions.

### Invoicing Principles
- **Dynamic Calculation:** Account balances recalculate instantaneously on roster mutations. Never rely on static printouts.
- **Strict No-Refund Policy & Substitutions:** 
  - If a delegate is cancelled **prior to payment entry**, their fee is dropped from the invoice.
  - If a delegate is cancelled **after payment entry**, their record converts to `cancelled_paid`. They are excluded from food counts, but retain their billable charge so accounting balances remain settled.
  - **Substitutions** may be made before **February 26, 2027**. Updated paper waivers/medical forms for substituted attendees may be mailed to University High School c/o Mark Michalak or brought to Friday check-in.
  - **New School Discount:** New schools may contact the Convention sponsors or presidents to receive **75% off** registration fees (logged as an approved chapter discount).

### Processing Payments
1. Navigate to **Chapters** and locate the target school row.
2. Select **Payment**.
3. Record the transaction amount (in integer cents), check/reference number, and remittance notes.
4. **Confirm Receipt to Sponsor:** After **Record payment**, the site shows a drafted "your payment has arrived" email (document `payment_received_email`). Send it from state@uhsjcl.org; the invoice on the website already shows the payment.
5. **Correcting Discrepancies:** Payment records are append-only and cannot be updated or deleted. To adjust an erroneous entry (e.g., entered $1,400 instead of $140), submit an offsetting negative entry (e.g., `-$1,260`) with explanatory audit remarks.

---

## 7. Chapter & Roster Management

From **Chapters → Roster**, administrators execute attendee-level interventions:

| Operation | Trigger & Standard Procedure |
| :--- | :--- |
| **Paste Roster** | Ingest new batch of attendees for a chapter. Supports additive uploads without overwriting existing entries. |
| **Add Person** | Provision a single delegate or adult. Generates and surfaces the login token once. |
| **Join Code** | Shown on every roster and under **Chapters → Join code**. Print the join sheet, close/reopen joining, or replace the code (old one stops working at once). |
| **Approve / Deny** | Students and adults (chaperones, SCL) who joined by code wait in the roster's *Waiting for approval* panel, marked **Preliminary**. The sponsor approves or denies; a chair can see them (and their separate count on Chapters and Overview) but must use **Edit** on the sponsor's row to decide as them. Denial removes all of the student's data. |
| **Edit** | Opens the site as that person, with editing on, for thirty minutes: their activity sheet or adult form, grade and Latin level included. You type your own login token once per sitting; both names show in a banner and the log. **Stop** in the banner returns to the roster. (A Registration Chair cannot do this for a board member; the button then edits the name only.) |
| **Mark forms** | Tick people, choose the form (waiver or medical) and what arrived (scan, or signed paper), then **Mark received**. The scan is what counts toward completion; sponsors see both read-only. |
| **Scans** | Every chapter's Google Drive folder, how many files are in it (empty ones first), and whom it is shared with. *Set up missing folders* / *Share again* fix sharing; *Copy sponsor emails* gives the addresses of chapters with no files. |
| **Team Athletics Entry** | Register chapter rosters for aggregate activities (Basketball, Volleyball, Fugepilam, Ultimate Frisbee). |
| **Reissue Login Token** | Regenerates login token on loss. Immediately invalidates former credential and active sessions. |
| **Reopen Form** | Bypasses deadline lock for an individual registrant, allowing post-deadline modifications. |
| **Waive Activity Sheet** | Applies exclusively to walk-on attendees registered at the Friday desk, removing completion blockers. |
| **Substitutes (Feb 13–26)** | After activity sheets are due, a sponsor removes the person being replaced first; that opens one place, and the new person is marked **Substitute**. Chairs are not limited (walk-ons at the desk). Nothing can be added by a sponsor after February 26. A substitute in an already-paid place is not charged again. |
| **Cancel Attendee** | Soft-deletes attendee from active headcounts while retaining billing audit integrity. Fully reversible. |

---

## 8. Incident Response & Troubleshooting Playbook

| Scenario / Symptom | Root Cause Analysis | Remediation Protocol |
| :--- | :--- | :--- |
| **Lost Credentials** | Attendee misplaced paper credential sheet. | Open chapter roster, locate individual, click **New Code**. Instruct sponsor to print replacement sheet immediately. Old code is voided. |
| **Authentication Rejection** | User receiving "Code Not Recognized". | 1. Confirm code has not been superseded by a newer reissuance.<br>2. Check for temporary rate limit (5 failed attempts within 60 minutes triggers lockout).<br>3. Verify input against Crockford Base32 characters (system auto-corrects `O` to `0`, but check character validates structure). |
| **Attendee Profile Correction** | Name misspelled or incorrect grade. | Click **Edit** on roster row. Login token remains unchanged; printout remains valid. |
| **Form Revisions Post-Deadline** | Delegate requires category/test adjustment after February 13 lock. | Click **Reopen Form**. Delegate edits directly. Click **Close Form** upon resolution (form lock re-engages). |
| **Payment Ledger Discrepancy** | Check amount entered incorrectly. | Post an offsetting adjustment transaction with sign inverted (`-` or `+`) and detailed ledger memo. |
| **Invoice Variance** | Chapter claims fee calculation is inaccurate. | 1. Compare against live web roster rather than historical PDF printouts.<br>2. Verify adult-to-delegate ratio (1 free adult per 10 delegates; 11th delegate unlocks 2nd free adult).<br>3. Check if manual discounts were properly logged. |
| **Server Latency / Cold Start** | Initial page load takes 5–10 seconds. | Backend operates on serverless infrastructure and suspends during idle periods. Normal wake cycle takes 3–5 seconds. If timeout exceeds 30 seconds, escalate to Technology Commissioners. |

---

## 9. Day-Of Arrival & Check-In Operations

On Friday, March 12, 2027, the check-in desk executes chapter arrivals via **Check-in**:

1. **Chapter Arrival Record:** Click the school row to open the operational drawer.
2. **Physical Paperwork Audit:** Verify receipt of physical ink-signed Student Waivers, Student Medical Forms, and Adult Medical Forms.
3. **Walk-On Registrations:**
   - Select **Add Delegate**. Enter name and grade.
   - Record generated badge/code.
   - System automatically marks `activity_sheet_waived` (testing schedules are finalized).
   - **Hard Constraint:** Physical medical and waiver documents remain mandatory; walk-ons cannot enter without signed forms.
4. **Mark Complete:** Click **Registration Complete** to log official arrival timestamp.

---

## 10. Governance & Security Guardrails

To protect minor privacy and institutional compliance:
- **Parental Consent Required Before Collection:** Students without a parent-signed CAJCL Waiver (which includes consent for online use of attendee data) cannot attend and must not be given a chapter Join Code.
- **No Direct Student Emails:** The system explicitly forbids collecting delegate email addresses. All communications route through sponsors.
- **Physical Document Segregation (Paper Only):** Medical forms and signed liability waivers reside **exclusively on paper**, mailed with the chapter's registration check (or brought at check-in for substitutions). Sponsors are **not** asked to scan or upload them to Google Drive, and no health records are ingested into the web database.
- **Role Isolation & Private Code:** Convention hosts can see everything; sponsors can only see their own students; logged-in students can only see themselves; the public sees only schedule/map/aggregate counts. Public links must not be shared widely on social media. The website's code is public (open source) and holds no secrets or attendee data.
- **Reliable Backup:** All critical registration data and schedules must be backed up/synced to a reliable secondary store (e.g., restricted Google Sheet) in case of a tool outage.