# Every piece of text a user reads

Generated 3 December 2026 from the code and the database defaults. Each row
is one sentence or phrase of three words or more. Fill in **Your version**
where you want a change and leave it blank to keep the text; send the file
back and the edits get applied. `{…}` marks a value filled in by the site
(a name, a number). Text in the database (part B) can also be changed on
the site without any code: **Settings → Printed wording** and
**Settings → Values**.

Order: **A. Printed documents and emails** (most important), **B. Stored
wording (database defaults)**, **C. Website pages**. Server error messages
("Give the chapter a name." etc.) are not listed; ask if you want them too.

## A. Printed documents and emails

### `backend/lib/printing.py`

| Line | Current text | Your version |
|---|---|---|
| 267 | California Junior Classical League State Convention &middot; | |
| 371 | Print view. Use your browser’s print command, or download the PDF. Each attendee’s sheet starts on its own page. | |
| 395 | {…} {…} CAJCL State Convention Chapter packet {…} Chapter {…} {…} {…} delegates · {…} adults {…} | |
| 398 | CAJCL State Convention Chapter packet | |
| 498 | {…} Scan to sign in | |
| 503 | {…} · {…} {…} {…} {…} # {…} {…} {…} {…} This sheet is your key. Anyone holding it can sign in as {…}. Keep it somewhere safe, and do not photograph it or post it. If it is lost, ask {…} for a new login token — the old one stops working straight away. | |
| 518 | Finish your registration | |
| 522 | This sheet is your key. Anyone holding it can sign in as | |
| 529 | for a new login token — the old one stops working straight away. | |
| 529 | a convention chair | |
| 549 | CAJCL Waiver — every student. Signed by a parent or guardian. | |
| 552 | Medical Form — everyone attending: students (signed by a parent or guardian), sponsors and chaperones. | |
| 556 | These two forms are | |
| 556 | This form is | |
| 557 | These forms are | |
| 557 | These three forms are | |
| 559 | {…} Required paper forms {…} not completed online. Print them, sign them by hand, and return them to your sponsor. {…} Your sponsor collects {…}, marks {…} received in the roster, and mails the paper with the chapter’s check. Nothing is scanned or uploaded. Legibility and signatures are checked at Friday check-in, so write clearly and do not leave a field blank. | |
| 561 | Required paper forms | |
| 564 | not completed online. Print them, sign them by hand, and return them to your sponsor. | |
| 566 | Your sponsor collects | |
| 568 | received in the roster, and mails the paper with the chapter’s check. Nothing is scanned or uploaded. Legibility and signatures are checked at Friday check-in, so write clearly and do not leave a field blank. | |
| 599 | Joining is closed. This code will not admit anyone until the sponsor reopens it. | |
| 603 | {…} · {…} JOIN {…} Join code {…} {…} How to register {…} {…} Scan to join Paper forms first. Your sponsor gives out this code only after your signed paper forms are turned in: the CAJCL Waiver and the Medical Form for a student, the Medical Form for an adult. They are never completed online. | |
| 622 | Scan to join Paper forms first. Your sponsor gives out this code only after your signed paper forms are turned in: the CAJCL Waiver and the Medical Form for a student, the Medical Form for an adult. They are never completed online. | |
| 637 | Print view. Every copy is the same. Give one to a student only after their signed waiver and medical form are in your hands. | |
| 688 | Adults included at no charge | |
| 691 | one per {…} delegates | |
| 742 | {…} {…} {…} {…} entered Room _____________ Tick each delegate as they arrive. A name not on this list is not entered — send them to the registration desk rather than turning them away, because a sponsor may have added them today. Here Name Chapter Grade Latin {…} Proctor ________________________________ Started _________ Collected _________ | |
| 750 | entered Room _____________ Tick each delegate as they arrive. A name not on this list is not entered — send them to the registration desk rather than turning them away, because a sponsor may have added them today. Here Name Chapter Grade Latin | |
| 771 | Print view. Use your browser’s print command. | |
| 773 | {…} - sign-in sheet | |
| 781 | {…} Invoice Chapter {…} Nothing due # {…} {…} | |
| 830 | No payments recorded yet. | |
| 836 | Includes {…} attendee{…} who withdrew after payment was received. There are no refunds, so they remain on this invoice. | |
| 840 | {…} Invoice Chapter {…} {…} # {…} Item Count Each Amount {…} Total due {…} Received {…} Balance {…} {…} Payments received Date Method Amount {…} Payment due {…} Remit to {…} {…} {…} | |
| 867 | Payments received Date Method Amount | |

### `backend/lib/drafts.py`

| Line | Current text | Your version |
|---|---|---|
| 69 | Login token for {…}: {…} Sign-in codes go to: {…} | |
| 70 | (no address yet) | |

### `backend/lib/twofactor.py`

| Line | Current text | Your version |
|---|---|---|
| 121 | {…} is your CAJCL sign-in code | |
| 123 | minutes. If you did not just try to sign in, you can ignore this email; nobody can get in without this code. | |
| 127 | It works for | |
| 128 | minutes. If you did not just try to sign in, you can ignore this email; nobody can get in without this code. | |
| 167 | Your account has no email address for sign-in codes. Ask the Registration Chairs at state@uhsjcl.org to add one. | |
| 171 | Too many sign-in codes have been sent to this account. Wait an hour and try again. | |
| 186 | {…} {…} entered their login token | |
| 187 | and was emailed a sign-in code. | |
| 188 | and was asked for an email address. | |
| 199 | Sign in again with your login token. | |
| 202 | Sign in again with your login token. | |
| 204 | That code has expired. Sign in again with your login token to get a new one. | |
| 207 | Too many wrong codes. Sign in again with your login token to get a new one. | |
| 221 | Enter an email address first. | |
| 223 | That is as many codes as we can send for now. Wait an hour and sign in again. | |
| 226 | Wait half a minute before asking for another code. | |
| 235 | A sign-in code was sent again. | |
| 251 | This account's email address cannot be changed here. Write to state@uhsjcl.org. | |
| 254 | Enter a whole email address, like name@school.org. | |
| 256 | That is as many addresses as you can try for now. Write to state@uhsjcl.org for help. | |
| 259 | That is as many codes as we can send for now. Wait an hour and sign in again. | |
| 270 | {…} {…} asked for their sign-in code at a different email address. | |
| 296 | Enter an email address first. | |
| 303 | Someone entered a wrong sign-in code. | |
| 308 | Too many wrong codes. Sign in again with your login token to get a new one. | |
| 310 | That code is not right. Use the newest email if you asked for more than one. | |
| 317 | Sign in again with your login token. | |
| 321 | That registration was cancelled. | |
| 323 | That chapter is no longer registered. | |
| 328 | Your sign-in email was changed. Sign in again with your login token. | |
| 342 | with an emailed code | |
| 345 | changed their sign-in email on first sign-in; the chairs were asked to confirm it. | |
| 362 | [mail] could not send {…}: {…} | |
| 370 | {…} ({…}) changed their sign-in email the first time they signed in. Before: {…} After: {…} They entered a code sent to the new address, so they can read mail there. Please confirm the change with them. If it is wrong, a Registration Chair can set the right address on the chapter's roster. | |
| 372 | They entered a code sent to the new address, so they can read mail there. Please confirm the change with them. If it is wrong, a Registration Chair can set the right address on the chapter's roster. | |
| 377 | Sponsor changed their sign-in email, please confirm: {…}, {…} | |
| 393 | Enter a whole email address, like name@school.org. | |
| 402 | A student can have a sign-in email only as a convention chair. | |
| 404 | Only sponsors and convention chairs have a sign-in email. | |

### `backend/lib/mail.py`

| Line | Current text | Your version |
|---|---|---|
| 34 | state@uhsjcl.org | |
| 82 | The mail service did not answer ({…}). | |
| 84 | The mail service refused: {…} | |
| 97 | %Y-%m-%dT%H:%M:%SZ | |
| 127 | Email is not configured on the server. | |

### `frontend/landing.template.html`

| Line | Current text | Your version |
|---|---|---|
| 34 | Questions? Write to | |

## B. Stored wording (database defaults)

Set in `backend/migrations/002_defaults.sql`; editable later on the site.

### Printed wording and email templates (`documents`)

Each row is one paragraph. The *title* is the heading (or the email subject).

