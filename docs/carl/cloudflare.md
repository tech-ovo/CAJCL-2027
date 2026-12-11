# Cloudflare in front of state.uhsjcl.org (not set up)

Status: explored December 11, 2026, not committed to. Nothing in the code
depends on it.

## What it would buy

GitHub Pages sends every file with `Cache-Control: max-age=600` and no way to
change it. With Cloudflare's free plan in front of it:

- **Expires / long cache headers** on the files that never change
  (`js/app.<hash>.js`, `fonts/*`, `img/*`): a year, set by one Cache Rule.
  This is the "Add Expires headers" and "Cache static content" suggestion.
- **Brotli** compression (smaller than the gzip Pages uses), automatic.
- Files served from a data centre near the visitor (Los Angeles), not GitHub's.
- A real `Content-Security-Policy` header with `frame-ancestors 'none'`,
  which a `<meta>` tag cannot set: it closes the one gap noted in
  `index.html` (the sign-in page could be framed). One Transform Rule.

It changes nothing about the API (Modal) or the database.

## What it costs

- Money: nothing (free plan).
- Your time: **about 45 minutes**, most of it copying DNS records carefully,
  plus waiting for the registrar to switch nameservers (usually under an hour,
  at most a day). The site keeps working during the switch.
- Risk: the free plan has to take over DNS for the **whole uhsjcl.org
  domain**, not just `state.` (moving one subdomain needs the $200/month
  Business plan). Every existing record (especially MX and TXT records for
  any `@uhsjcl.org` email) must be copied exactly, or mail for the domain can
  stop. Cloudflare imports them automatically; they need checking line by
  line before the switch.

## Steps

1. Create a free Cloudflare account (use the convention's Google account,
   state.uhsjcl@gmail.com, so it outlives this year's board).
2. **Add site** → `uhsjcl.org` → Free plan. Cloudflare scans the current DNS.
3. Compare its list with the registrar's DNS page, record by record. For
   every MX, TXT (SPF, DKIM, Google verification), and anything you do not
   recognise, set **DNS only** (grey cloud).
4. For `state` (a CNAME to `tech-ovo.github.io`): **Proxied** (orange cloud).
5. At the registrar, replace the two nameservers with the two Cloudflare
   gives. Wait for Cloudflare to say "Active".
6. **SSL/TLS** → mode **Full** (not "Flexible": that loops; not "Full
   (strict)": GitHub's certificate renewal can lag behind the proxy).
   **Edge Certificates** → Always Use HTTPS: on.
7. **Caching → Cache Rules** → one rule:
   - When: URI path matches `/js/app.*` OR starts with `/fonts/` OR starts
     with `/img/` (and the same under `/_admin/`).
   - Then: Eligible for cache; Edge TTL 1 year; Browser TTL 1 year.
   Everything else (index.html, config.js, announcement.json) keeps GitHub's
   ten minutes, so a deploy still shows within minutes and nothing needs
   purging.
8. **Rules → Transform Rules → Modify Response Header** → add
   `Content-Security-Policy: frame-ancestors 'none'` for `state.uhsjcl.org`.
9. Check: open the site, sign in, open a roster; in the browser's Network tab
   the bundle should show `cf-cache-status: HIT` on the second load.

## Undoing it

Put the registrar's original nameservers back. Within an hour the site is
served straight from GitHub again, as now.

## If it is set up

- `sw.js` can stay (it is harmless) or be removed.
- Note it in `docs/DEPLOY.md` and `docs/SECURITY.md` (the frame-ancestors gap
  is closed), and add Cloudflare to the list of services in `docs/PRIVACY.md`
  (it sees visitors' IP addresses, like GitHub does now).
