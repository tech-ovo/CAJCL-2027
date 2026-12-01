-- Printed wording, brought in line with the 2027 Convention Book and the
-- terminology in CLAUDE.md:
--   * "login token", never "access code";
--   * waivers and medical forms are mailed on paper with the check and are
--     NEVER scanned to Drive (the old cover told sponsors to);
--   * a student gets the join code only AFTER their signed waiver and medical
--     form are in, so the join sheet no longer asks them to hand the forms in
--     afterwards;
--   * sponsors are told about the emailed sign-in code (migration 016).
--
-- These are the "Printed wording" documents chairs edit in Settings. Each
-- UPDATE applies only while the text is still the seeded default, so a
-- chair's own wording is never overwritten.

UPDATE documents
SET body_md = 'Your login token is printed above. Scan the square code with your phone camera, or type the token into **state.uhsjcl.org**.

**Keep this sheet.** Anyone holding it can sign in as you. If you lose it, ask your sponsor for a new login token — the old one stops working immediately.

Once you are signed in, complete your Student Activity Sheet. It asks for your grade, your Latin level, your meal preference, and the events you would like to enter. None of your event choices are binding; they let the Academics, Activities, and Athletics chairs plan.

Two forms are **not** online and must be signed on paper by you and a parent or guardian: the **Student Waiver** and the **Student Medical Form**. Your sponsor needs both.

If you have no access to a phone or computer at all, your sponsor can print a paper copy of this form and type your answers in for you. Please avoid this if you can: it is slow, and mistakes are harder to catch.',
    updated_at = strftime('%Y-%m-%dT%H:%M:%SZ','now')
WHERE key = 'packet_instructions'
  AND body_md = 'Your access code is printed above. Scan the square code with your phone camera, or type the code into **state.uhsjcl.org**.

**Keep this sheet.** Anyone holding it can sign in as you. If you lose it, ask your sponsor for a new code — the old one stops working immediately.

Once you are signed in, complete your Student Activity Sheet. It asks for your grade, your Latin level, your meal preference, and the events you would like to enter. None of your event choices are binding; they let the Academics, Activities, and Athletics chairs plan.

Three forms are **not** online and must be signed on paper: the student waiver, the student medical form, and — for adults — the adult medical form. Sign them by hand, with a parent or guardian signature where the form asks for one, and give them to your sponsor.

If you have no access to a phone or computer at all, your sponsor can print a paper copy of this form and type your answers in for you. Please avoid this if you can: it is slow, and mistakes are harder to catch.';

UPDATE documents
SET body_md = 'This packet contains one sheet per attendee. Each sheet carries that person''s login token, so hand each sheet only to the person named on it.

To finish your chapter''s registration:

1. Collect each student''s signed waiver and medical form, and each adult''s medical form.
2. Give each attendee their sheet once their forms are in.
3. Mark each form received in your roster on the site.
4. Mail the paper forms and your check to the address on the invoice.',
    updated_at = strftime('%Y-%m-%dT%H:%M:%SZ','now')
WHERE key = 'packet_cover'
  AND body_md = 'This packet contains one sheet per attendee. Each sheet carries that person''s access code, so hand each sheet only to the person named on it.

To finish your chapter''s registration:

1. Give every attendee their sheet.
2. Collect the signed waivers and medical forms.
3. Mark each form received in your roster on the site.
4. Scan the whole packet into your chapter''s Drive folder.
5. Mail the paper and your check to the address on the invoice.';

UPDATE documents
SET body_md = 'These three forms are **not** completed online. Print them, sign them by hand, and return them to your sponsor.

- **Student Waiver** — every delegate. Requires a parent or guardian signature.
- **Student Medical Form** — every delegate. Requires a parent or guardian signature.
- **Adult Medical Form** — every adult attending, including sponsors and chaperones.

Your sponsor collects them, marks them received in the roster, and mails the paper with the chapter''s check. They are never scanned or uploaded.

Legibility and signatures are checked at Friday check-in, so write clearly and do not leave a field blank.',
    updated_at = strftime('%Y-%m-%dT%H:%M:%SZ','now')
WHERE key = 'packet_paper_forms'
  AND body_md = 'These three forms are **not** completed online. Print them, sign them by hand, and return them to your sponsor.

- **Student Waiver** — every delegate. Requires a parent or guardian signature.
- **Student Medical Form** — every delegate. Requires a parent or guardian signature.
- **Adult Medical Form** — every adult attending, including sponsors and chaperones.

Your sponsor collects all three, marks them received in the roster, scans the packet into your chapter''s Drive folder, and mails the paper with the chapter''s check.

Legibility and signatures are checked at Friday check-in, so write clearly and do not leave a field blank.';

UPDATE documents
SET body_md = 'Your login token is printed above. Scan the square code with your phone camera, or type the token into **state.uhsjcl.org**.

**Keep this sheet.** Anyone holding it can sign in as you. If you lose it, ask your chapter''s sponsor for a new login token — the old one stops working immediately.

