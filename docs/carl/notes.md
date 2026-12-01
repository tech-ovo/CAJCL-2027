- 2FA
- when it says that admin can click a button that sends an email, you can either do that with Google Apps Script and a professional HTML email template (Carl please figure out clasp) or just make a template that the admin pastes into an email send from state.uhsjcl@gmail.com
- Awards
    - create a table for scores, and list every score
    - easily input scores (i.e., create a Google Spreadsheet template and then allow uploading the sheet)
    - sponsors/delegates view scores later
    - print scores and convert to slideshow (talk to Bobby and presidents)
- *That's Entertainment* auditions and scheduling
- frontend for delegates
- print name tags, volunteer assignments
- lost and found
- feedback form
- registration guide
- ease of access
- update docs to remove anonymization

hm yeah perhaps a better, more durable option (if we don't want to touch the code at all) is like have a dedicated page called

```
/_admin/
```

with three options for what to show (maybe like 2FA-gated)

- `registration page`
- `Coming Soon page` (and options to edit that programmatically, cuz ideally this should be linked to the Turso/Modal instead of plain HTML... okay I think the coming soon page should be a lot more plain and simple like just an image + text, but idk... so that it's just as easy to customize as otherwise, like what if they want to advertise Ludi/Scram too)
- `Come Back Next Year page`

so basically on this page you can edit the contents of two other pages that aren't normally shown

- Automated email system
    - Admin can click buttons and send emails automatically
    - 2FA
    - from state@uhsjcl.org
    - set up a way for brian (and others) to send emails
- Update documentation
    - rewrite a bunch of docs
    - muth rewrites privacy policy so we do collect PII
    - make a robust system for managing and deleting PII
- Backend
    - create dashboards to upload olympika scoring
    - make it easy for future people to update a bunch of pages
    - That's Entertainment scheduling/judging
- Frontend
    - build frontend for delegates at convention
- Automated email system
    - yeah, but like more specifically, there's only one single template you need to be able to send (still has to be manually approved; all other emails should be written manually)
        - two weeks before the payment deadline of 2/13, send one email with
            - remind sponsors to get attendees to join (they can also manually create accounts for students and print out the login token)
            - remind sponsors to get attendees to fill out their activity sheet (`delegates who have not completed their activity sheet are:`)
            - tell sponsors that now might be a good time to lock their join code so that there are no surprises
                - random thing: make sure sponsors can see when each delegate joined, and sort by join date, so it's easy to catch bad actors
            - add real numbers, like `at this moment you have D delegates and A adults, so your cost is ...`
            - remind sponsors of the payment deadline on 2/13 (they can check the status of their payment on the website)
        - that being said, **confirm with reg chairs of what info is needed in the email before drafting (this function is low priority)**
    - yeah
    - well yes, but you need to tell GmailApp that you're sending from `state@uhsjcl.org` (and I set up that verified email address today rah)
    - no need for this... the only thing that you do need is a way to efficiently copy the email addresses of all sponsors of a given school
- Update documentation
    - yeah, and also like make sure the GitHub is oriented toward someone new... like there's no reason that the README should have `Start here`... no it should tell a new chair exactly what to do
    - yes, but Muth is rewriting both the privacy policy and waiver... and on that note make sure that there are easily accessible download links on the website itself
    - yes, but **confirm with reg chairs** about what we keep and what we save
- Backend
    - low priority
    - yep, and in particular make sure you're aware of my idea `future tech chairs can also upload files; these get saved in the Drive and trigger a rebuild, so they become static assets`
    - low priority
- Frontend
    - low priority (awaiting room assignments / final schedule anyway)
    - make sure to put up the dumb front page (and make it easy to add; see above)
    - you need to change a lot of the registration procedure, so I'd recommend starting with `Gemini, please make sure that the current process matches the convention book`
        - see the prompts I typed out earlier
    - you need to carefully review all the generated PDFs, like the join code PDF and the login token PDF (**show to reg chairs**)