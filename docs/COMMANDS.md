# Commands

Run in **PowerShell**, in the `CAJCL-2027` folder, one line at a time.

## Save and publish your changes

```
git add -A
git commit -m "describe the change"
git push
```

## Check before pushing

```
python -m pytest backend/tests -q -p no:warnings
python scripts/check_query_plans.py
```

## Production

```
modal run backend/app.py::doctor
modal run backend/app.py::board --create-schools
modal run backend/app.py::board --new-codes
modal deploy backend/app.py
```

Drop the old Certamen accounts (once):

```
modal run backend/app.py::certamen_cleanup
```

Wipe the live database (deletes everything):

```
modal run --detach backend/app.py::setup --reset --no-seed
modal app logs cajcl-2027
```

## Apps Script (clasp), once

```
winget install OpenJS.NodeJS.LTS
```

Close PowerShell, open a new one, then:

```
npm install -g @google/clasp@2.4.2
clasp login
Get-Content $HOME\.clasprc.json
```

Copy everything that last command prints into GitHub → Settings → Secrets and
variables → Actions → New repository secret, named `CLASPRC_JSON`. Also add
`CLASP_SCRIPT_ID` and `CLASP_DEPLOYMENT_ID` (see `apps-script/README.md`). Then
GitHub → Actions → Deploy Apps Script → Run workflow.

```
$env:APPS_SCRIPT_URL = "paste the /exec URL"
$env:APPS_SCRIPT_KEY = "paste the SHARED_KEY"
python scripts/check_puppet.py
python scripts/check_puppet.py --send-test you@example.org
```

Never paste the URL or key into a file in this folder.

## Try the site on your computer

```
$env:CODE_PEPPER = "local"
python scripts/seed.py --db dev.db --reset
python -m uvicorn backend.api:app --port 8000
```

In a second PowerShell window:

```
python -m http.server 8080 --directory frontend/public
```

Open http://localhost:8080. Login tokens are in `demo-codes.txt`. Sponsor and
chair sign-in codes appear in the first window.

## Documents and text

```
python scripts/render_samples.py
```

`render_samples.py` writes every PDF and the welcome email to `samples\`.
`docs\TEXT.md` is their wording, written out by hand; update it when the
wording changes.

## Python packages, once

```
pip install -r backend/requirements.txt
pip install pytest httpx esprima fonttools brotli playwright modal
python -m playwright install chromium
```
