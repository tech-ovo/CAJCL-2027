# Printed documents and emails

Every PDF and email the site produces, written out once each, as they come
out for University High School with sample names, tokens, and amounts. To
change any wording, edit it here (or write a note under it) and send the file
back.

Where it lives: text marked *(Settings → Printed wording)* can also be changed
on the site without any code; the rest is in `backend/lib/printing.py`,
`backend/lib/drafts.py`, `backend/lib/twofactor.py`, and
`backend/lib/retention.py`. Website pages are not listed here: they are
easier to review on the site itself.

---

## 1. Join sheet (PDF)

One page, the same for every student. The sponsor prints copies.

> **JOIN UNIVERSITY HIGH SCHOOL**
> **Join code**
> **1YQV-6XHN**
>
> **How to register** *(Settings → Printed wording: `join_instructions`)*
>
> 1. Scan the square code, or go to **state.uhsjcl.org**, choose **Join**, and type the join code above.
> 2. Confirm that your forms are in, then enter your name. Students also give their grade and Latin level.
> 3. Write down the login token the site shows you, or take a screenshot. You need it to sign in again.
> 4. Fill in your activity sheet (adults: the adult registration sheet). Your sponsor approves it once it is finished.
>
> [square code] Scan to join
>
> **Forms first.** You get this code after giving your sponsor your signed forms: the CAJCL Waiver and the Medical Form for a student, the Medical Form for an adult.

If the sponsor has closed joining, a box above the instructions says:

> **Joining is closed.** This code will not admit anyone until the sponsor reopens it.

On screen only (not printed): *Print view. Every copy is the same. Give one to each person once their signed forms are in.*

---

## 2. Login token sheets (PDF)

One page per person. The heading of the box is the person's position, their
name, their login token, and their person number.

### Sponsor

> **SPONSOR**
> **Mark Michalak**
> SPO-DXK94-N0R6X   # 01001
>
> **What to do next** *(Settings → Printed wording: `packet_instructions_sponsor`)*
>
> Scan the square code with your phone camera, or go to **state.uhsjcl.org** and type the login token printed above. Each time you sign in on a new browser, we also email you a six-digit code.
>
> To register your chapter:
>
> 1. Collect each student's signed waiver and medical form, and each adult's medical form (yours too).
> 2. Then give that person the join sheet.
> 3. When someone has finished their sheet, check it and approve them on your roster.
> 4. Fill in your own adult registration sheet.
> 5. Scan each signed form into your chapter's Google Drive folder, linked on your roster.
> 6. Mail the signed forms and one check to the address on your invoice.
>
> [square code] Scan to sign in
>
> **Do not give this sheet to anyone else.** If you lose it, email state@uhsjcl.org for a new login token.

### Chaperone or other adult

> **CHAPERONE**
> **Nadia Ibarra**
> VOL-PXDQY-QGM41   # 01004
>
> **What to do next** *(Settings → Printed wording: `packet_instructions_adult`)*
>
> Scan the square code with your phone camera, or go to **state.uhsjcl.org** and type the login token printed above.
>
> Once you are signed in, fill in your adult registration sheet: your contact details, meal, and the jobs you can help with. You can change it until your sponsor approves it.
>
> Give your sponsor your signed **Medical Form**.
>
> [square code] Scan to sign in
>
> **Do not give this sheet to anyone else.** If you lose it, ask your sponsor for a new login token.

### Delegate

> **DELEGATE**
> **Priya Abara**
> DEL-6MCXQ-1B146   # 01031
>
> **Finish your registration** *(Settings → Printed wording: `packet_instructions`)*
>
> Scan the square code with your phone camera, or go to **state.uhsjcl.org** and type the login token printed above.
>
> Once you are signed in, fill in your activity sheet: your grade, Latin level, meal, and the events you want to enter. You can change it until your sponsor approves it.
>
> Give your sponsor two signed paper forms: the **CAJCL Waiver** and the **Medical Form**.
>
> No phone or computer? Your sponsor can fill in the sheet for you.
>
> [square code] Scan to sign in
>
> **Do not give this sheet to anyone else.** If you lose it, ask your sponsor for a new login token.

On screen only: *Print view. Each attendee's sheet prints on its own page.*

---

## 3. Chapter packet (PDF)

A cover page, then one login token sheet per person (section 2), then the
paper forms page.

### Cover

> March 12–13, 2027
> **72nd CAJCL State Convention**
> Chapter packet
>
> *aequam mementō rēbus in arduīs servāre mentem*
> Remember to keep a calm and steady mind in hard times.
> Horace, Odes II.3.1–2
>
> **Chapter: University High School**
> High school · Irvine — 29 delegates · 8 adults
>
> *(Settings → Printed wording: `packet_cover`)* One sheet per attendee. Each sheet has that person's login token: give it only to them, once their signed forms are in.

### Required paper forms *(Settings → Printed wording: `packet_paper_forms`)*

> These are signed on paper, not online. Sign them and give them to your sponsor by February 13, 2027.
>
> - **CAJCL Waiver**: every student, signed by a parent or guardian (or by the student if 18 or older). Print it from **state.uhsjcl.org/#/waiver**.
> - **Medical Form**: everyone attending (students, sponsors, and chaperones), signed by a parent or guardian for a student.

A packet with no students leaves out the waiver line. The date is the
"Activity sheets due" setting.

---

## 4. Invoice (PDF)

