# The Apps Script puppet

The backend's hands inside Google. About 300 lines that will rarely change.

## Why it exists, and what it does now

Modal cannot act as a Google account without domain-wide delegation; an Apps
Script web app running *as* the convention account can. The script lives on
**state.uhsjcl@gmail.com**, is kept in step with this folder by
[clasp](https://github.com/google/clasp), and is deployed by
`.github/workflows/apps-script.yml` (see *Deploying from GitHub* below).

**Right now it only sends email** (`send`): the six-digit sign-in codes for
sponsors and chairs, and the alert to the Registration Chairs when a sponsor
changes their sign-in address the first time they sign in. Mail goes out from
the `state@uhsjcl.org` alias. Nothing else is sent automatically: the welcome
email with a sponsor's login token and the "your check arrived" email are
*drafted* by the site and sent by a chair by hand.

The Drive operations — `upload`, `fetch`, `list`, `mkdir`, `trash`, `convert` —
are still here and still tested, but **switched off**: no contest folder is set
on the Settings page, so nothing calls them. Where contest entries (due March 6)
and convention photos will be stored is undecided (see `docs/TODO.md`); student
uploads are not meant to live in anyone's personal Drive. The rest of this file
documents those operations for whoever turns them back on.

Every request carries an HMAC signature and a timestamp, and anything older
than five minutes is rejected. The signed string is
`ts.op.folderId.name.fileId`; `backend/lib/drive.py` and `backend/lib/mail.py`
build the same one.

`upload` files pre-convention contest entries under the contest root
(Settings → *Drive folder ID for contest entries*), one folder per contest and
then per chapter. `fetch` reads one back so a judge can see an entry through the
site without being shared the folder. Apps Script caps a request at about
50 MB, which is why the site caps an upload at 20 MB (base64 adds a third).

`convert` turns a Google Doc into a cleaned HTML file for the site's text pages
(`docs/PAGES.md`). The site build cleans the result again, so this pass is a
convenience, not the security boundary. After adding a permission to
`appsscript.json`, run `authorize` once from the editor to grant it.

`send` emails one message through GmailApp. The recipient is signed (as `name`)
and so is a SHA-256 of the message (as `fileId`). See *Email* below.

## Nothing on paper comes here

Waivers and medical forms are mailed with the chapter's check (Convention Book,
Step 4). Sponsors also upload scans to their chapter's folder under
`drive.forms_root`; the script makes those folders and shares them (`share`,
`unshare`, `count`) but never reads the files.

## Deploying from GitHub

`.github/workflows/apps-script.yml` runs `clasp push` and then updates the
existing web app deployment **in place** (same URL, new version) whenever
`apps-script/` changes on `main`, or from the Actions tab. One-time setup, on
any computer, signed in to state.uhsjcl@gmail.com:

1. `npm install -g @google/clasp@2.4.2`, then `clasp login` (opens a browser and
   writes `~/.clasprc.json`).
2. In the Apps Script editor: **Project Settings → Script ID**, and
   **Deploy → Manage deployments → (the web app) → Deployment ID**.
3. In GitHub → Settings → Secrets and variables → Actions, add
   `CLASPRC_JSON` (the whole contents of `~/.clasprc.json`), `CLASP_SCRIPT_ID`
   and `CLASP_DEPLOYMENT_ID`.
4. Actions → **Deploy Apps Script** → Run workflow. Then
   `python scripts/check_puppet.py` prints the version now running.

If `appsscript.json` gains a scope, someone must still open the editor once and
run `authorize`: no workflow can click "Allow".

## Keeping this file and the live script in step

