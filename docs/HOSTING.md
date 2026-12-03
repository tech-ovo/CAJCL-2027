# Hosting the static site: GitHub Pages and the alternatives

CAJCL decided (3 December 2026) to keep the code public, so the site stays on
**GitHub Pages**. This page is for the day that is reconsidered.

## What actually has to change

Only where the finished site is **uploaded**. Everything else stays as it is:

- The build runs in **GitHub Actions**, which works the same for a private
  repository (the free plan includes 2,000 minutes a month for private
  repositories; one build takes about 3 minutes).
- Every trigger keeps working: a push, the daily 14:00 UTC refresh, and the
  Publish / "Save and rebuild the site" buttons (they start the same workflow
  with `GITHUB_DISPATCH_TOKEN`).
- `scripts/build_site.py` already produces one folder, `_site/`, which any host
  can serve.

So rebuilding is already fully automated. Moving hosts means replacing the last
three steps of `.github/workflows/deploy.yml` (`configure-pages`,
`upload-pages-artifact`, `deploy-pages`) with one upload command, adding one
secret, and changing one DNS record. About half an hour, plus however long DNS
takes to update (minutes to a few hours).

**GitHub Pages itself needs a paid plan for a private repository** (GitHub Pro,
Team or Enterprise on the account that owns it). Everything below is free.

## The options

| | Free HTTPS on state.uhsjcl.org | Private repository | Verdict |
|---|---|---|---|
| **GitHub Pages** | Yes | Paid plan only | What we use now. |
| **Cloudflare Pages** | Yes | Yes | **Recommended** if we move. |
| **Netlify** | Yes | Yes | Fine as well. |
| **Surge** | **No** (HTTPS on a custom domain is the paid "Surge Plus") | Yes | Not suitable: sponsors type login tokens into this site, so it must be HTTPS. |

Check each provider's current free-plan terms before moving; they change.

## Cloudflare Pages, step by step

1. Cloudflare dashboard → **Workers & Pages → Create → Pages → Direct Upload**,
   name the project `cajcl-state`.
2. Create an API token with **Cloudflare Pages: Edit**. Add GitHub secrets
   `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`.
3. In `deploy.yml`, replace the three Pages steps (and the `pages` and
   `id-token` permissions and the `environment:` block) with:

   ```yaml
         - name: Upload to Cloudflare Pages
           env:
             CLOUDFLARE_API_TOKEN: ${{ secrets.CLOUDFLARE_API_TOKEN }}
             CLOUDFLARE_ACCOUNT_ID: ${{ secrets.CLOUDFLARE_ACCOUNT_ID }}
           run: npx --yes wrangler@3 pages deploy _site --project-name=cajcl-state --branch=main
   ```

4. Project → **Custom domains → state.uhsjcl.org**. Cloudflare shows the DNS
   record to set at uhsjcl.org's DNS provider (a CNAME to
   `cajcl-state.pages.dev`), replacing the one that points at GitHub.
5. Add `https://cajcl-state.pages.dev` to `ALLOWED_ORIGINS` in `backend/api.py`
   if you want that address to work too.

## Netlify, in short

Create a site with no Git connection, then `npx --yes netlify-cli deploy --prod
--dir _site --site $NETLIFY_SITE_ID` with `NETLIFY_AUTH_TOKEN` as a secret, and
point the CNAME at the Netlify address.