> **Invoice**
> **Chapter: University High School**   High school · Irvine   # 01
>
> | Item | Count | Each | Amount |
> |---|---|---|---|
> | Delegates | 29 | $140.00 | $4,060.00 |
> | Adults included at no charge (one per 10 delegates) | 3 | — | $0.00 |
> | Additional adults | 5 | $75.00 | $375.00 |
> | Discount, 75% (New school) | | | −$3,326.25 |
> | **Total due** | | | **$1,108.75** |
> | Received | | | $2,500.00 |
> | Balance | | | −$1,391.25 |
>
> **Payments received**
> December 2, 2026 · check 3418 · $2,500.00
>
> **Payment due:** February 13, 2027
> **Remit to:** University High School c/o Mark Michalak, University High School, 4771 Campus Drive, Irvine, CA 92612
>
> *(Settings → Printed wording: `invoice_terms`)* Make checks payable to **University High School**, with your chapter's name on the memo line.
>
> The amount changes if your roster changes. The invoice on the website is always current.

When someone withdrew after the chapter paid, a line under the table says:

> Includes 1 attendee who withdrew after the chapter paid. There are no refunds.

With no payments yet: *No payments recorded yet.*

A chapter that is not billed gets, instead of the table *(`invoice_exempt_note`)*:

> This chapter is not billed, so there is nothing to pay.

---

## 5. Event sign-in sheet (PDF, for proctors)

Printed from Entries for one test or activity.

> **ACADEMIC TESTING**
> **Mythology**
> 42 entered   Room _____________
>
> Tick each delegate as they arrive. Send anyone not on this list to the registration desk.
>
> | Here | Name | Chapter | Grade | Latin |
> |---|---|---|---|---|
> | ☐ | Priya Abara | University High School | 10 | HS-1 |
>
> Proctor ________________   Started _________   Collected _________

---

## 6. Welcome email to a new chapter's sponsors

Drafted when a Registration Chair creates the chapter, and sent by hand from
state@uhsjcl.org. *(Settings → Printed wording: `sponsor_welcome_email`)*

> **To:** mark.michalak@example.edu, diane.whitfield@example.edu
> **Subject:** University High School: your login token for the CAJCL State Convention
>
> Salvēte Mark Michalak and Diane Whitfield,
>
> University High School is now set up on the CAJCL State Convention website, state.uhsjcl.org.
>
> Login token for Mark Michalak: SPO-DXK94-N0R6X
>     Sign-in codes go to: mark.michalak@example.edu
>
> Login token for Diane Whitfield: SPO-4VTRS-X2AA2
>     Sign-in codes go to: diane.whitfield@example.edu
>
> To sign in, go to state.uhsjcl.org, choose Sign in, and type your login token. Then enter the six-digit code we email you from state@uhsjcl.org. If it does not arrive, check your spam folder and add state@uhsjcl.org to your contacts. You can change the address the first time you sign in.
>
> Scan each signed waiver and medical form into your chapter's folder: https://drive.google.com/drive/folders/… Mail the signed originals with your check.
>
> Your chapter's join code is 1YQV-6XHN, and the join sheet is attached. Give it to each student once their signed waiver and medical form are in, and to each chaperone or SCL member once their medical form is in. The waiver is at state.uhsjcl.org/#/waiver.
>
> When someone has finished their sheet, check it and approve them on your roster.
>
> Registration and payment are due February 13, 2027. The Convention Book has the full process.
>
> If anything here is wrong, reply to this email.
>
> Aurelian Shen and Yun Jen Yeh, Registration Chairs
> CAJCL State Convention

If the Drive folder could not be made yet, the folder link reads "(we will
send the link separately)"; if it could not be shared with someone, "(could not
be shared with name@example.com)" follows the link.

---

## 7. Payment received email

Drafted when a chair records a payment, and sent by hand.
*(Settings → Printed wording: `payment_received_email`)*

> **Subject:** University High School: your payment has arrived
>
> Salvēte Mark Michalak and Diane Whitfield,
>
> We received University High School's payment of $2,500.00 on December 2, 2026. Your balance is now −$1,391.25.
>
> You can see the invoice at any time on state.uhsjcl.org.
>
> Aurelian Shen and Yun Jen Yeh, Registration Chairs
> CAJCL State Convention

---

## 8. Sign-in code email (sent automatically)

To sponsors and convention chairs, each time they sign in on a new browser.

> **Subject:** 482913 is your CAJCL sign-in code
>
> Your CAJCL sign-in code is **482913**.
>
> It works for 10 minutes. If you did not just try to sign in, you can ignore this email; nobody can get in without this code.

---

## 9. Sign-in email change alert (sent automatically)

To state@uhsjcl.org, when a sponsor changes their sign-in email the first time
they sign in.

> **Subject:** Sponsor changed their sign-in email, please confirm: Mark Michalak, University High School
>
> Mark Michalak (University High School) changed their sign-in email the first time they signed in.
>
> Before: mark.michalak@example.edu
> After:  mmichalak@example.org
>
> They entered a code sent to the new address, so they can read mail there. Please confirm the change with them. If it is wrong, a Registration Chair can set the right address on the chapter's roster.

---

## 10. Deletion reminder (sent automatically, once)

To state@uhsjcl.org and conventionpresident@cajcl.org, a week before the
deletion date.

> **Subject:** Reminder: delete the convention's personal data by May 12, 2027
>
> The convention website's names, contact details, and uploads are due to be deleted on May 12, 2027.
>
> Sign in at https://state.uhsjcl.org/#/sign-in with the login token DEL-PRESI-DENTS (a code goes to this address) and open Settings -> Retention. It shows exactly what will be deleted, and needs the word DELETE typed to run.
>
> This is the only reminder.