| Key | Part | Current text | Your version |
|---|---|---|---|
| `packet_instructions` | title | How to finish your registration | |
| `packet_instructions` | ¶1 | Your login token is printed above. Scan the square code with your phone camera, or type the token into **state.uhsjcl.org**. | |
| `packet_instructions` | ¶2 | **Keep this sheet.** Anyone holding it can sign in as you. If you lose it, ask your sponsor for a new login token — the old one stops working immediately. | |
| `packet_instructions` | ¶3 | Once you are signed in, complete your Student Activity Sheet. It asks for your grade, your Latin level, your meal preference, and the events you would like to enter. None of your event choices are binding; they let the Academics, Activities, and Athletics chairs plan. | |
| `packet_instructions` | ¶4 | Two forms are **not** online and must be signed on paper by you and a parent or guardian: the **CAJCL Waiver** and the **Medical Form**. Your sponsor needs both. | |
| `packet_instructions` | ¶5 | If you have no access to a phone or computer at all, your sponsor can print a paper copy of this form and type your answers in for you. Please avoid this if you can: it is slow, and mistakes are harder to catch. | |
| `packet_cover` | title | Sponsor packet cover | |
| `packet_cover` | ¶1 | This packet contains one sheet per attendee. Each sheet carries that person's login token, so hand each sheet only to the person named on it. | |
| `packet_cover` | ¶2 | To finish your chapter's registration: | |
| `packet_cover` | ¶3 | 1. Collect each student's signed waiver and medical form, and each adult's medical form. 2. Give each attendee their sheet once their forms are in. 3. Mark each form received in your roster on the site. 4. Mail the paper forms and your check to the address on the invoice. | |
| `packet_paper_forms` | title | Required paper forms | |
| `packet_paper_forms` | ¶1 | These two forms are **not** completed online. Print them, sign them by hand, and return them to your sponsor. | |
| `packet_paper_forms` | ¶2 | - **CAJCL Waiver** — every student. Signed by a parent or guardian. - **Medical Form** — everyone attending: students (signed by a parent or guardian), sponsors and chaperones. | |
| `packet_paper_forms` | ¶3 | Your sponsor collects them, marks them received in the roster, and mails the paper with the chapter's check. They are never scanned or uploaded. | |
| `packet_paper_forms` | ¶4 | Legibility and signatures are checked at Friday check-in, so write clearly and do not leave a field blank. | |
| `invoice_terms` | title | Invoice terms | |
| `invoice_terms` | ¶1 | Please make checks payable to **University High School**. Write your chapter name on the memo line so we can match the payment to your invoice. | |
| `invoice_terms` | ¶2 | If your delegate or adult count changes before the deadline, the amount due changes with it — sign in to the site for the current figure rather than working from a printed copy. | |
| `invoice_exempt_note` | title | Invoice note for non-billed chapters | |
| `invoice_exempt_note` | ¶1 | This chapter is not billed for the state convention, so there is nothing to pay and no check to send. Your registration is complete once your attendees have finished their forms and returned their paper waivers and medical forms. | |
| `packet_instructions_adult` | title | Packet instructions for adults | |
| `packet_instructions_adult` | ¶1 | Your login token is printed above. Scan the square code with your phone camera, or type the token into **state.uhsjcl.org**. | |
| `packet_instructions_adult` | ¶2 | **Keep this sheet.** Anyone holding it can sign in as you. If you lose it, ask your chapter's sponsor for a new login token — the old one stops working immediately. | |
| `packet_instructions_adult` | ¶3 | Once you are signed in, complete your **Adult Registration Form**. It asks for your contact details, your meal preference, how much Latin you know, and which jobs you are willing to help with over the weekend. Nothing there commits you to a role; it tells the chairs who they can ask. | |
| `packet_instructions_adult` | ¶4 | One form is **not** online and must be signed on paper: the **Medical Form**. Sign it by hand and give it to your chapter's sponsor. | |
| `packet_instructions_sponsor` | title | Packet instructions for sponsors | |
| `packet_instructions_sponsor` | ¶1 | Your login token is printed above. Scan the square code with your phone camera, or type the token into **state.uhsjcl.org**. On a new browser we also email a six-digit code to your address on file. | |
| `packet_instructions_sponsor` | ¶2 | **Keep this sheet.** Anyone holding it can sign in as you, and your account can see and change your whole chapter. If you lose it, ask a convention chair for a new login token — the old one stops working immediately. | |
| `packet_instructions_sponsor` | ¶3 | Signing in gives you your chapter's roster, your invoice, and your chapter's join code. To finish your chapter's registration: | |
| `packet_instructions_sponsor` | ¶4 | 1. Collect each student's signed waiver and medical form. 2. Only then give that student the join sheet (or their own sheet), and approve them on your roster once they have joined. 3. Complete your own **Adult Registration Form**, the same as any other adult. 4. Tick off each paper form in your roster as it arrives. 5. Mail the paper forms and your chapter's check to the address on the invoice. | |
| `packet_instructions_sponsor` | ¶5 | The **Medical Form** applies to you as well as to your chaperones. | |
| `welcome_body` | title | Welcome page body | |
| `welcome_body` | ¶1 | The California Junior Classical League gathers each spring for two days of Certamen, competition, and ceremony. The 72nd State Convention will be held at University High School in Irvine. | |
| `welcome_body` | ¶2 | Registration runs through your chapter's sponsor. If you are a delegate, your sponsor will give you your chapter's join code once your signed waiver and medical form are turned in. | |
| `activity_sheet_intro` | title | Activity sheet introduction | |
| `activity_sheet_intro` | ¶1 | Choose the events you would like to enter. **None of these choices are binding** — they exist so the Academics, Activities, and Athletics chairs know how many students to prepare materials for. You can change your answers until the deadline. | |
| `adult_sheet_intro` | title | Adult sheet introduction | |
| `adult_sheet_intro` | ¶1 | Tell us which events you are willing to help run. There are no time blocks to choose — chairs build the schedule around who is available, and the notes field below is where to explain anything they should know. | |
| `join_instructions` | title | How to join your chapter | |
| `join_instructions` | ¶1 | 1. Go to **state.uhsjcl.org** and choose **Join your chapter**, or scan the square code. | |
| `join_instructions` | ¶2 | 2. Type the **join code** above and choose student or adult. Students give their name, grade and Latin level; chaperones and SCL members give their name. | |
| `join_instructions` | ¶3 | 3. The site shows you your **login token** once. Write it down or take a screenshot: it is the only way back in, and your sponsor can issue a new one if you lose it. | |
| `join_instructions` | ¶4 | 4. Finish your Student Activity Sheet (adults: the Adult Registration Form). You do not have to wait for your sponsor to approve you; until they do, your registration is marked **preliminary** and does not count toward your chapter's total. | |
| `sponsor_welcome_email` | title | {chapter}: your login token for the CAJCL State Convention | |
| `sponsor_welcome_email` | ¶1 | {greeting} {sponsor_names}, | |
| `sponsor_welcome_email` | ¶2 | {chapter} is now set up on the CAJCL State Convention website, {site}. | |
| `sponsor_welcome_email` | ¶3 | {tokens} | |
| `sponsor_welcome_email` | ¶4 | To sign in, go to {site}, choose Sign in, and type your login token. We then email a six-digit code to the address above, from state@uhsjcl.org. Please add state@uhsjcl.org to your contacts (or ask your school to allow it) so the code is not filtered out. If it never arrives, you can change the address the first time you sign in. | |
| `sponsor_welcome_email` | ¶5 | Your chapter's join code is {join_code}, and the join sheet is attached. Give it to a student only after their signed waiver and medical form are turned in. Chaperones and SCL members use the same code. | |
| `sponsor_welcome_email` | ¶6 | Registration and payment are due {payment_deadline}. The Convention Book has the full process. | |
| `sponsor_welcome_email` | ¶7 | If anything here is wrong, reply to this email. | |
| `sponsor_welcome_email` | ¶8 | {chair_name} Registration Chairs, CAJCL State Convention | |
| `payment_received_email` | title | {chapter}: your payment has arrived | |
| `payment_received_email` | ¶1 | {greeting} {sponsor_names}, | |
| `payment_received_email` | ¶2 | We received {chapter}'s payment of {amount} on {received_on}. Your balance is now {balance}. | |
| `payment_received_email` | ¶3 | You can see the invoice at any time on {site}. | |
| `payment_received_email` | ¶4 | {chair_name} Registration Chairs, CAJCL State Convention | |
| `landing_coming_soon` | title | 72nd CAJCL State Convention | |
| `landing_coming_soon` | ¶1 | University High School, Irvine · March 12–13, 2027 | |
| `landing_coming_soon` | ¶2 | *aequam mementō rēbus in arduīs servāre mentem* | |
| `landing_coming_soon` | ¶3 | Registration on this website opens in December. Sponsors can start now: begin Convention registration on the CAJCL database, and a Registration Chair will email your login token. | |
| `landing_coming_soon` | ¶4 | [Convention Book](https://docs.google.com/document/d/1q5xBGyAozf3JtL6N8blXZFfsGHOnn_J1VQzP8TvCXeY/edit?usp=sharing) [CAJCL database](https://n442.fmphost.com/fmi/webd#) [White Book](https://www.cajcl.org/uploads/1/0/2/9/102953942/white_book_2026_updated.pdf) | |
| `landing_next_year` | title | Grātiās vōbīs agimus | |
| `landing_next_year` | ¶1 | The 72nd CAJCL State Convention was held at University High School, Irvine, on March 12–13, 2027. Thank you to every delegate, sponsor and chaperone who came. | |
| `landing_next_year` | ¶2 | See you next year. | |
| `landing_next_year` | ¶3 | [cajcl.org](https://www.cajcl.org) | |

### Settings labels and values (`settings`)

| Key | Label | Value | Your version |
|---|---|---|---|
| `convention.venue_name` | Host school | University High School | |
| `convention.hosts` | Hosts | is hosted by University and Woodbridge High School | |
| `convention.venue_address` | Venue address | 4771 Campus Drive, Irvine, CA 92612 | |
| `convention.theme_latin` | Theme (Latin) | aequam mementō rēbus in arduīs servāre mentem | |
| `convention.theme_english` | Theme (translation) | Remember to keep a calm and steady mind in hard times. | |
| `convention.theme_citation` | Theme (citation) | Horace, Odes II.3.1–2 | |
| `convention.contact_email` | Contact address | state@uhsjcl.org | |
| `deadline.contests` | Pre-convention contests due | 2027-02-14T07:59:59Z | |
| `fee.delegate_cents` | Fee per delegate | 14000 | |
| `fee.extra_adult_cents` | Fee per chargeable adult | 7500 | |
| `fee.adult_ratio` | Delegates per free adult | 10 | |
| `invoice.remit_to` | Remit to | University High School c/o Mark Michalak | |
| `invoice.remit_address` | Remit address | University High School, 4771 Campus Drive, Irvine, CA 92612 | |
| `ops.warm_until` | Keep containers warm until |  | |
| `ops.autoexport_enabled` | Automatic export enabled | 0 | |
| `ops.autoexport_until` | Automatic export shuts off |  | |
| `ops.autoexport_interval_minutes` | Automatic export interval | 10 | |
| `ops.demo_mode` | Demonstration data marker | 0 | |
| `drive.contests_root` | Drive folder ID for contest entries | 1Oh8odNUmX_yCxCjIl1zwuHIdqx8VWof1 | |
| `auth.two_factor` | Email sign-in codes to sponsors and chairs | 1 | |
| `site.mode` | What the public sees | coming_soon | |

### `catalog_categories`

| Row | Current text | Your version |
|---|---|---|
| Academic Testing ¶1 | Choose between one and three tests. Which tests you may take depends on your Latin level. | |
| Graphic Arts ¶1 | Entries are brought to convention. Some categories have sub-categories. | |
| Olympika ¶1 | Chess and Track are entered by individual delegates. Kickball, Fugepilam, and Ultimate Frisbee are chapter teams, entered by your sponsor or chapter leader. | |
| Pre-Convention Contests ¶1 | Submitted online before convention, from the Contests page. | |
| Volunteer Roles ¶1 | Please sign up for at least two. There are no time blocks — tell us which events you are willing to run. | |

### `contests`

| Row | Current text | Your version |
|---|---|---|
| modern_myth ¶1 | Enter **one** modern myth, in prose or poetry, written since the last state convention. Divisions: middle school, high school grades 9–10, and grades 11–12. | |
| modern_myth ¶2 | **Length: 500 to 1,200 words**, counting articles and prepositions. A myth outside that range loses 3 points for every 100 words it is over or under. | |
| modern_myth ¶3 | Choose one topic: | |
| modern_myth ¶4 | - An original myth explaining something in nature or modern culture. Use Greek **or** Roman mythological characters, not both; new characters with classical names are allowed. - A classical myth in a modern setting, recognizable from its plot rather than its character names. Name the original myth in a postscript. - A new myth using classical figures, with minor new characters — a new Hercules story, for example. | |
| modern_myth ¶5 | Do not contradict existing myths. New characters and adventures are fine; changing basic, traditional mythology is not. | |
| modern_myth ¶6 | Do not put your name or your chapter in the file. Judges read entries without knowing whose they are. | |
| poetry ¶1 | Enter **one** original poem in English, in any meter or verse, on the convention theme. Divisions: middle school, high school grades 9–10, and grades 11–12. | |
| poetry ¶2 | Do not put your name or your chapter in the file. Judges read entries without knowing whose they are. | |
| slogan_english ¶1 | A slogan that publicizes Latin or JCL, short enough for a bumper sticker or a button. Divisions: middle school, high school grades 9–10, and grades 11–12. | |
| slogan_english ¶2 | You may enter two slogans in all: one in English and one in Latin. Once submitted, a slogan becomes the property of CAJCL and may be used for publicity. | |
| slogan_latin ¶1 | A Latin slogan that publicizes Latin or JCL, short enough for a bumper sticker or a button. **Include an English translation.** Divisions: middle school, high school grades 9–10, and grades 11–12. | |
| slogan_latin ¶2 | You may enter two slogans in all: one in English and one in Latin. Once submitted, a slogan becomes the property of CAJCL and may be used for publicity. | |
| digital_art ¶1 | Create an entirely digital piece of art on a classical theme, **or** design a digital poster to promote JCL and the Classics. | |
| digital_art ¶2 | Judged by Latin level, in seven divisions: MS-I, MS-II, MS-III, HS-I, HS-II, HS-III and HS-Advanced. | |
| digital_art ¶3 | - The concept and the execution must be your own. This is **not** a graphic design contest: work assembled in Canva is likely to be disqualified for using material that is not your creation. - Any size and any medium, but submit it as a single JPG, TIFF, PDF, GIF or PNG file. Horizontal or vertical is fine. - Use the highest resolution you can: at least 300 dpi, and 600 dpi or more is better. - By entering you confirm that the work is entirely your own and infringes nobody's rights. CAJCL may contact you about using a promotional poster in the future. - You must attend convention to win. | |
| publicity ¶1 | Every chapter in good standing may enter, in a middle school or high school division. **Nobody needs to attend convention to win.** | |
| publicity ¶2 | Everything must be essentially about the JCL, Latin, Greek or classical studies, written or started by your club, and published or available to the public between the close of the last convention and the deadline. | |
| publicity ¶3 | Submit **one portfolio**: a shared Google document holding your best entry for each category, in the order listed, each clearly labelled. Every item needs a picture or a working link and up to 150 words saying why it was the best in the state — how many people saw it, how many were made, how it was received. | |
| publicity ¶4 | - **Media** — newspapers, radio, TV, websites, podcasts, and outside social media accounts sharing your posts. Not school media. - **School-Affiliated Media** — school or district media, but not your chapter's own accounts. - **School-Affiliated Posters/Displays outside of school** - **Posters/Displays at school** - **Miscellaneous** — parade floats, answering-machine messages, flyers, decorated pumpkins, bookmarks. - **Best Club Swag** — clothing, key chains, bumper stickers, made or ordered by your club. Nothing bought from others at State or Nationals. - **Best Recruitment Presentation** — on or off campus, recruiting students or promoting Latin, Greek or JCL. - **Best Overall Portfolio** — three places. | |
| publicity ¶5 | Portfolios submitted after the deadline are not judged. Falsifying an entry makes the school ineligible for the whole contest that year. | |

### `roles`

| Row | Current text | Your version |
|---|---|---|
| admin ¶1 | Administrator Everything: announcements, audit log, exports, roles, impersonation, Drive links. | |
| registration_chair ¶1 | Registration Chair Rosters, schools, payments, check-in. | |
| academics_chair ¶1 | Academics Chair Tests and activity registration, contests, grading, Certamen. | |
| awards_chair ¶1 | Awards Chair Score entry, test printing, tabulation. | |
| sponsor ¶1 | Sponsor Manages one chapter's roster, packet, and invoice. | |
| delegate ¶1 | Delegate Completes their own activity sheet. | |
| chapter_leader ¶1 | Chapter Leader A delegate a sponsor has promoted to manage chapter team entries. | |
| contest_judge ¶1 | Contest Judge Scores pre-convention contest entries. Sees the entries, never the names or chapters behind them. | |
| activities_chair ¶1 | Activities Chair Runs the at-convention photo contest and the activities potluck: the categories, the activities, every photo, and who is helping. | |
| athletics_director ¶1 | Athletics Director Runs Olympika: its events, every sign-up, the heats and brackets, and when each is played. | |
| logistics_chair ¶1 | Logistics Chair Keeps the master convention schedule: what happens, where, and when. | |

## C. Website pages

### `frontend/public/index.html` (shell, footer)

| Line | Current text | Your version |
|---|---|---|
| 23 | You can read this page, but signing in and every form need JavaScript. | |
| 24 | Turn it on for this site, or open it in a different browser. | |
| 56 | 72nd State Convention · University High School, Irvine | |
| 119 | aequam mementō rēbus in arduīs servāre mentem | |
| 122 | Remember to keep an even mind in adversity | |
| 125 | Horace, Odes II.3.1–2 | |
| 139 | is hosted by University and Woodbridge High School | |
| 142 | The California Junior Classical League gathers each spring for two days of Certamen, competition, and ceremony. The 72nd State Convention will be held at University High School in Irvine. | |
| 153 | High school chapters | |
| 163 | Middle school chapters | |
| 203 | California Junior Classical League · | |
| 204 | state@uhsjcl.org | |

### `frontend/public/js/api.js`

| Line | Current text | Your version |
|---|---|---|
| 104 | Something went wrong ({…}). | |
| 113 | The server did not answer. Check your connection and try again. | |
| 117 | Could not reach the server. Check your connection and try again. | |
| 137 | Could not load that page ({…}). | |
| 155 | Could not build those sheets ({…}). | |
| 175 | Something went wrong ({…}). | |
| 208 | Could not reach the server. Check your connection and try again. | |
| 212 | Could not load that file ({…}). | |
| 258 | Waking up the server… | |
| 264 | waking waking--late | |
| 268 | This is taking longer than usual. Still trying… | |
| 274 | waking waking--failed | |
| 277 | The server is not responding | |
| 279 | Nothing you did caused this and nothing you entered has been lost. Wait a minute and try again. If it keeps happening, ask your sponsor, or write to | |
| 280 | Wait a minute and try again. If it keeps happening, ask your sponsor, | |
| 282 | mailto:state@uhsjcl.org | |

### `frontend/public/js/draft.js`

| Line | Current text | Your version |
|---|---|---|
| 17 | Select the text and copy it by hand. | |
| 42 | Send it from state@uhsjcl.org. Nothing has been emailed yet. | |

### `frontend/public/js/main.js`

| Line | Current text | Your version |
|---|---|---|
| 236 | The {…} California Junior Classical League State Convention | |
| 423 | Signing you in | |
| 426 | waking waking--failed | |
| 427 | That code did not scan cleanly | |
| 428 | Try scanning again, or type the code from your sheet. | |
| 442 | waking waking--failed | |
| 443 | That code did not work | |
| 445 | Type your code instead | |
| 485 | Switch to dark mode | |
| 485 | Switch to light mode | |
| 684 | You have unsaved answers. Sign out and lose them? | |
| 685 | Sign out and lose them? | |
| 739 | banner banner--demo | |
| 741 | Every chapter, delegate, and parent on this site is invented. No real student appears anywhere. | |
| 742 | invented. No real student appears anywhere. | |
| 749 | banner banner--info | |
| 752 | Your sponsor has not approved your registration yet. You can fill in your forms now; you will be counted in your chapter's total once they do. | |
| 753 | your forms now; you will be counted in your chapter's total once | |
| 759 | banner banner--impersonating on-dark | |
| 760 | Viewing as another person | |
| 762 | {…} is viewing the site as {…} {…}{…} | |
| 764 | and can make changes. | |
| 801 | You do not have access to that page | |
| 802 | You are signed in — this page just needs a permission your account does not carry ({…}). | |
| 803 | account does not carry ({…}). | |
| 805 | mailto:state@uhsjcl.org | |
| 806 | and say which page you were trying to open. A convention president can grant it, and you will not need a new code. | |
| 807 | grant it, and you will not need a new code. | |
| 810 | Go to your own page | |
| 811 | Back to the welcome page | |
| 817 | waking waking--failed | |
| 818 | This page could not load | |
| 820 | Something went wrong. Nothing you entered has been lost. | |
| 823 | Back to the welcome page | |

### `frontend/public/js/pages/academics.js`

| Line | Current text | Your version |
|---|---|---|
| 68 | Open a row to see which chapters, and who. | |
| 77 | totals__row totals__row--final | |
| 94 | No test or activity has a name like that. | |
| 148 | Counts exclude cancelled delegates. | |
| 166 | input[type="search"] | |
| 210 | Test number for {…} | |
| 270 | open to any Latin level | |
| 273 | Print the sign-in sheet | |
| 298 | Delegates entered in {…} | |
| 300 | An item nobody enters needs no room — and one nobody can find may be gated to the wrong Latin level. | |
| 301 | may be gated to the wrong Latin level. | |

### `frontend/public/js/pages/account.js`

| Line | Current text | Your version |
|---|---|---|
| 32 | Joined by mistake? | |
| 33 | Until your sponsor approves you, you can delete this account, for example to join again as a student instead of an adult. Everything you entered is removed. | |
| 34 | account, for example to join again as a student instead of an | |
| 35 | adult. Everything you entered is removed. | |
| 41 | Delete your account? | |
| 42 | Your login token stops working and everything you entered is removed. You can join again with the join code. | |
| 43 | entered is removed. You can join again with the join code. | |
| 61 | Where you are signed in | |
| 63 | One row per device. If you see something you do not recognise, or you used a shared computer, sign that device out. | |
| 64 | you used a shared computer, sign that device out. | |
| 79 | Your active sessions | |
| 80 | No other devices | |
| 81 | This is the only device signed in to your account. | |
| 94 | Your name and chapter are set by your sponsor. If either is wrong, ask them to correct it — you cannot change them here. | |
| 95 | ask them to correct it — you cannot change them here. | |

### `frontend/public/js/pages/activity.js`

| Line | Current text | Your version |
|---|---|---|
| 32 | No meal — I am bringing my own | |
| 88 | unsaved changes to your activity sheet | |
| 127 | Latin level not set | |
| 132 | waking waking--failed | |
| 133 | Forms are closed | |
| 134 | The deadline has passed. If something needs to change, ask your sponsor — they can ask a chair to reopen your form. | |
| 135 | your sponsor — they can ask a chair to reopen your form. | |
| 140 | Your activity sheet is saved | |
| 142 | You can come back and change it any time before the deadline. | |
| 149 | Choose the events you would like to enter. **None of these choices are binding** — they exist so the Academics, Activities, and Athletics chairs know how many students to prepare for. **Save whenever you like.** This is not a one-time submission: save what you have decided so far and come back as often as you want before the deadline. | |
| 150 | are binding** — they exist so the Academics, Activities, and Athletics | |
| 151 | chairs know how many students to prepare for. | |
| 152 | **Save whenever you like.** This is not a one-time submission: save | |
| 153 | what you have decided so far and come back as often as you want | |
| 154 | before the deadline. | |
| 156 | banner banner--info | |
| 157 | On their behalf | |
| 158 | This is {…} {…}'s form, not yours. Anything you save here is recorded in the log as your doing, which is what it is. | |
| 159 | {…}'s form, not yours. | |
| 160 | Anything you save here is recorded in the log as | |
| 161 | your doing, which is what it is. | |
| 166 | banner banner--info | |
| 168 | These are the answers you had open last time on this device, which were never saved. Check them over and press Save my answers. | |
| 169 | this device, which were never saved. Check them | |
| 170 | over and press Save my answers. | |
| 186 | Only your sponsor can change this. | |
| 197 | Only your sponsor can change this. | |
| 224 | Your chapter's team entries | |
| 226 | Your sponsor enters these for the whole chapter. You cannot change them here. | |
| 264 | Forms are closed. | |
| 268 | form-note form-note--unsaved | |
| 269 | Unsaved changes — press Save my answers. | |
| 271 | Saved. You can change any of this until the deadline. | |
| 322 | Your paper forms | |
| 327 | pill pill--done | |
| 332 | Your sponsor ticks these off as they reach them. Until both are in you are not fully registered, however much of this form you have filled in. | |
| 333 | in you are not fully registered, however much of this form you | |
| 334 | have filled in. | |
| 335 | Both are in. Nothing further is needed on paper. | |
| 343 | Due {…}. You can change your answers freely until then. | |
| 355 | choices choices--two | |
| 421 | Choose up to {…} | |
| 423 | display:flex; gap:1rem; flex-wrap:wrap; margin-top:.25rem | |
| 426 | display:inline-flex; gap:.35rem; align-items:center | |
| 482 | Choose between {…} and {…}. You have {…}. | |
| 483 | Choose at least {…}. You have {…}. | |
| 484 | Choose no more than {…}. You have {…}. | |
| 499 | That is the most you can pick. | |
| 501 | You can save and come back to this. | |
| 514 | Choose your Latin level first. Open to {…}. | |
| 534 | your Latin level | |
| 535 | a meal choice | |
| 541 | at least {…} in {…} (you have {…}) | |
| 557 | Your registration is not complete | |
| 559 | You can save this and come back — nothing is lost. But as it stands you are not fully registered, because this is still missing: | |
| 560 | as it stands you are not fully registered, because | |
| 561 | this is still missing: | |
| 563 | Your sponsor sees the same thing on their roster. | |
| 566 | Go back and finish | |
| 608 | your medical form | |
| 612 | This form is done | |
| 612 | You are registered | |
| 614 | Everything this form needs is filled in and saved. | |
| 616 | Still outstanding on paper: {…}. Give them to your sponsor — you are not fully registered until both are in. | |
| 618 | . Give them to your sponsor — you are not fully | |
| 619 | registered until both are in. | |
| 620 | Your waiver and medical form are both in, so there is nothing else to do. | |
| 621 | there is nothing else to do. | |
| 622 | You can change any of these answers until the deadline. | |

### `frontend/public/js/pages/admin.js`

| Line | Current text | Your version |
|---|---|---|
| 37 | unsaved changes to the convention settings | |
| 44 | Everything here changes without a deploy. Colours, fonts and page layout are the only things that still live in the repository. | |
| 45 | layout are the only things that still live in the repository. | |
| 59 | Leave this tab and lose your changes? | |
| 60 | You have unsaved changes to the convention settings. | |
| 61 | Leave and lose them | |
| 124 | Tests, events and activities | |
| 126 | Everything a delegate can enter. Changes take effect at once — a delegate with the form already open sees them the next time they load it. | |
| 127 | delegate with the form already open sees them the next time they | |
| 130 | Categories and their rules — how many you must pick, and whether that is a block or a warning — are set in a migration, because a wrong rule stops delegates submitting for a reason nobody can find. Everything inside a category is editable here. | |
| 131 | that is a block or a warning — are set in a migration, because a | |
| 132 | wrong rule stops delegates submitting for a reason nobody can | |
| 133 | find. Everything inside a category is editable here. | |
| 142 | No limit on how many. | |
| 155 | Nothing in this category yet. | |
| 158 | Add to this category | |
| 167 | Choose between {…} and {…}. | |
| 168 | Choose at least {…}. | |
| 169 | Choose no more than {…}. | |
| 175 | Any Latin level | |
| 176 | Entered by the chapter | |
| 179 | Up to {…} sub-choices | |
| 194 | display:flex;gap:.5rem;flex-wrap:wrap | |
| 219 | choices choices--two | |
| 252 | Shown under the name on the form. Optional. | |
| 254 | Open to which Latin levels | |
| 256 | All of them means anybody may enter. Unticking some hides it from everybody else, which is how Grammar 1 and Grammar 3 stay apart. | |
| 257 | everybody else, which is how Grammar 1 and Grammar 3 stay apart. | |
| 260 | Sub-choices allowed | |
| 262 | How many sub-choices somebody may pick — a medium under Drawing/Painting. Leave empty for none; you will be asked for the choices themselves next. | |
| 263 | under Drawing/Painting. Leave empty for none; you | |
| 264 | will be asked for the choices themselves next. | |
| 267 | Entered by the chapter | |
| 269 | For team events. A chapter enters these from its Teams page; a delegate does not see them on their own form. | |
| 270 | delegate does not see them on their own form. | |
| 299 | That needs a name | |
| 300 | Give it a name, then try again. | |
| 359 | Nobody will be able to choose it from now on. Anybody who has already chosen it keeps their entry, and the chairs still see them in the counts. | |
| 360 | already chosen it keeps their entry, and the chairs still | |
| 361 | see them in the counts. | |
| 362 | You can offer it again at any time. | |
| 363 | Stop offering it | |
| 369 | {…} is offered again. | |
| 370 | {…} is no longer offered. | |
| 400 | Sub-choices for {…} | |
| 402 | Somebody entering {…} may pick up to {…} of these. | |
| 446 | Nothing had changed. | |
| 451 | Saved. That value is live everywhere on the site. | |
| 452 | Saved {…} values. They are live everywhere on the site. | |
| 511 | The end of this day, California time. | |
| 536 | Every block of wording that gets printed or displayed. | |
| 542 | Blank lines make paragraphs. | |
| 544 | A line starting with - makes a bullet. | |
| 576 | Certamen has moved to the gym. Follow the signs from the quad. | |
| 585 | Put a banner on every page | |
| 593 | For a schedule change, a room change, or anything that cannot wait. It appears at the top of every page for anyone arriving, and for anyone already on the site the next time they move between pages. A page sitting open and untouched will not change on its own — so this reaches people as they use the site, not the instant you save it. | |
| 594 | It appears at the top of every page for anyone arriving, and for | |
| 595 | anyone already on the site the next time they move between | |
| 596 | pages. A page sitting open and untouched will not change on its | |
| 597 | own — so this reaches people as they use the site, not the | |
| 598 | instant you save it. | |
| 599 | What it should say | |
| 605 | Take it down after | |
| 606 | Optional. A California date; it disappears at the end of that day whether or not anyone remembers. | |
| 607 | end of that day whether or not anyone remembers. | |
| 613 | Write the announcement first. | |
| 619 | Published. It comes down after {…}. | |
| 620 | Published. It stays up until you take it down. | |
| 626 | If the server is down entirely, edit | |
| 631 | on GitHub and commit it. That file is the second layer: it is part of the site itself, so it shows even with nothing running behind it. | |
| 632 | of the site itself, so it shows even with nothing running behind it. | |
| 642 | pill pill--done | |
| 657 | Taken down. It is gone from every page. | |
| 658 | Back up on every page. | |
| 705 | Who holds what | |
| 707 | Everyone with a role beyond delegate or chapter leader. Changes take effect the next time that person loads a page — there is no second code and nothing to reissue. To retire somebody from the board, remove their roles: they keep the account and the code they still need as a sponsor or a delegate. | |
| 708 | effect the next time that person loads a page — there is no | |
| 709 | second code and nothing to reissue. To retire somebody from the | |
| 710 | board, remove their roles: they keep the account and the code they | |
| 711 | still need as a sponsor or a delegate. | |
| 727 | display:flex;gap:.5rem;flex-wrap:wrap | |
| 739 | Board members and their roles | |
| 740 | Nobody has been given a role yet. | |
| 753 | Give somebody their first role | |
| 755 | Anybody on any roster. They keep their own code and their own registration; the role is granted on top. | |
| 756 | registration; the role is granted on top. | |
| 760 | Add a board member who is on no roster yet | |
| 762 | The first job of a new year: the host chapter's chairs. They get a login token, shown once, and their sign-in codes go to the email you give. Chairs cannot change that address themselves. | |
| 763 | login token, shown once, and their sign-in codes go to the email | |
| 764 | you give. Chairs cannot change that address themselves. | |
| 778 | A scope reaches a person only through a role. Create a role with the combination a new chair needs, then grant it to their account. | |
| 779 | combination a new chair needs, then grant it to their account. | |
| 798 | choices choices--two | |
| 812 | Created the role {…}. | |
| 833 | Choose a chapter… | |
| 834 | Choose a chapter first | |
| 850 | Choose a chapter first | |
| 858 | Choose a person… | |
| 858 | Nobody on this roster | |
| 877 | Choose their roles | |
| 882 | Pick somebody first | |
| 943 | Each change is saved as you make it, and each one is logged. | |
| 944 | choices choices--two | |
| 946 | Sponsor, delegate and chapter leader are not here. Those say what somebody IS and follow from the roster — a chapter leader is set on the chapter's own roster, where you can see who they are. | |
| 947 | somebody IS and follow from the roster — a chapter leader is set on | |
| 948 | the chapter's own roster, where you can see who they are. | |
| 950 | Somebody who has left the board keeps their account and their code — they are a real person who may still be a sponsor or a delegate. Take away the roles and you have taken away the powers. | |
| 951 | — they are a real person who may still be a sponsor or a | |
| 952 | delegate. Take away the roles and you have taken away the powers. | |
| 954 | Remove every role | |
| 959 | Remove every role from {…}? | |
| 960 | Their account and their code keep working. They simply lose the powers those roles carried. | |
| 961 | lose the powers those roles carried. | |
| 962 | Remove them all | |
| 990 | Sign in as {…} | |
| 991 | You will see exactly what they see, read-only, for thirty minutes. Both names appear in a banner on every page, and this is recorded in the log. | |
| 992 | minutes. Both names appear in a banner on every page, and this is | |
| 993 | recorded in the log. | |
| 994 | Your own login token | |
| 1031 | Shown on their access sheet and in this list. | |
| 1078 | Everything, including the audit log, exports, roles, impersonation, and the Drive folder links. | |
| 1079 | and the Drive folder links. | |
| 1081 | Tests and activities, contests, grading, Certamen. | |
| 1082 | Score entry, test printing, tabulation. | |
| 1083 | One chapter's roster. Always limited to their own school. | |
| 1084 | Their own activity sheet. | |
| 1085 | Chapter team entries and the Publicity portfolio for their own school. | |
| 1086 | Scores pre-convention contest entries, without seeing whose they are. | |
| 1087 | Runs the photo contest: its categories, and every photo with whose it is. | |
| 1088 | Runs Olympika: its events, every sign-up with a name, heats, brackets and results. | |
| 1089 | Keeps the master convention schedule. Sees no people. | |
| 1119 | The public sees the landing page below. This full site is at state.uhsjcl.org/_admin/ for chairs getting ready. Use it until registration opens. | |
| 1120 | state.uhsjcl.org/_admin/ for chairs getting ready. Use it until | |
| 1123 | Registration is open: the full site is at state.uhsjcl.org. | |
| 1124 | See you next year | |
| 1125 | After the convention: the second landing page below. The full site stays at /_admin/. | |
| 1136 | Blank lines separate paragraphs. *Italic*, **bold**, and [a link](https://...). A paragraph of only links becomes a row of buttons. | |
| 1137 | [a link](https://...). A paragraph of only links becomes | |
| 1141 | What the public sees | |
| 1143 | Saving rebuilds the site, which takes about two minutes. Signing in here as the Convention Presidents sends a code to {…}. | |
| 1144 | here as the Convention Presidents sends a code to | |
| 1155 | Coming soon page | |
| 1156 | See you next year page | |
| 1158 | Save and rebuild the site | |
| 1170 | Saved. The site is rebuilding and should change within about two minutes. | |
| 1171 | within about two minutes. | |
| 1173 | Watch the rebuild | |
| 1174 | Saved, but the rebuild did not start: {…} | |
| 1190 | Choose a chapter… | |
| 1234 | {…} {…} added. Their login token, shown once: | |
| 1235 | login token, shown once: | |
| 1236 | tabula__code mono | |
| 1238 | Send it to them yourself. Sign-in codes will go to {…}. | |
| 1264 | Keep the server warm | |
| 1266 | The server sleeps when nobody is using it, which is what keeps it free. Before a live event, keep it awake so nobody waits. | |
| 1267 | free. Before a live event, keep it awake so nobody waits. | |
| 1272 | pill pill--done | |
| 1275 | Sleeping when idle | |
| 1276 | Hours from now. | |
| 1276 | Keep warm for | |
| 1283 | Containers will stay warm for {…} hours. | |
| 1293 | Containers will sleep when idle. | |
| 1302 | Exceeding the read quota does not slow the site down — it stops answering, and no amount of money fixes that during a convention. This is the early warning. | |
| 1303 | answering, and no amount of money fixes that during a | |
| 1304 | convention. This is the early warning. | |
| 1307 | Reads are the one to watch. A row read is a row SCANNED, not a row returned, which is why every list on this site is one indexed query and no total is ever counted live. | |
| 1308 | row returned, which is why every list on this site is one | |
| 1309 | indexed query and no total is ever counted live. | |
| 1314 | Opening a connection to the database costs a handshake, and a page that opens two waits twice. They are kept open and reused instead. | |
| 1315 | page that opens two waits twice. They are kept open and reused | |
| 1322 | Open a read-only view of exactly what another person sees. You will be asked for your own code, and both names appear in a banner on every page and in the log. | |
| 1323 | be asked for your own code, and both names appear in a banner on | |
| 1324 | every page and in the log. | |
| 1330 | Downloads immediately. The full files contain names and guardian contact details; the anonymised ones do not, and are the ones you can share or hand to someone helping out. | |
| 1331 | contact details; the anonymised ones do not, and are the ones you | |
| 1332 | can share or hand to someone helping out. | |
| 1346 | This database holds invented data. Resetting rebuilds it exactly as it started — useful after trying something out. | |
| 1347 | exactly as it started — useful after trying something out. | |
| 1349 | Rebuild sample data | |
| 1353 | Erase everything and rebuild the demonstration data? | |
| 1355 | This drops every table. It is only possible because this database is flagged as demonstration data. | |
| 1356 | because this database is flagged as | |
| 1358 | Erase and rebuild | |
| 1362 | Sample data rebuilt. New codes were issued. | |
| 1367 | This database is not flagged as demonstration data, so the reset is disabled. | |
| 1384 | — every page opens its own connections. DB_POOL=0 is set in the Modal secret. | |
| 1387 | {…} opened since this container started. | |
| 1401 | Preparing the export… | |
| 1414 | The export failed. Try again. | |
| 1429 | Downloaded the {…} {…} export. | |
| 1452 | Open the database dashboard | |
| 1456 | form-note form-note--unsaved | |
| 1459 | Open the database dashboard | |
| 1484 | form-note form-note--unsaved | |
| 1485 | Could not read the quota: {…} | |
| 1493 | Your own code | |
| 1497 | The number printed on their sheet. | |
| 1498 | Re-enter your own code | |
| 1499 | Proves it is you at the keyboard, not someone who found your laptop unlocked. | |
| 1500 | your laptop unlocked. | |
| 1502 | View as this person | |

### `frontend/public/js/pages/adult.js`

| Line | Current text | Your version |
|---|---|---|
| 23 | No meal — I am bringing my own | |
| 40 | Latin teacher or sponsor | |
| 86 | unsaved changes to your registration form | |
| 109 | Forms are closed. | |
| 111 | form-note form-note--unsaved | |
| 112 | Unsaved changes — press Save my answers. | |
| 114 | Saved. You can change any of this until the deadline. | |
| 153 | banner banner--info | |
| 156 | These are the answers you had open last time on this device, which were never saved. Check them over and press Save my answers. | |
| 157 | device, which were never saved. Check them over and | |
| 162 | waking waking--failed | |
| 163 | Forms are closed | |
| 164 | The deadline has passed. Ask a registration chair if something needs to change. | |
| 165 | something needs to change. | |
| 170 | Your registration is saved | |
| 174 | You can change it any time before the deadline. | |
| 180 | Tell us which events you are willing to help run. There are no time blocks to choose — chairs build the schedule around who is available, and the notes field at the bottom is where to explain anything they should know. | |
| 181 | blocks to choose — chairs build the schedule around who is available, | |
| 182 | and the notes field at the bottom is where to explain anything they | |
| 199 | Your sign-in codes go here. To change it, write to state@uhsjcl.org. | |
| 200 | Chairs use this to reach you about your shifts. | |
| 209 | Used only during convention weekend. | |
| 226 | How much Latin do you know? | |
| 227 | Some roles need advanced Latin. Answering honestly here is what opens or closes them below. | |
| 228 | what opens or closes them below. | |
| 241 | choices choices--two | |
| 255 | Notes for the chairs | |
| 256 | When you can and cannot be there, what you would rather not do, anyone you need to be near — anything at all. | |
| 257 | anyone you need to be near — anything at all. | |
| 302 | You have said you will go wherever you are needed, which is the most useful answer there is. Untick it if you would rather pick particular roles. | |
| 303 | which is the most useful answer there is. Untick it if | |
| 304 | you would rather pick particular roles. | |
| 307 | You have chosen {…}.{…} | |
| 309 | Please choose at least {…} if you can — you can still submit either way. | |
| 310 | you can still submit either way. | |

### `frontend/public/js/pages/athletics.js`

| Line | Current text | Your version |
|---|---|---|
| 43 | pill pill--done | |
| 43 | ✓ Sign-up open | |
| 93 | Every athletic event, who has entered, and when each is played. Open an event to set its heats or draw its bracket; whatever you schedule appears on the convention Schedule by itself. | |
| 94 | an event to set its heats or draw its bracket; whatever you | |
| 95 | schedule appears on the convention Schedule by itself. | |
| 110 | Open for sign-up | |
| 111 | delegates and teams, all events | |
| 117 | Add the first one below, like “100-meter dash”. | |
| 122 | small muted photo-description | |
| 129 | No bracket yet | |
| 131 | No heats yet | |
| 134 | Close sign-up | |
| 134 | Open sign-up | |
| 146 | Teams, one delegate signs up each | |
| 150 | Rules, equipment, who may enter. Delegates see this when they sign up. | |
| 161 | How delegates enter | |
| 164 | Most per chapter | |
| 165 | Entrants for a race, teams for a team event. Empty is no limit. | |
| 169 | Open sign-up now | |
| 171 | Delegates can sign up only while this is ticked. You can change it any time. | |
| 220 | Loading the event | |
| 263 | Most per chapter | |
| 266 | Close sign-up | |
| 266 | Open sign-up | |
| 294 | Most per chapter | |
| 327 | Its {…} {…}{…}, {…} and its entries on the Schedule are deleted with it. | |
| 329 | and its entries on the Schedule are deleted with it. | |
| 330 | Nobody has entered, and its entries on the Schedule are removed. | |
| 365 | Say how many heats there are and when the first one starts, and the rest follow at the interval you give. Every heat with a time is on the convention Schedule at once. | |
| 366 | rest follow at the interval you give. Every heat with a time is on | |
| 367 | the convention Schedule at once. | |
| 372 | How many heats | |
| 376 | First heat at | |
| 378 | Minutes between starts | |
| 381 | Minutes each heat takes | |
| 382 | Optional. Shown as the end time. | |
| 384 | Set up the heats | |
| 384 | Update the heats | |
| 394 | Assign {…} {…} to heats | |
| 400 | {…} not in a heat yet. Assigning again deals everyone afresh. | |
| 411 | Name of heat {…} | |
| 413 | Date of heat {…} | |
| 415 | Start of heat {…} | |
| 417 | End of heat {…} | |
| 450 | The last heats are deleted, and anyone in them is no longer in a heat. Their entries come off the Schedule. | |
| 451 | Their entries come off the Schedule. | |
| 467 | Deal everyone again? | |
| 468 | This replaces the current heats and lanes, including anyone you moved by hand. | |
| 484 | Everyone who has signed up, in heat order. Change a heat or lane to move someone; it saves as you choose. | |
| 485 | lane to move someone; it saves as you choose. | |
| 494 | Nobody has signed up | |
| 496 | Delegates sign up from their Olympika page. | |
| 497 | Sign-up is closed. Open it so delegates can enter. | |
| 504 | Clear the search to see everyone. | |
| 514 | mono small muted | |
| 545 | They are taken out of the event. They can sign up again if it is open. | |
| 558 | One delegate signed up each team and is its captain; the other players are not entered anywhere. | |
| 559 | other players are not entered anywhere. | |
| 570 | mono small muted | |
| 579 | Clear the bracket first | |
| 583 | No teams yet | |
| 585 | Delegates sign a team up from their Olympika page. | |
| 586 | Sign-up is closed. Open it so delegates can sign teams up. | |
| 590 | Rename the team | |
| 599 | The team is taken out of the event. | |
| 622 | Drawing a bracket shuffles the teams into a single-elimination bracket, keeps teams from one chapter apart in the first round where it can, and gives byes to the top seeds when the number of teams is not a power of two. Add a start time to schedule every game at once: each round starts when the last one ends. | |
| 623 | bracket, keeps teams from one chapter apart in the first round | |
| 624 | where it can, and gives byes to the top seeds when the number of | |
| 625 | teams is not a power of two. Add a start time to schedule every game | |
| 626 | at once: each round starts when the last one ends. | |
| 633 | First game at | |
| 635 | Minutes per game | |
| 638 | Names, separated by commas. Games run at once, one per field. | |
| 641 | Draw a new bracket | |
| 646 | Re-time the games | |
| 650 | Clear the bracket | |
| 655 | A bracket needs at least two teams. | |
| 662 | Draw a new bracket? | |
| 663 | The current bracket and every result in it are replaced. | |
| 677 | Clear the bracket? | |
| 678 | The bracket, every result in it and its games on the Schedule are removed. Teams stay entered. | |
| 679 | Teams stay entered. | |
| 732 | Not played yet | |

### `frontend/public/js/pages/audit.js`

| Line | Current text | Your version |
|---|---|---|
| 21 | Loading the log | |
| 46 | Everything that has changed, newest first. Entries are never edited or deleted — the database refuses both. | |
| 47 | or deleted — the database refuses both. | |
| 62 | Done by {…} {…}, viewing as {…} {…}. | |
| 79 | Nothing logged yet | |
| 80 | Actions appear here as soon as anyone changes something. | |
| 92 | Recent sign-in attempts | |
| 94 | Kept for seven days, then deleted. Addresses are stored as a one-way hash, keyed with a secret that is not in the database, and shown here as the first twelve characters of it — enough to tell two places apart, and not enough to say where either is. Nothing here, including this site, can turn one back into an address. | |
| 95 | one-way hash, keyed with a secret that is not in the database, | |
| 96 | and shown here as the first twelve characters of it — enough to | |
| 97 | tell two places apart, and not enough to say where either is. | |
| 98 | Nothing here, including this site, can turn one back into an | |
| 106 | pill pill--done | |
| 112 | Recent sign-in attempts | |
| 113 | Nothing in the last seven days. | |
| 116 | That is all {…} entries. | |
| 118 | Load older entries | |
| 215 | . Chapter total is now {…}. | |

### `frontend/public/js/pages/checkin.js`

| Line | Current text | Your version |
|---|---|---|
| 33 | Did they bring a catapult? A chariot? How many Certamen machines? | |
| 39 | Loading the desk | |
| 50 | {…} of {…} arrived · {…} people on site | |
| 51 | {…} people on site | |
| 67 | input[type="search"] | |
| 111 | checkin__when small muted | |
| 112 | Not yet registered | |
| 114 | checkin__note-preview small | |
| 173 | Close without saving? | |
| 174 | You have typed a note for {…}, and nothing here has been saved. Closing now discards it and leaves the chapter unregistered. | |
| 175 | , and nothing here has been saved. Closing now discards it and | |
| 176 | leaves the chapter unregistered. | |
| 177 | Discard and close | |
| 202 | Nothing saved for this chapter yet. | |
| 219 | form-note form-note--unsaved | |
| 240 | banner banner--info | |
| 242 | From the chapter | |
| 274 | Unregistered. This chapter is not marked as arrived. | |
| 296 | Open the roster | |
| 310 | Added just now ({…}) | |
| 312 | Write these down or photograph them before you close this. They cannot be shown again. | |
| 313 | cannot be shown again. | |
| 338 | To {…}, for somebody arriving in place of a delegate who could not come. | |
| 339 | delegate who could not come. | |
| 341 | Their activity sheet is waived — the tests are already printed — but their waiver and medical form are still required, on paper, today. | |
| 342 | — but their waiver and medical form are still required, on | |
| 366 | a first name | |
| 367 | a last name | |
| 369 | a Latin level | |

### `frontend/public/js/pages/contests.js`

| Line | Current text | Your version |
|---|---|---|
| 27 | plain text (.txt) | |
| 36 | form-note form-note--unsaved | |
| 38 | Entries closed on {…}. Nothing can be submitted, changed or withdrawn. | |
| 39 | Due by {…}, California time. You can replace or withdraw an entry until then. | |
| 44 | Rules and judging | |
| 47 | judges read every entry in a division without knowing whose it is, and each picks their top {…}. {…} awarded in each division. | |
| 48 | each picks their top {…}. | |
| 50 | awarded in each division. | |
| 55 | pill pill--done | |
| 112 | Open the portfolio | |
| 121 | display:flex;flex-direction:column;gap:var(--space-1) | |
| 156 | Pre-convention contests | |
| 158 | Digital art, a modern myth, a poem and two slogans, submitted here before convention. Judges see your work without your name or your chapter. | |
| 159 | before convention. Judges see your work without your name or your | |
| 164 | These are for delegates | |
| 165 | Pre-convention contests are entered by delegates. Your chapter's Publicity portfolio is on the chapter's Contests page. | |
| 166 | Publicity portfolio is on the chapter's Contests page. | |
| 182 | You must attend convention to win. | |
| 191 | Replace this entry | |
| 218 | (as you told us) | |
| 228 | Download what you sent | |
| 263 | Your slogan, in Latin | |
| 264 | Short enough for a bumper sticker or a button. | |
| 278 | A new file (leave empty to keep yours) | |
| 281 | Use the highest resolution you have — 300 dpi at the least. | |
| 283 | Leave your name and chapter out of the file itself. | |
| 292 | How many words? | |
| 293 | Only for a PDF, which cannot be counted automatically. A Word or | |
| 294 | text file is counted for you. The limit is {…}– | |
| 296 | points per 100 words. | |
| 338 | That file is {…}. The limit is | |
| 363 | Withdraw your {…} entry? | |
| 364 | It is removed from judging. You can enter again before the deadline. | |
| 399 | {…}'s Publicity portfolio, and the pre-convention entries your delegates have submitted. | |
| 400 | entries your delegates have submitted. | |
| 433 | Change the portfolio | |
| 433 | Submit your portfolio | |
| 458 | Link to the portfolio | |
| 459 | A Google document shared so that anyone with the link can view it. | |
| 462 | Categories your portfolio includes | |
| 463 | choices choices--two | |
| 465 | Save the portfolio | |
| 465 | Submit the portfolio | |
| 492 | Withdraw {…}'s {…} portfolio? | |
| 493 | It is removed from judging. You can submit again before the deadline. | |
| 510 | Your delegates' entries | |
| 525 | Pre-convention entries from this chapter | |
| 526 | No entries yet | |
| 527 | When your delegates submit a contest entry from their own Contests page, it appears here. | |
| 528 | page, it appears here. | |
| 566 | Every pre-convention entry from every chapter, with who sent it. Placings are on Results. | |
| 567 | Placings are on Results. | |
| 603 | margin-top:var(--space-6);align-items:flex-end | |
| 622 | No entries yet | |
| 623 | When delegates and sponsors submit pre-convention entries, they appear here. | |
| 641 | small muted mono | |
| 653 | Pre-convention contest submissions | |
| 654 | Try a different contest, chapter or search. | |

### `frontend/public/js/pages/dashboard.js`

| Line | Current text | Your version |
|---|---|---|
| 42 | How large each chapter is, how far along its attendees are, and what it has paid. | |
| 43 | what it has paid. | |
| 63 | totals__row totals__row--final | |
| 120 | pill pill--done | |
| 132 | display:flex;gap:.5rem;flex-wrap:wrap | |
| 190 | Payment recorded for {…} | |
| 191 | The Convention Book promises sponsors an email when their check arrives. Here it is, ready to send. | |
| 192 | check arrives. Here it is, ready to send. | |
| 193 | Payment received email | |
| 211 | banner banner--info | |
| 213 | Copy the email below before you leave this page. The login tokens cannot be shown again; if they are lost, issue new ones from the chapter's roster. | |
| 214 | login tokens cannot be shown again; if they are lost, issue new | |
| 215 | ones from the chapter's roster. | |
| 223 | Sponsor login tokens | |
| 224 | No sponsors yet. Add them from the chapter's roster with Add the sponsor. | |
| 225 | chapter's roster with Add the sponsor. | |
| 229 | Download the join sheet (PDF) | |
| 234 | Print the join sheet | |
| 240 | Open the roster | |
| 253 | Anything worth remembering | |
| 260 | Record a payment from {…} | |
| 262 | Enter the exact amount received. Payments are never edited — a correction is a new entry, and a refund is a negative one. | |
| 263 | correction is a new entry, and a refund is a negative one. | |
| 283 | Enter the amount received, in dollars. A refund is entered as a negative number. | |
| 284 | A refund is entered as a negative number. | |
| 375 | Nothing recorded yet. A payment entered here would appear in this list, and the balance above would move with it. | |
| 376 | this list, and the balance above would move with it. | |
| 387 | What changed this chapter | |
| 419 | Nothing recorded yet. Adding people, cancelling them, and changing a discount all appear here. | |
| 420 | a discount all appear here. | |
| 425 | history__when small muted | |
| 431 | Could not load the history: {…} | |
| 507 | Changing the name changes it everywhere, including on sheets printed from now on. Nobody's login token is affected. | |
| 508 | printed from now on. Nobody's login token is affected. | |
| 509 | Copy these from the CAJCL database once the chapter is in good standing. A school with both middle and high school delegates registers twice. | |
| 510 | standing. A school with both middle and high school delegates | |
| 520 | Only if another chapter has the same name. | |
| 524 | Each sponsor gets their own login token. Their sign-in codes go to the email you type here. The phone is for emergencies only. | |
| 525 | the email you type here. The phone is for emergencies only. | |
| 542 | New school: 75% off | |
| 547 | This chapter is not billed | |
| 549 | Rare: a chapter that attends but pays nothing at all. SCL members inside a chapter are never billed anyway. | |
| 550 | inside a chapter are never billed anyway. | |
| 552 | Add the chapter | |

### `frontend/public/js/pages/import.js`

| Line | Current text | Your version |
|---|---|---|
| 26 | Four or more names — check which is the surname. | |
| 27 | Only one name. Add a surname, or confirm it is correct. | |
| 28 | The same name appears twice in this paste. | |
| 29 | Someone with this name is already on your roster. | |
| 30 | This line held an unusual or invisible character. | |
| 31 | Email removed — we never collect delegates' email addresses. | |
| 32 | Several columns here. Check the fields are in the right place. | |
| 33 | This looks like a header row rather than a person. | |
| 79 | These people are | |
| 80 | choices choices--two | |
| 82 | Adults — sponsors and chaperones | |
| 101 | {…} on the roster | |
| 104 | Paste your roster | |
| 106 | One name per line. Paste straight from a spreadsheet, a document, or an email — tabs, commas, bullets and numbering are all handled. | |
| 107 | or an email — tabs, commas, bullets and numbering are all handled. | |
| 115 | You will see exactly what will be added before anything is saved, and you can correct it there. | |
| 116 | saved, and you can correct it there. | |
| 122 | Preview these names | |
| 127 | Paste some names first. | |
| 148 | What this understands | |
| 150 | Last, First — and First Last, in the same paste | |
| 151 | Tabs from a spreadsheet, commas from an email | |
| 152 | Bullets and 1. 2. 3. numbering, which are stripped | |
| 153 | Grade and Latin level in any column, including last year's spellings like AP Latin | |
| 154 | year's spellings like AP Latin | |
| 155 | Particles: de la Cruz and van der Berg stay whole | |
| 168 | Nothing has been saved yet. Correct anything that is wrong, then confirm at the bottom. | |
| 169 | confirm at the bottom. | |
| 173 | {…} {…} a look. Everything else parsed cleanly. | |
| 174 | Everything else parsed cleanly. | |
| 175 | Every line parsed cleanly. | |
| 184 | No names were found in that paste. | |
| 198 | Each person is given their own login token. You will be able to print their sheets from the roster. | |
| 199 | their sheets from the roster. | |
| 244 | Remove this row | |
| 334 | This roster was already saved, so nothing was added twice. The codes were shown once, when it was first saved. If you no longer have them, issue new ones from the roster. | |
| 335 | codes were shown once, when it was first saved. If you no | |
| 336 | longer have them, issue new ones from the roster. | |
| 338 | Everyone now has a login token. Print the sheets now and hand each one to the person named on it. | |
| 339 | each one to the person named on it. | |
| 342 | banner banner--info | |
| 345 | This is the only time these codes can be printed. Nothing can recover them afterwards — you would have to issue new ones. | |
| 346 | printed. Nothing can recover them afterwards — | |
| 347 | you would have to issue new ones. | |
| 352 | Print the sheets | |
| 373 | New login tokens | |

### `frontend/public/js/pages/invoice.js`

| Line | Current text | Your version |
|---|---|---|
| 38 | This chapter is **not billed** for the state convention, so there is nothing to pay and no check to send. Your registration is complete once your attendees have finished their forms and returned their signed paper waivers and medical forms. | |
| 39 | nothing to pay and no check to send. | |
| 40 | Your registration is complete once your attendees have finished their | |
| 41 | forms and returned their signed paper waivers and medical forms. | |
| 52 | This invoice will update as your roster changes. | |
| 85 | totals__row totals__row--final | |
| 91 | {…} attendee{…} withdrew after your payment was received. There are no refunds, so they remain on this invoice. | |
| 93 | after your payment was received. There are no refunds, so they | |
| 94 | remain on this invoice. | |
| 101 | Print this invoice | |
| 121 | Nothing recorded yet. | |

### `frontend/public/js/pages/join.js`

| Line | Current text | Your version |
|---|---|---|
| 79 | Enter your chapter's join code. | |
| 80 | Enter your first name. | |
| 81 | Enter your last name. | |
| 83 | Choose your grade. | |
| 84 | Choose your Latin level. | |
| 86 | Choose chaperone or SCL member. | |
| 125 | On the handout from your sponsor. | |
| 151 | What happens next | |
| 153 | You get a login token of your own, and can fill in your forms straight away. Your sponsor then approves you. | |
| 154 | straight away. Your sponsor then approves you. | |
| 158 | A student gives only their name, grade and Latin level. We delete them after the convention. | |
| 159 | delete them after the convention. | |
| 160 | Read the privacy notice | |
| 164 | Sign in with your login token | |
| 167 | Join your chapter | |
| 169 | Your sponsor gives you the join code once your signed paper forms are turned in. Type it here, then tell us who you are. | |
| 170 | are turned in. Type it here, then tell us who you are. | |
| 192 | You have joined {…}. | |
| 193 | Your login token | |
| 194 | tabula__code mono | |
| 197 | This is the only time this code is shown, and it is how you sign in again. Write it down or take a screenshot now. If you lose it, your sponsor can issue you a new one. | |
| 198 | again. Write it down or take a screenshot now. If you lose it, | |
| 199 | your sponsor can issue you a new one. | |
| 200 | banner banner--info | |
| 203 | Your sponsor still has to approve you. Until then you can fill in your forms, but you are not yet counted in your chapter's total. | |
| 204 | your forms, but you are not yet counted in your chapter's total. | |
| 208 | I have saved my login token | |

### `frontend/public/js/pages/joincode.js`

| Line | Current text | Your version |
|---|---|---|
| 52 | This chapter has no join code yet. Make one and students can register themselves, without you pasting a roster first. | |
| 53 | themselves, without you pasting a roster first. | |
| 55 | Make a join code | |
| 64 | They show up on the chapter's roster as waiting for the sponsor, who approves them. | |
| 66 | They show up below, under Waiting for approval, until you approve them. | |
| 67 | the sponsor approves them | |
| 67 | you approve them | |
| 70 | Join code for {…} | |
| 72 | tabula__code mono | |
| 73 | font-size:1.75rem;letter-spacing:.08em | |
| 74 | pill pill--done | |
| 79 | Send this code to the sponsor, or print the handout for them. | |
| 80 | Print one handout for every student who might come. | |
| 81 | Students go to the site, choose | |
| 82 | Join your chapter | |
| 83 | , type this code with their name, grade and Latin level, and are given their own login token. | |
| 84 | their own login token. | |
| 86 | They can fill in all of their forms straight away, without waiting for approval. Until {…} they are marked preliminary and are left out of the invoice and every total. | |
| 87 | approval. Until {…} they are marked preliminary and are left | |
| 88 | out of the invoice and every total. | |
| 92 | Joining is closed. The code is kept but admits no one until {…} reopened. | |
| 95 | Print the join sheet | |
| 96 | Copy the code | |
| 103 | Select and copy it from above: {…} | |
| 112 | Replace the join code? | |
| 113 | The old code stops working at once, including on every handout already printed. | |
| 114 | handout already printed. | |
| 115 | Students who already joined are not affected. | |
| 128 | Nobody new can join with this code until it is reopened. Students who already joined are not affected. | |
| 129 | Students who already joined are not affected. | |

### `frontend/public/js/pages/judging.js`

| Line | Current text | Your version |
|---|---|---|
| 33 | text/plain; charset=utf-8 | |
| 62 | Rules and places | |
| 87 | No such contest | |
| 88 | That contest is not being judged. | |
| 101 | Pre-convention contests. Open one, read its entries, and hand in your top picks for each division. Entries are numbered, never named. | |
| 102 | top picks for each division. Entries are numbered, never named. | |
| 106 | Entries are closed, so nothing will change under you. | |
| 107 | Entries are still open until {…}. A student who replaces an entry takes it off your list, which goes back to draft for you to finish again. | |
| 108 | A student who replaces an entry takes it off your list, which | |
| 109 | goes back to draft for you to finish again. | |
| 119 | Your lists handed in | |
| 121 | Pre-convention contests | |
| 158 | rankings you have not saved | |
| 177 | No entries yet | |
| 178 | Nobody has entered this contest yet. Entries appear here as they arrive. | |
| 184 | In each division, pick your top {…} in order and hand the list in. Open an entry to read it. | |
| 188 | Entries outside the length limit lose {…} points per 100 words under the Convention Book's rule. Weigh that in your ranking. | |
| 189 | per 100 words under the Convention Book's rule. Weigh that in your ranking. | |
| 195 | A portfolio is ranked separately in each category it includes. | |
| 216 | Handed in · now needs {…} | |
| 222 | pill pill--done | |
| 283 | Fewer than {…}, so rank all {…}. | |
| 284 | Rank your top {…}. | |
| 305 | Notes for the chairs | |
| 306 | Optional. Students do not see them. | |
| 310 | Hand in top {…} | |
| 330 | Handed in. You can change it and hand it in again. | |
| 331 | Draft saved. It does not count until you hand it in. | |
| 403 | A place taken from another entry moves here. Save or hand in the list from the division's page. | |
| 404 | list from the division's page. | |
| 406 | Back to the list | |
| 417 | , as declared by the student | |
| 419 | — outside the limit: a {…}-point penalty under the Convention Book's rule. | |
| 426 | Open the portfolio | |
| 428 | Categories in this portfolio: {…}. | |
| 442 | Loading the file… | |
| 445 | form-note form-note--unsaved | |
| 457 | entry-preview entry-preview--document | |
| 465 | This kind of file cannot be shown here. Download it to read it. | |
| 506 | Standings for the pre-convention contests, with names. Judges rank their top entries in each division without seeing whose they are; judging is done by people holding the Contest Judge role, not by the chairs. | |
| 507 | their top entries in each division without seeing whose they are; | |
| 508 | judging is done by people holding the Contest Judge role, not by the chairs. | |
| 512 | Entries are closed. | |
| 513 | Entries are open until {…}. | |
| 523 | Lists handed in | |
| 527 | Rules and places | |
| 529 | Pre-convention contests | |
| 551 | {…} {…}. {…} awarded in each division. | |
| 552 | {…} awarded in each division. | |
| 554 | Each judge ranks their top {…}. A judge's 1st is worth {…} | |
| 555 | points, their 2nd {…} | |
| 556 | , and so on down to 1 for a {…} | |
| 557 | . Points are added across judges. Equal points go to whoever has more | |
| 558 | 1st places, then more 2nds, and so on; entries still level share a place. | |
| 559 | Drafts do not count. | |
| 561 | An entry whose delegate is no longer attending is listed but not placed, and those below move up. | |
| 562 | placed, and those below move up. | |
| 568 | No entries yet | |
| 569 | Standings appear here once entries arrive and judges hand in their lists. | |
| 579 | No judge has handed in a list yet. | |
| 648 | Places awarded in each division | |
| 649 | Also how many entries each judge ranks. It can change after judges have handed in: a longer list counts only its first places, and a shorter one is shown to its judge as needing more. | |
| 650 | judges have handed in: a longer list counts only its first | |
| 651 | places, and a shorter one is shown to its judge as needing more. | |
| 654 | Shown to everybody entering. **Bold** and lines starting with a dash work as they do in the rest of the site. | |
| 655 | with a dash work as they do in the rest of the site. | |
| 658 | Divisions: {…}. These are set by the Convention Book and are not changed here. | |
| 659 | Book and are not changed here. | |
| 661 | Save the contest | |

### `frontend/public/js/pages/olympika.js`

| Line | Current text | Your version |
|---|---|---|
| 28 | pill pill--done | |
| 41 | You are signed up. Your heat and lane are set by the Athletics Director once sign-up closes; they will appear here. | |
| 42 | Athletics Director once sign-up closes; they will appear here. | |
| 48 | Time not set yet | |
| 60 | The bracket has not been drawn yet. Your team's games will appear here when it is. | |
| 61 | will appear here when it is. | |
| 66 | Winner of an earlier game | |
| 68 | Time not set yet | |
| 76 | Your team's games | |
| 95 | The athletic events. Sign up for the ones you want to take part in; once the heats are set, your time and place appear here. The full program is on the Schedule page. | |
| 96 | once the heats are set, your time and place appear here. The full | |
| 97 | program is on the Schedule page. | |
| 99 | Signing up is not binding. If you change your mind, withdraw here so someone else can have your place. | |
| 100 | so someone else can have your place. | |
| 103 | banner banner--warning | |
| 107 | No events yet | |
| 108 | The Athletics Director has not set up Olympika. Check back at convention. | |
| 121 | Each chapter can enter {…} {…}{…} | |
| 143 | Your place is given up. You can sign up again while sign-up is open. | |
| 144 | while sign-up is open. | |
| 161 | You are the captain of | |
| 165 | Rename the team | |
| 168 | Withdraw the team | |
| 170 | Withdraw your team? | |
| 171 | The team leaves {…}. Once the bracket is drawn, only the Athletics Director can do this. | |
| 172 | is drawn, only the Athletics Director can do this. | |
| 178 | Leave empty to use your chapter's name | |
| 180 | One person signs up for the whole team, and that is you: you become its captain. Your teammates do not need to sign up. | |
| 181 | you become its captain. Your teammates do not need to sign up. | |

### `frontend/public/js/pages/overview.js`

| Line | Current text | Your version |
|---|---|---|
| 34 | Where every chapter has got to. Figures come from the counters, which move with the roster, so this is what is true now. | |
| 35 | move with the roster, so this is what is true now. | |
| 60 | · {…} preliminary, not counted | |
| 92 | {…} answered, {…} still to come. This is everybody attending, chapters and SCL alike, and counts active attendees only. | |
| 93 | {…} still to come. | |
| 94 | This is everybody attending, chapters and SCL alike, and counts | |
| 95 | active attendees only. | |
| 105 | Bringing their own | |
| 109 | Not answered yet | |
| 111 | totals__row totals__row--final | |
| 133 | display:inline-flex;gap:.5rem;align-items:center | |
| 138 | Only chapters needing attention | |
| 183 | Every registered chapter | |
| 185 | Nothing needs attention | |
| 186 | Every chapter has a sponsor, somebody on its roster, and nothing outstanding. | |

### `frontend/public/js/pages/photos.js`

| Line | Current text | Your version |
|---|---|---|
| 67 | could not save | |
| 86 | This browser cannot read that kind of photo. Choose a JPG or PNG, or pick it from your photo library instead of Files. | |
| 87 | JPG or PNG, or pick it from your photo library instead of Files. | |
| 90 | That photo is {…}. The limit is {…}. | |
| 137 | The photo could not be loaded. | |
| 154 | pill pill--done | |
| 156 | Not taking photos | |
| 175 | Loading the photo contest | |
| 184 | Take a photo at convention for any category below and upload it here. One photo per category; sending another replaces it. | |
| 185 | here. One photo per category; sending another replaces it. | |
| 187 | Send only photos you took yourself. Ask before photographing anybody, and leave out anyone who says no. | |
| 188 | anybody, and leave out anyone who says no. | |
| 191 | This is for delegates | |
| 192 | The photo contest is entered by delegates. | |
| 196 | No categories yet | |
| 197 | The Activities chair has not set up the photo contest. Check back at convention. | |
| 238 | Your photo for {…} | |
| 259 | The photo you chose | |
| 260 | photo-card__frame photo-preview | |
| 271 | A new photo (leave empty to keep yours) | |
| 272 | Take one now or choose one from your phone. | |
| 276 | Optional. A few words about it. | |
| 294 | Choose the photo to upload. | |
| 328 | Withdraw your photo for {…}? | |
| 329 | It is deleted from the contest. {…} | |
| 330 | You can send another while the category is open. | |
| 331 | This category is closed, so you cannot send another. | |
| 354 | Photo contest sections | |
| 365 | Loading the photo contest | |
| 371 | Photos delegates send from their phones during convention, with whose they are. Open a category when it should start taking photos. | |
| 372 | they are. Open a category when it should start taking photos. | |
| 426 | margin-top:var(--space-6);align-items:flex-end | |
| 443 | No photos yet | |
| 445 | When delegates send photos, they appear here. | |
| 446 | No category is taking photos. Open one on the Categories tab. | |
| 453 | Try a different category, chapter or search. | |
| 472 | See it full size | |
| 475 | small muted mono | |
| 482 | Not yet approved | |
| 505 | Download this photo | |
| 512 | Take down {…}'s photo? | |
| 513 | It is removed from {…} and put in Drive's trash. They can send another while the category is open. | |
| 514 | They can send another while the category is open. | |
| 545 | small muted photo-description | |
| 549 | pill pill--done | |
| 566 | Photo contest categories | |
| 569 | Add the first one below, like “Best flower photo”. | |
| 580 | Best stuffed animal photo | |
| 582 | What counts, and any rules. Delegates see this above the upload. | |
| 596 | Delegates can upload only while this is ticked. | |
| 648 | Its {…} photo{…} are deleted with it and put in Drive's trash, where they can be recovered for 30 days. | |
| 649 | and put in Drive's trash, where they can be recovered for 30 days. | |

### `frontend/public/js/pages/potluck.js`

| Line | Current text | Your version |
|---|---|---|
| 27 | ({…} waiting on a sponsor) | |
| 32 | Loading the potluck | |
| 44 | Activities that need helpers at convention. Attendees tick the ones they would help run on their sheet; delegates need their sponsor's approval first. Give an activity a time and it is added to the schedule for you. | |
| 45 | they would help run on their sheet; delegates need their sponsor's | |
| 46 | approval first. Give an activity a time and it is added to the | |
| 47 | schedule for you. | |
| 59 | small muted photo-description | |
| 61 | When and where | |
| 70 | pill pill--done | |
| 101 | No activities yet | |
| 102 | Add the first one below. Attendees see it on their sheets as soon as it is added. | |
| 123 | Approved helpers for {…} | |
| 126 | Nobody is approved yet. {…} waiting on a sponsor. | |
| 127 | Nobody has signed up yet. | |
| 148 | What helpers will be doing, what to bring, who it suits. | |
| 172 | Shown to everyone choosing activities. | |
| 178 | Leave the date and times empty if it is not scheduled yet. | |
| 185 | Leave empty for no limit. A full activity stops taking picks. | |
| 191 | Untick to stop new picks. People who already picked it stay. | |
| 243 | Everyone who picked it is taken off it, and it comes off the schedule. {…} {…} picked it. | |
| 246 | Nobody has picked it. It comes off the schedule if it was on it. | |

### `frontend/public/js/pages/privacy.js`

| Line | Current text | Your version |
|---|---|---|
| 14 | state@uhsjcl.org | |
| 25 | The California Junior Classical League (CAJCL), a 501(c)(3) non-profit, collects a small amount of student information to run the State Convention, and deletes it afterward. This page says what, who sees it, and when it is deleted. | |
| 26 | collects a small amount of student information to run the State | |
| 27 | Convention, and deletes it afterward. This page says what, who sees | |
| 28 | it, and when it is deleted. | |
| 33 | Student: legal name, grade (6–12), chapter, Latin level, the activities, tests and contests chosen, and meal preference. No contact details of any kind. Your school's Latin teacher (the sponsor) enters these, or the student enters their own name, grade and Latin level with the join code on the sponsor's handout. If the sponsor does not approve that registration, everything entered is deleted. | |
| 34 | activities, tests and contests chosen, and meal preference. No | |
| 35 | contact details of any kind. Your school's Latin teacher (the | |
| 36 | sponsor) enters these, or the student enters their own name, grade | |
| 37 | and Latin level with the join code on the sponsor's handout. If the | |
| 38 | sponsor does not approve that registration, everything entered is | |
| 40 | Adults: name, email address, phone number and chaperone availability. Phone numbers are seen only by their own sponsor and the convention's Registration and Logistics Chairs. | |
| 41 | Phone numbers are seen only by their own sponsor and the convention's | |
| 42 | Registration and Logistics Chairs. | |
| 43 | Sponsors and convention chairs: the email address their sign-in codes are sent to. For a student who is a convention chair, this is the only email address we hold. | |
| 44 | are sent to. For a student who is a convention chair, this is the | |
| 45 | only email address we hold. | |
| 46 | Optional: photos a student uploads to the convention photo contest, with a caption, and sign-ups for Olympika events and activities. Location and camera data are removed from each photo before it is stored. | |
| 47 | with a caption, and sign-ups for Olympika events and activities. | |
| 48 | Location and camera data are removed from each photo before it is | |
| 50 | To keep the site secure: a scrambled copy of each login token, and a scrambled copy of the visitor's network address. We keep no readable record of either. | |
| 51 | scrambled copy of the visitor's network address. We keep no | |
| 52 | readable record of either. | |
| 54 | What we never collect | |
| 56 | Student email addresses (except a student convention chair's sign-in address), home street addresses, dates of birth, or Social Security numbers. | |
| 57 | address), home street addresses, dates of birth, or Social Security | |
| 59 | Credit or debit card numbers. Fees are paid by check. | |
| 60 | Health records. Medical forms and signed waivers stay on paper and are never scanned or uploaded. | |
| 61 | are never scanned or uploaded. | |
| 63 | Who can see it | |
| 65 | A chapter's sponsor sees that chapter and no other. | |
| 66 | The Convention Presidents and registration chairs see every chapter, in order to run registration. | |
| 67 | in order to run registration. | |
| 68 | Other chairs see only what their job needs: the Athletics Director sees Olympika entrants, and the Activities chair sees photos and the names of approved activity helpers. Contest judges see entries as “Entry N”, with no name or chapter. | |
| 69 | sees Olympika entrants, and the Activities chair sees photos and | |
| 70 | the names of approved activity helpers. Contest judges see entries | |
| 71 | as “Entry N”, with no name or chapter. | |
| 72 | The public sees only totals and the convention schedule, never names. | |
| 77 | Every connection is encrypted, and the database is encrypted where it is stored. | |
| 79 | Login tokens are stored only in scrambled form, and repeated wrong guesses lock the sign-in. | |
| 80 | guesses lock the sign-in. | |
| 81 | Sponsors and chairs also enter a code emailed to them when they sign in on a new browser. | |
| 82 | in on a new browser. | |
| 83 | Every change to a record is written to an audit log. | |
| 84 | We use these services to run the site: GitHub (the website), Modal (the server), Turso (the database) and Gmail (sign-in codes). The website's code is public; it contains no personal information or passwords. Write to us for the full list. | |
| 85 | (the server), Turso (the database) and Gmail (sign-in codes). The | |
| 86 | website's code is public; it contains no personal information or | |
| 87 | passwords. Write to us for the full list. | |
| 89 | We never sell or profile | |
| 91 | We never sell student data, show advertisements, or build marketing profiles. The site has no advertising or tracking code. | |
| 92 | profiles. The site has no advertising or tracking code. | |
| 96 | All names, contact details, uploaded files and photos are deleted on April 12, 2027, 30 days after the convention. We keep only the year, badge number, chapter, grade, Latin level and competition placements, with no names or contact details. A sponsor can delete a student's information sooner. Financial records are kept for the seven years required for non-profit tax purposes. | |
| 97 | April 12, 2027, 30 days after the convention. We keep only the year, | |
| 98 | badge number, chapter, grade, Latin level and competition | |
| 99 | placements, with no names or contact details. A sponsor can delete | |
| 100 | a student's information sooner. Financial records are kept for the | |
| 101 | seven years required for non-profit tax purposes. | |
| 103 | Parents and guardians | |
| 105 | You may ask to see, correct or delete your child's information at any time, through your child's sponsor or by writing to | |
| 106 | time, through your child's sponsor or by writing to | |
| 108 | . If we ever find that personal information has been exposed, we will tell the affected sponsors and families in writing within 30 days. | |
| 109 | tell the affected sponsors and families in writing within 30 days. | |
| 112 | Join your chapter | |
| 113 | Back to the welcome page | |

### `frontend/public/js/pages/resources.js`

| Line | Current text | Your version |
|---|---|---|
| 28 | Registration, fees, deadlines, activities and the schedule. | |
| 31 | The one-page summary sent to every sponsor. | |
| 34 | Contest rules and judging. | |
| 37 | Every attendee, on paper. Mailed with the chapter's check. | |
| 39 | Every student, on paper, signed by a parent. Coming soon. | |
| 42 | Hotels near University High School, with any group rates. | |
| 43 | CAJCL chapter database | |
| 45 | Sponsors start Convention registration here first. | |
| 58 | Practice buzzing on real questions, alone or against the clock. Built by the University High School JCL technology chairs, and hosted here. | |
| 59 | Built by the University High School JCL technology chairs, and | |
| 66 | Practising Latin inflections, Certamen-style. Drill endings at the speed a match actually moves. | |
| 67 | speed a match actually moves. | |
| 73 | Regular scrimmages against other California chapters. The fastest way to find out what a real match feels like before March. | |
| 74 | way to find out what a real match feels like before March. | |
| 84 | The convention's documents, and places to practise. Everything here is open to anybody, no login token needed. | |
| 85 | open to anybody, no login token needed. | |
| 89 | Links to the current versions. Print the Medical Form and the Waiver; they are signed by hand and mailed with your chapter's check. | |
| 90 | they are signed by hand and mailed with your chapter's check. | |
| 129 | More to come. If you have made something other chapters would use, or know of something that belongs here, write to | |
| 130 | know of something that belongs here, write to | |
| 131 | mailto:state@uhsjcl.org | |

### `frontend/public/js/pages/roster.js`

| Line | Current text | Your version |
|---|---|---|
| 40 | Loading the roster | |
| 53 | tr[data-id="{…}"] | |
| 55 | banner banner--info | |
| 57 | Not on this roster | |
| 58 | Person #{…} is not listed here. They may belong to another chapter, or be an administrator. | |
| 59 | another chapter, or be an administrator. | |
| 113 | banner banner--info | |
| 115 | Nobody can sign in to manage this chapter's roster or receive its invoice. | |
| 116 | or receive its invoice. | |
| 120 | Add the sponsor | |
| 127 | Use an existing sponsor | |
| 139 | Everyone this chapter is bringing. To change a form or paste a roster, sign in as the sponsor. | |
| 140 | roster, sign in as the sponsor. | |
| 141 | Students join with your chapter's join code and appear here once you approve them. You can also add people yourself, correct details, and tick each paper form as it comes back to you. | |
| 142 | once you approve them. You can also add people yourself, | |
| 143 | correct details, and tick each paper form as it comes | |
| 182 | Add one person | |
| 191 | Sign in as the sponsor | |
| 202 | Preview the packet | |
| 203 | This is a preview, not something to hand out. | |
| 204 | Login tokens are stored scrambled and cannot be read back, so the sheets will show blocks where the codes would be. | |
| 205 | back, so the sheets will show blocks where the codes | |
| 207 | To give somebody a working sheet, use Issue new codes and print from the screen that follows. | |
| 208 | and print from the screen that follows. | |
| 209 | Show the preview | |
| 217 | Issue new codes | |
| 251 | No delegates yet | |
| 252 | Print the join sheet above and hand it to every student who might come: they register themselves with the code, and you approve them here. Or paste a roster — any format works, a spreadsheet column, a numbered list, or one name per line. | |
| 253 | might come: they register themselves with the code, and you | |
| 254 | approve them here. Or paste a roster — any format works, | |
| 255 | a spreadsheet column, a numbered list, or one name per line. | |
| 257 | Paste your roster | |
| 272 | Waiting for approval ({…}) | |
| 274 | These students joined with your join code. Their registration is marked preliminary: it is not on your invoice and not in the totals until you approve it. Denying a student removes everything they entered. | |
| 275 | marked preliminary: it is not on your invoice and not in the totals | |
| 276 | until you approve it. Denying a student removes everything they | |
| 292 | display:flex; gap:.5rem; flex-wrap:wrap | |
| 306 | Students waiting for approval at {…} | |
| 313 | Approve all {…} students? | |
| 314 | They join your roster and your invoice. You can still cancel any of them afterwards. | |
| 315 | still cancel any of them afterwards. | |
| 316 | Approve them all | |
| 339 | Activities potluck: waiting for you ({…}) | |
| 341 | These students offered to help run an activity at convention. The Activities chair sees only the ones you approve. | |
| 342 | Activities chair sees only the ones you approve. | |
| 355 | display:flex; gap:.5rem; flex-wrap:wrap | |
| 364 | Potluck offers waiting at {…} | |
| 403 | Everything they entered is removed, and their login token stops working. This cannot be undone. | |
| 404 | working. This cannot be undone. | |
| 405 | If they still want to come they can join again with the code. | |
| 406 | Deny and remove | |
| 446 | Their login token does not change. | |
| 461 | That needs a name | |
| 462 | Leave at least a first or last name, then try again. | |
| 485 | Sign-in email for {…} | |
| 487 | Their sign-in codes go to this address. They have already used it, so check the new one with them first. | |
| 488 | so check the new one with them first. | |
| 489 | Their sign-in codes will go to this address. The first time they sign in they can still choose a different one. | |
| 490 | sign in they can still choose a different one. | |
| 507 | Close {…}'s form again? | |
| 508 | {…} will no longer be able to edit their own answers, the same as everybody else after the deadline. Everything they have already saved is kept. | |
| 509 | answers, the same as everybody else after the deadline. | |
| 510 | Everything they have already saved is kept. | |
| 526 | Waive {…}'s activity sheet? | |
| 527 | Require {…}'s activity sheet again? | |
| 529 | They count as complete once their waiver and medical are in. Those are safety documents and are still required. | |
| 530 | are safety documents and are still required. | |
| 531 | They are entered in nothing, so they will not appear on any proctor's sheet. | |
| 533 | They go back to needing a submitted activity sheet before they count as complete. | |
| 563 | Add one person to {…} | |
| 565 | This mints their login token, which you will see once on the next screen. Everything else about them — grade, Latin level, meal — they fill in themselves. | |
| 566 | the next screen. Everything else about them — grade, | |
| 567 | Latin level, meal — they fill in themselves. | |
| 572 | They are a | |
| 580 | That needs a name | |
| 581 | Give at least a first or last name, then try again. | |
| 601 | Give this to {…} with their sheet. | |
| 611 | Login token for {…} | |
| 614 | tabula__code mono | |
| 615 | This is the only time this code is shown, and nothing can recover it. {…} | |
| 619 | Print their sheet | |
| 633 | Back to the roster | |
| 653 | Chapters you cover: | |
| 683 | No other sponsors yet | |
| 684 | There is nobody at another chapter to share. Add this chapter's own sponsor instead. | |
| 685 | chapter's own sponsor instead. | |
| 702 | Their own chapter is {…}{…} | |
| 708 | Remove {…}'s access to {…}? | |
| 709 | They keep their own chapter and their login token. This only stops them seeing this one. | |
| 710 | only stops them seeing this one. | |
| 723 | Who else can act for {…}? | |
| 725 | For one person covering two chapters. They keep their own chapter, their own code, and their own number — this adds this chapter to what that code reaches. | |
| 726 | chapter, their own code, and their own number — this adds | |
| 727 | this chapter to what that code reaches. | |
| 730 | Already covering it | |
| 735 | Sponsors at other chapters. | |
| 736 | There is nobody else to add. | |
| 739 | "Covering while Ms Alvarez is on leave." Optional, and worth writing: access nobody can explain is access nobody dares remove. | |
| 740 | and worth writing: access nobody can explain is | |
| 741 | access nobody dares remove. | |
| 744 | Give them access | |
| 775 | Add the sponsor for {…} | |
| 777 | This creates their account and issues their login token. You will see the code once, on the next screen. | |
| 778 | You will see the code once, on the next screen. | |
| 785 | Their sign-in codes go here. | |
| 787 | For emergencies only. | |
| 789 | Create the account | |
| 794 | That needs a name | |
| 795 | Give the sponsor at least a first or last name, then try again. | |
| 814 | Send it with the email below, from state@uhsjcl.org. | |
| 831 | How many Certamen machines? Roughly when do you arrive? Anything the desk should know. | |
| 832 | Anything the desk should know. | |
| 843 | Read by the registration chairs and at the desk on the Friday. Not about any one person — for that, use their row. | |
| 844 | about any one person — for that, use their row. | |
| 847 | Save the note | |
| 857 | form-note form-note--unsaved | |
| 870 | Issue new codes | |
| 872 | Tick the people whose code has been lost, or who never received a sheet. Their old codes stop working at once and every device signed in with one is signed out, so leave everybody else alone. | |
| 873 | sheet. Their old codes stop working at once and every device signed | |
| 874 | in with one is signed out, so leave everybody else alone. | |
| 887 | Issue 1 new code | |
| 887 | Issue {…} new codes | |
| 904 | Issue new codes for {…} {…}? | |
| 910 | Their current codes stop working immediately. | |
| 911 | Issue the codes | |
| 926 | New login tokens | |
| 928 | One new login token | |
| 928 | {…} new login tokens | |
| 929 | This is the only time these are shown. Print the sheets now — nothing can recover a code after you leave this page. | |
| 930 | now — nothing can recover a code after you leave this page. | |
| 943 | Print these sheets | |
| 974 | Issue a new code for {…} | |
| 1025 | pill pill--done | |
| 1050 | pill pill--done | |
| 1093 | pill pill--done | |
| 1135 | Sign in as {…} | |
| 1136 | You will see exactly what they see, read-only, for thirty minutes. Both names appear in a banner on every page, and this is recorded in the log. | |
| 1137 | minutes. Both names appear in a banner on every page, and this is | |
| 1138 | recorded in the log. | |
| 1139 | Your own login token | |
| 1169 | display:flex; gap:.75rem; flex-wrap:wrap | |
| 1193 | display:inline-flex; gap:.35rem; align-items:center | |
| 1199 | display:flex; gap:.5rem; flex-wrap:wrap | |
| 1240 | Un-waive sheet | |
| 1281 | They can be restored later, and the roster keeps their row. | |
| 1282 | Leave them on | |
| 1308 | Issue a new code for {…}? | |
| 1309 | Their old code, and every device signed in with it, stop working immediately — so you will need to give them the new sheet. | |
| 1310 | immediately — so you will need to give them the new sheet. | |
| 1311 | Issue a new code | |
| 1317 | New code for {…} | |
| 1318 | New login token | |
| 1319 | tabula__code mono | |
| 1321 | This is the only time this code is shown. Print the new sheet now and give it to {…}. | |
| 1322 | give it to {…}. | |
| 1324 | Print their new sheet | |
| 1395 | The PDF did not build | |
| 1409 | The print window was blocked | |
| 1410 | Your browser stopped this page opening a new tab. Allow pop-ups for this site, then try again. | |
| 1411 | Allow pop-ups for this site, then try again. | |
| 1414 | <p style="font:14px system-ui;padding:2rem">Preparing…</p> | |

### `frontend/public/js/pages/schedule.js`

| Line | Current text | Your version |
|---|---|---|
| 56 | small muted photo-description | |
| 69 | Loading the schedule | |
| 78 | What happens at convention, and where. Times are California time. If something moves, this page is where it changes first. | |
| 79 | If something moves, this page is where it changes first. | |
| 89 | Search, like “Frisbee” or “Auditorium” | |
| 90 | Search the schedule | |
| 100 | Edit the schedule | |
| 118 | Nothing is scheduled yet | |
| 119 | The schedule is posted here as it is settled. Check back closer to convention. | |
| 125 | Nothing on the schedule mentions that. Clear the search to see all of it. | |
| 137 | pill pill--done | |
| 156 | Loading the schedule | |
| 164 | Edit the schedule | |
| 166 | Everything here is what delegates read on the Schedule page. Untick “Show on the schedule” to keep an entry back until it is ready. Heats and games the Athletics Director sets appear on their own; change those on the Athletics page. | |
| 167 | “Show on the schedule” to keep an entry back until it is ready. | |
| 168 | Heats and games the Athletics Director sets appear on their own; | |
| 169 | change those on the Athletics page. | |
| 179 | Nothing on the schedule | |
| 180 | Add the first entry below, like “Opening ceremony”. | |
| 204 | Set on the Potluck page | |
| 205 | Set on the Athletics page | |
| 235 | Anything delegates should know: what to bring, what to wear. | |
| 253 | Leave empty for a moment, like “Lights out”. | |
| 260 | Show on the schedule | |
| 262 | Untick to keep it as a draft only you can see. | |
| 264 | Add to the schedule | |
| 302 | It comes off the schedule at once, for everyone. | |

### `frontend/public/js/pages/signin.js`

| Line | Current text | Your version |
|---|---|---|
| 80 | code-box mono | |
| 132 | Your login token, thirteen characters | |
| 147 | Check that login token again. One character is not right. | |
| 168 | field field--wide | |
| 169 | Your login token | |
| 172 | On your registration sheet, or shown once when you joined your chapter. Case does not matter, and you can paste the whole thing into the first box. | |
| 173 | chapter. Case does not matter, and you can paste the whole thing | |
| 174 | into the first box. | |
| 186 | Scan the square code on your sheet with your phone camera and you will not need to type anything at all. | |
| 187 | will not need to type anything at all. | |
| 189 | Students and adults | |
| 191 | Your sponsor gives you your chapter's join code once your signed paper forms are turned in. | |
| 192 | paper forms are turned in. | |
| 193 | Join your chapter | |
| 194 | and you get a login token of your own. | |
| 196 | Lost your login token? | |
| 198 | Your sponsor can issue a new one. The old one stops working the moment they do. | |
| 199 | moment they do. | |
| 203 | Enter your login token. You will stay signed in on this device. | |
| 208 | Your login token comes by email from a Registration Chair, after your chapter has started Convention registration on the | |
| 209 | your chapter has started Convention registration on the | |
| 212 | and is confirmed in good standing. Questions about standing go to Ms. Masoni at | |
| 214 | mailto:treasurer@cajcl.org | |
| 217 | The email comes from | |
| 218 | state@uhsjcl.org | |
| 219 | within 24 hours of finishing that step. It holds your login token and your chapter's join code. If 24 hours have passed and nothing has arrived (check your spam folder first), write to | |
| 220 | and your chapter's join code. If 24 hours have passed and nothing | |
| 221 | has arrived (check your spam folder first), write to | |
| 222 | mailto:state@uhsjcl.org | |
| 225 | Each time you sign in on a new device we also email you a six-digit code from the same address. Add state@uhsjcl.org to your contacts, or ask your school to allow it, so the code is not filtered out. | |
| 226 | code from the same address. Add state@uhsjcl.org to your contacts, | |
| 227 | or ask your school to allow it, so the code is not filtered out. | |
| 230 | Using a shared computer? Sign out when you are finished. The button is in the bar at the top of every page. | |
| 231 | is in the bar at the top of every page. | |
| 233 | Convention President sign-in | |
| 263 | Convention President sign-in | |
| 265 | For the Convention Presidents, to set up the site each year: what the public sees, the host chapters, and the board. | |
| 266 | public sees, the host chapters, and the board. | |
| 268 | A six-digit code goes to the Convention Presidents' shared address (conventionpresident@cajcl.org). Everyone else signs in with their own login token. | |
| 269 | (conventionpresident@cajcl.org). Everyone else signs in with their | |
| 270 | own login token. | |
| 274 | Sign in with a login token | |

### `frontend/public/js/pages/sitepages.js`

| Line | Current text | Your version |
|---|---|---|
| 31 | Not published yet | |
| 34 | pill pill--done | |
| 40 | Loading the site pages | |
| 53 | Long pages — the hotel list, the white book, instructions — are written in Google Docs and shown on this site. Add a Doc's link here once. After that, edit the Doc and press Publish. | |
| 54 | in Google Docs and shown on this site. Add a Doc's link here once. | |
| 55 | After that, edit the Doc and press Publish. | |
| 77 | Not in the menu | |
| 93 | No pages yet | |
| 94 | Add the first one below. It appears on the site after you press Publish. | |
| 109 | Reads every Doc again (pictures included) and rebuilds the site. Do this after editing a Doc, or after adding, hiding or removing a page. Reading a Doc takes a few seconds, more with pictures. The change reaches the site a few minutes after that. | |
| 110 | this after editing a Doc, or after adding, hiding or removing a | |
| 111 | page. Reading a Doc takes a few seconds, more with pictures. The | |
| 112 | change reaches the site a few minutes after that. | |
| 115 | {…} {…} not been published yet. | |
| 119 | Publish the site | |
| 130 | {…} {…} could not be converted. The last good copy stays on the site. See Status below. | |
| 131 | converted. The last good copy stays on the site. See Status below. | |
| 140 | Watch the build | |
| 141 | — when it shows a green tick the change is live. | |
| 159 | Reading Doc {…} of {…}: {…} | |
| 172 | Starting the rebuild… | |
| 177 | Publishing did not finish | |
| 227 | Shown as the page's heading. The Doc does not need to repeat it. | |
| 230 | Open the Doc, click Share, and copy the link. Share the Doc with the CAJCL Drive account first (Viewer is enough); if it is not, Publish will say which address to share it with. | |
| 231 | Doc with the CAJCL Drive account first (Viewer is enough); | |
| 232 | if it is not, Publish will say which address to share it with. | |
| 236 | Changing this breaks any link to the old address. | |
| 237 | Leave empty to make it from the title. Lower-case letters, numbers and hyphens: the page will be at /p/this-name.html. | |
| 238 | numbers and hyphens: the page will be at /p/this-name.html. | |
| 242 | Show in the menu | |
| 244 | Untick to leave it out of the menu bar. It is still reachable from Resources and by its address. | |
| 245 | from Resources and by its address. | |
| 247 | A shorter name for the menu bar. Empty uses the title. | |
| 250 | Smaller numbers come first in the menu and on this list. Empty puts a new page last. | |
| 251 | Empty puts a new page last. | |
| 306 | It leaves the site the next time you press Publish. The Google Doc itself is not touched. | |
| 307 | itself is not touched. | |

### `frontend/public/js/pages/teams.js`

| Line | Current text | Your version |
|---|---|---|
| 30 | Loading team entries | |
| 47 | Kickball, Fugepilam and Ultimate Frisbee are entered by the chapter, not by individual delegates. Say how many teams you are bringing and the Athletics chair can build a bracket. | |
| 48 | not by individual delegates. Say how many teams you are bringing | |
| 49 | and the Athletics chair can build a bracket. | |
| 52 | Everything else — Chess, Track, tests, arts — each delegate enters on their own form. | |
| 53 | their own form. | |
| 81 | Team entries for this chapter | |
| 82 | No teams entered | |
| 84 | If your chapter is bringing a kickball, Fugepilam or Ultimate Frisbee team, enter it here so it can be scheduled. | |
| 85 | Frisbee team, enter it here so it can be scheduled. | |
| 86 | There are no chapter team events open at the moment. | |
| 98 | Enter a chapter team | |
| 100 | One entry per team. A chapter bringing two kickball teams enters Kickball twice, as A and B. | |
| 101 | teams enters Kickball twice, as A and B. | |
| 104 | A, B, and so on. Shown on the bracket. | |
| 106 | Anything the chair should know. Optional. | |
| 108 | Enter the team | |
| 128 | The chapter will not be scheduled for it. You can enter it again at any time before the deadline. | |
| 129 | at any time before the deadline. | |

### `frontend/public/js/pages/welcome.js`

| Line | Current text | Your version |
|---|---|---|
| 33 | Join your chapter | |
| 39 | [data-snapshot="venue"] | |
| 59 | waking waking--quiet | |
| 63 | Waking up the server, so these numbers may be a few days old… | |
| 81 | Showing the most recent published figures. | |

### `frontend/public/js/phones.js`

| Line | Current text | Your version |
|---|---|---|
| 32 | Nobody matches that. | |
| 53 | {…} more. Type more of the name or number. | |
| 68 | Sponsors, chaperones and SCL members. For emergencies; every search is logged. | |

### `frontend/public/js/potluck.js`

| Line | Current text | Your version |
|---|---|---|
| 47 | “{…}” and “{…}” are at the same time. | |
| 58 | {…} of {…} places left. | |
| 59 | All {…} places are taken. | |
| 86 | pill pill--done | |
| 89 | Waiting for your sponsor | |
| 131 | Your sponsor said no to this one. Tick it to ask again. | |
| 133 | Not taking more helpers. | |
| 143 | Tick any activity you would like to help run at convention. Your sponsor approves each one; until they do it shows as waiting. Choosing one is a promise to help, so only tick what you can do. | |
| 144 | Your sponsor approves each one; until they do it shows as waiting. | |
| 145 | Choosing one is a promise to help, so only tick what you can do. | |
| 146 | Tick any activity you would like to help run at convention. | |
| 148 | choices choices--two | |

### `frontend/public/js/ui.js`

| Line | Current text | Your version |
|---|---|---|
| 171 | field field--wide | |
| 260 | There are {…} things to fix | |
| 354 | table table--responsive | |
| 426 | You have {…}. Leave this page and lose them? | |
| 543 | That did not work | |

### `frontend/public/js/verify.js`

| Line | Current text | Your version |
|---|---|---|
| 51 | max-width:9rem;font-size:1.5rem;letter-spacing:0.2em | |
| 65 | The code is six digits. | |
| 87 | Remember this browser for 14 days | |
| 89 | Not on a shared or public computer. | |
| 92 | Send another code | |
| 99 | A new code was sent to {…}. | |
| 110 | Send the code | |
| 123 | A code was sent to {…}. | |
| 135 | This becomes the address your sign-in codes go to. The convention chairs are told about the change. | |
| 136 | chairs are told about the change. | |
| 145 | Check your email | |
| 147 | banner banner--info | |
| 150 | Enter the email address your sign-in codes should go to. | |
| 152 | We sent a six-digit code to {…}. It works for 10 minutes. | |
| 158 | Use a different email | |
| 164 | Nothing arrived? Check your spam folder. A school email filter may block it; you can use a different address this first time. | |
| 165 | may block it; you can use a different address this first time. | |
| 166 | Nothing arrived? Check your spam folder, or write to state@uhsjcl.org. | |
| 167 | state@uhsjcl.org. | |