The copy here is synchronised with [clasp](https://github.com/google/clasp):

```
npm install -g @google/clasp
clasp login
clasp clone <scriptId>     # once
clasp pull                 # after editing in the web UI
clasp push                 # after editing here
```

`.clasprc.json` is gitignored because it holds OAuth credentials. `.clasp.json`
holds only the script ID and is safe to commit — copy `.clasp.json.example`.

A future commissioner who never touches a terminal can edit in the Apps Script
web UI and treat this copy as documentation and disaster recovery. If the two
drift, the web UI is the one that is running.

## Setup, start to finish

About an hour the first time. Do every step signed in as **the Google account
that owns the Drive** the entries should live in (the convention Workspace
account). The script runs *as that account*, so the folder and the script must
belong to the same one.

### 1. Make the contest folder

1. In Google Drive, create a folder, e.g. **CAJCL 2027 — Contest entries**.
   Nothing else goes in it, and it is **not** one of the per-school packet
   folders.
2. Open it. The address is `https://drive.google.com/drive/folders/<FOLDER ID>`.
   Copy the ID; it is needed in step 6.
3. Share it (Viewer) with the Academics and Awards chairs if they want to
   browse it directly. **Never share it with judges**: the subfolders are named
   after chapters and the files after students. The site creates the
   subfolders itself — one per contest, then one per chapter.

### 2. Create the script project

1. Go to <https://script.google.com> → **New project**. Rename it
   *CAJCL Drive puppet*.
2. Replace the contents of `Code.gs` with this repository's
   `apps-script/Code.gs`, exactly.
3. Project Settings (gear icon) → tick **Show "appsscript.json" manifest file
   in editor**. Back in the editor, replace `appsscript.json` with this
   repository's copy. It asks for the Drive scope only, runs as the deploying
   user, and allows anonymous callers — the HMAC signature is what keeps
   strangers out.
4. Project Settings → **Script Properties** → *Add script property*:
   - Property `SHARED_KEY`
   - Value: a long random string. Make one with
     `python -c "import secrets; print(secrets.token_hex(32))"`.
     Keep it; the same value goes into Modal in step 5. No spaces, no quotes.

(Or push with clasp instead of pasting — see *Keeping this file and the live
script in step* above. `.clasp.json` needs the script ID from Project
Settings → IDs, and clasp needs the Apps Script API turned on at
<https://script.google.com/home/usersettings>.)

### 3. Deploy it as a web app

1. **Deploy → New deployment**. Gear beside *Select type* → **Web app**.
2. Description: *v1*. **Execute as: Me**. **Who has access: Anyone**.
   If *Anyone* is not offered, the Workspace admin console forbids sharing
   outside the organisation; an admin has to allow it for this account
   (Admin console → Apps → Google Workspace → Drive and Docs → Sharing
   settings). *Anyone within cajcl.org* will not work — Modal is not signed in.
3. **Deploy**, then **Authorize access**, choose the account. Google warns the
   app is unverified: **Advanced → Go to CAJCL Drive puppet (unsafe) → Allow**.
   It is your own script asking for your own Drive.
4. Copy the **Web app URL**. It ends in `/exec` (on Workspace it may look like
   `https://script.google.com/a/macros/cajcl.org/s/…/exec`; that is fine).

### 4. Check it from your laptop, before Modal is involved

From the repository root, with the URL, the key and the folder ID from above:

```bash
APPS_SCRIPT_URL="https://script.google.com/macros/s/…/exec" \
APPS_SCRIPT_KEY="the-shared-key" \
python -c "
from backend.lib.drive import client
d = client()
print(len(d.list('<FOLDER ID>')), 'entries')
print('puppet OK')
"
```

It only reads the folder: nothing is created. (An older version of this step
made a `_connection test` folder; it is safe to delete.) If it fails, see
*When it does not work* below.

### 5. Give the two values to Modal

The site reads `APPS_SCRIPT_URL` and `APPS_SCRIPT_KEY` from their own Modal
secret, `apps-script` (the database settings live in `cajcl-2027`). Both
secrets must exist, or every deploy fails.

- **Easiest:** modal.com → *Secrets* → `apps-script` → *Edit* → set both keys →
  save.
- **Or from a terminal:** the secret holds only these two, so
  `modal secret create apps-script APPS_SCRIPT_URL=… APPS_SCRIPT_KEY=… --force`
  is safe. Do **not** put them in `cajcl-2027` with `--force` — that replaces
  the whole database secret.

A running container keeps the secret it started with, so **deploy again**
(push to `main`, or `modal deploy backend/app.py`). Then
`modal run backend/app.py::doctor` should list both with their lengths.

### 6. Tell the site where the folder is

Migration 008 already sets **Drive folder ID for contest entries** to
`1Oh8odNUmX_yCxCjIl1zwuHIdqx8VWof1`. If the folder from step 1 is a different
one, sign in with an administrator code → **Settings → Values** → under
*Operations*, replace the ID → **Save settings**. That value, not the one in
the migration, is what the site uses once the database exists. While you are
there, set **Deadlines → Pre-convention contests due** to the date in the
Convention Book.

### 7. Try it for real

1. Sign in as a delegate → **Contests** → Digital Art/Poster → upload a small
   PNG. It should say *Entered*, and Drive should now hold
   `Digital Art/Poster / 07 <Chapter> / <Last>, <First>.png`.
2. Settings → Roles → give an adult the **Contest Judge** role. Sign in as them
   → **Judging** → the entry shows as *Entry N* with the picture. Hand in a
   score.
3. As an Academics chair → **Contest results** → the entry is ranked, with the
   delegate's name.
4. Back as the delegate, **Withdraw**. The file moves to Drive's trash (a
   30-day undo; nothing here ever deletes permanently).

### Changing the script later

**Deploy → Manage deployments → pencil → Version: New version → Deploy.** This
keeps the URL. **Deploy → New deployment** makes a *new* URL, and Modal keeps
calling the old one — see below. After any change, run step 4 again.

### Limits worth knowing

- One request can carry about 50 MB. The site caps a file at 20 MB because
  base64 adds a third.
- Apps Script runs about 30 requests at once per account. On the evening of
  the deadline a burst beyond that fails with "Drive refused the request";
  nothing is saved and the student simply tries again.
- A signed request is good for five minutes, so a clock far out on the
  calling machine is refused.

### When it does not work

| The site or step 4 says | It means |
|---|---|
| "not switched on yet: the Drive connection is not configured" | `APPS_SCRIPT_URL` or `APPS_SCRIPT_KEY` is missing from the container. Step 5, then deploy. |
| "not switched on yet: no Drive folder is set" | Step 6. |
| "Drive refused the request: signature rejected" | The two keys differ — often a trailing space or newline in one of them. Or the calling clock is more than five minutes out. |
| "Drive refused the request: unknown op: fetch" | An older `Code.gs` is deployed. Paste the current one and publish a **new version**. |
| "Drive refused the request: … No item with the given ID" / "Access denied" | The folder ID is wrong, or the folder belongs to a different account from the one the script runs as. |
| "SHARED_KEY is not set" | Step 2.4 was skipped, or done in a different project. |
| "Drive did not answer (HTTP Error 401/403)" or "(Expecting value …)" | Google answered with a sign-in page instead of JSON: access is not *Anyone*, or the script needs authorising again (open the editor, run any function, accept). |
| Uploads worked yesterday and fail today | Someone used *New deployment*. Put the new URL in the Modal secret and deploy, or go back to the old deployment. |

## Email (sign-in codes)

The site emails a six-digit code whenever a sponsor or chair signs in on a
browser that has not been remembered (`backend/lib/twofactor.py`). **Until
email works, sponsors and chairs cannot sign in**, so do this before turning
registration on. If email breaks during registration, a Convention President
can untick **Settings → Operations → Email sign-in codes to sponsors and
chairs**; sign-in then needs the login token only.

1. **Which account sends.** Mail goes out from `state@uhsjcl.org`, which must
   be either the address of the account that deploys the script, or a verified
   *Send mail as* alias of it (Gmail → Settings → Accounts → *Send mail as*).
   Open the editor, run `authorize`, and read the log: it prints the account
   and its aliases. Any other account is refused with "Invalid argument: from".
   - **Same account as the Drive puppet:** nothing more to deploy. Redeploy
     the puppet as a new version (it now asks for Gmail permission, so run
     `authorize` first).
   - **A different account has the alias:** make a second Apps Script project
     *from that account* with the same `Code.gs` and `appsscript.json`, its
     own `SHARED_KEY`, and deploy it as a web app the same way. Put its URL
     and key in the `apps-script` Modal secret as `MAIL_SCRIPT_URL` and
     `MAIL_SCRIPT_KEY`. The site sends mail there and keeps using
     `APPS_SCRIPT_URL` for Drive.
2. **Test it** from the repository root:

   ```bash
   APPS_SCRIPT_URL="<the /exec URL>" APPS_SCRIPT_KEY="<the SHARED_KEY>" python scripts/check_puppet.py --send-test you@example.org
   ```

   In PowerShell, set them first: `$env:APPS_SCRIPT_URL = "..."` and
   `$env:APPS_SCRIPT_KEY = "..."`, then `python scripts/check_puppet.py --send-test you@example.org`.
   **Never paste the real URL or key into this file or any other committed
   file**: the repository is public.
   (or `MAIL_SCRIPT_URL`/`MAIL_SCRIPT_KEY` for a separate mail deployment).
   The email should arrive from `state@uhsjcl.org`. Then deploy Modal and run
   `modal run backend/app.py::doctor` to see the values the container has.
3. **Test a school filter.** Send the test to a sponsor at a large district
   (IUSD, LAUSD) before December 1; district filters are the likeliest reason
   a code never arrives. A sponsor whose code does not arrive can give a
   different address the first time they sign in, and the chairs are emailed
   about it.
4. **Limits.** Apps Script may send to 100 recipients a day from a consumer
   Gmail account and 1,500 from a Workspace account (Google's quota page; it
   resets 24 hours after the first send). Each sponsor or chair sign-in on a
   new browser is one email.

| Sending says | It means |
|---|---|
| "Invalid argument: from" | The deploying account is not `state@uhsjcl.org` and has no such alias. Step 1. |
| "unknown op: send" | An older `Code.gs` is deployed at that URL. Publish a new version. |
| "message does not match its signature" | `Code.gs` and `backend/lib/mail.py` disagree about the digest; deploy both from the same commit. |
| "Service invoked too many times for one day: email" | The daily quota above. |

## Deploying with clasp

clasp keeps this folder and the live script in step from a terminal. One-time
setup, signed in to the account that owns the script:

1. `npm install -g @google/clasp` (clasp 3 needs Node 22 or newer).
2. Turn on the Apps Script API: <https://script.google.com/home/usersettings>.
3. `clasp login` (opens a browser; writes `~/.clasprc.json`, never committed).
4. In `apps-script/`, copy `.clasp.json.example` to `.clasp.json` and paste the
   script ID (editor → Project Settings → IDs). For a separate mail
   deployment, keep its ID in a second checkout or swap the file; never
   commit a `.clasp.json` holding the wrong one.

Each change after that, from `apps-script/`:

```bash
clasp show-file-status             # should list only Code.gs and appsscript.json
clasp push                         # replaces the online files with these two
clasp list-deployments             # find the web app's deployment ID
clasp update-deployment <deploymentId> -d "what changed"   # new version, SAME URL
python ../scripts/check_puppet.py  # prints the VERSION now running
```

`clasp create-deployment` without `-i` makes a **new** deployment with a new
URL, which Modal is not calling. (clasp 2's `deploy -i` is clasp 3's
`update-deployment`.) If `appsscript.json` changed, `clasp push` asks before
overwriting the online manifest; answer yes, or use `clasp push --force`.
After a push adds a permission (this one adds Gmail and the account's own
address), open the editor once, run `authorize` and accept, then deploy.
`.claspignore` limits a push to the two files the script needs.

## The failure nobody notices

Re-deploying can mint a **new URL**, and the old one then fails silently. If
exports stop appearing in Drive, check this first. See `docs/RUNBOOK.md`.