Once you are signed in, complete your **Adult Registration Form**. It asks for your contact details, your meal preference, how much Latin you know, and which jobs you are willing to help with over the weekend. Nothing there commits you to a role; it tells the chairs who they can ask.

One form is **not** online and must be signed on paper: the **Adult Medical Form**. Sign it by hand and give it to your chapter''s sponsor.',
    updated_at = strftime('%Y-%m-%dT%H:%M:%SZ','now')
WHERE key = 'packet_instructions_adult'
  AND body_md = 'Your access code is printed above. Scan the square code with your phone camera, or type the code into **state.uhsjcl.org**.

**Keep this sheet.** Anyone holding it can sign in as you. If you lose it, ask your chapter''s sponsor for a new code — the old one stops working immediately.

Once you are signed in, complete your **Adult Registration Form**. It asks for your contact details, your meal preference, how much Latin you know, and which jobs you are willing to help with over the weekend. Nothing there commits you to a role; it tells the chairs who they can ask.

One form is **not** online and must be signed on paper: the **Adult Medical Form**. Sign it by hand and give it to your chapter''s sponsor.';

UPDATE documents
SET body_md = 'Your login token is printed above. Scan the square code with your phone camera, or type the token into **state.uhsjcl.org**. On a new browser we also email a six-digit code to your address on file.

**Keep this sheet.** Anyone holding it can sign in as you, and your account can see and change your whole chapter. If you lose it, ask a convention chair for a new login token — the old one stops working immediately.

Signing in gives you your chapter''s roster, your invoice, and your chapter''s join code. To finish your chapter''s registration:

1. Collect each student''s signed waiver and medical form.
2. Only then give that student the join sheet (or their own sheet), and approve them on your roster once they have joined.
3. Complete your own **Adult Registration Form**, the same as any other adult.
4. Tick off each paper form in your roster as it arrives.
5. Mail the paper forms and your chapter''s check to the address on the invoice.

The **Adult Medical Form** applies to you as well as to your chaperones.',
    updated_at = strftime('%Y-%m-%dT%H:%M:%SZ','now')
WHERE key = 'packet_instructions_sponsor'
  AND body_md = 'Your access code is printed above. Scan the square code with your phone camera, or type the code into **state.uhsjcl.org**.

**Keep this sheet.** Anyone holding it can sign in as you, and your account can see and change your whole chapter. If you lose it, ask a convention chair for a new code — the old one stops working immediately.

Signing in gives you your chapter''s roster, your invoice, and this packet. To finish your chapter''s registration:

1. Give every attendee the sheet with their name on it.
2. Complete your own **Adult Registration Form**, the same as any other adult.
3. Collect the signed waivers and medical forms, and tick each one off in your roster as it arrives.
4. Scan the paper into your chapter''s Drive folder.
5. Mail the paper and your chapter''s check to the address on the invoice.

The **Adult Medical Form** applies to you as well as to your chaperones.';

UPDATE documents
SET body_md = 'The California Junior Classical League gathers each spring for two days of Certamen, competition, and ceremony. The 72nd State Convention will be held at University High School in Irvine.

Registration runs through your chapter''s sponsor. If you are a delegate, your sponsor will give you your chapter''s join code once your signed waiver and medical form are turned in.',
    updated_at = strftime('%Y-%m-%dT%H:%M:%SZ','now')
WHERE key = 'welcome_body'
  AND body_md = 'The California Junior Classical League gathers each spring for two days of Certamen, competition, and ceremony. The 72nd State Convention will be held at University High School in Irvine.

Registration runs through your chapter''s sponsor. If you are a delegate, your sponsor will give you a sheet with your access code on it.';

UPDATE documents
SET body_md = '1. Go to **state.uhsjcl.org** and choose **Join your chapter**, or scan the square code.

2. Type the **join code** above, then your name, grade and Latin level.

3. The site shows you your **login token** once. Write it down or take a screenshot: it is the only way back in, and your sponsor can issue a new one if you lose it.

4. Finish your Student Activity Sheet. You do not have to wait for your sponsor to approve you; until they do, your registration is marked **preliminary** and does not count toward your chapter''s total.',
    updated_at = strftime('%Y-%m-%dT%H:%M:%SZ','now')
WHERE key = 'join_instructions'
  AND body_md = '1. Go to **state.uhsjcl.org** and choose **Join your chapter**, or scan the square code.

2. Type the **join code** above, then your name, grade and Latin level.

3. The site shows you an **access code** once. Write it down or take a screenshot: it is the only way back in, and your sponsor can issue a new one if you lose it.

4. Finish your Student Activity Sheet. You do not have to wait for your sponsor to approve you; until they do, your registration is marked **preliminary** and does not count toward your chapter''s total.

5. Print, sign and return the paper forms in this packet to your sponsor: the student waiver and the student medical form. Both need a parent or guardian''s signature.';
