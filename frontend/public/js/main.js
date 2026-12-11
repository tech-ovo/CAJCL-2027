/* main.js — the shell: routing, session, banners, and sign-out.
 *
 * MAGIC LINKS
 *   The printed sheet carries a QR pointing at #/enter/DEL-K7M2N-9PQ4Z. The
 *   code travels in the URL FRAGMENT, never the query string, so it is never
 *   sent to a server, never lands in an access log, and never leaks through a
 *   Referer header. We read location.hash, exchange it for a session token, and
 *   immediately call history.replaceState() to strip it.
 *
 * SHARED DEVICES
 *   Sign-out is visible on every page, not buried in a menu, and it revokes the
 *   session server-side rather than only clearing localStorage.
 */

import * as api from "./api.js";
import { add, el, clear, button, unsavedWork,
         forgetGuards } from "./ui.js";
import { checkSymbolOk } from "./codes.js";

import { welcomePage } from "./pages/welcome.js";
import { signInPage, finishSignIn, presidentPage } from "./pages/signin.js";
import { waiverPage } from "./pages/waiver.js";
import { trustedTokens } from "./verify.js";
import { joinPage } from "./pages/join.js";
import { rosterPage } from "./pages/roster.js";
import { importPage } from "./pages/import.js";
import { resourcesPage } from "./pages/resources.js";
import { privacyPage } from "./pages/privacy.js";
import { teamsPage } from "./pages/teams.js";
import { activitySheetPage } from "./pages/activity.js";
import { adultSheetPage } from "./pages/adult.js";
import { invoicePage } from "./pages/invoice.js";
import { adminPage } from "./pages/admin.js";
import { auditPage } from "./pages/audit.js";
import { academicsPage } from "./pages/academics.js";
import { overviewPage } from "./pages/overview.js";
import { checkinPage } from "./pages/checkin.js";
import { accountPage } from "./pages/account.js";
import { contestsPage, chapterContestsPage,
         contestSubmissionsPage } from "./pages/contests.js";
import { judgingPage, contestResultsPage } from "./pages/judging.js";
import { photosPage, photoContestPage } from "./pages/photos.js";
import { potluckPage } from "./pages/potluck.js";
import { schedulePage, scheduleEditorPage } from "./pages/schedule.js";
import { olympikaPage } from "./pages/olympika.js";
import { certamenPage } from "./pages/certamen.js";
import { athleticsPage } from "./pages/athletics.js";
import { sitePagesPage } from "./pages/sitepages.js";
import { boardPage } from "./pages/board.js";
import { scansPage } from "./pages/scans.js";

export const state = {
  me: null,          // /auth/me, or null when signed out
  convention: {},    // public settings
  demoMode: false,
  textPages: [],     // /pages.json, written by the build; empty if there is none
};

const ROUTES = [
  [/^\/?$/,                      welcomePage,       { public: true }],
  [/^\/enter\/(.+)$/,            magicLink,         { public: true }],
  [/^\/sign-in$/,                signInPage,        { public: true }],
  [/^\/president$/,              presidentPage,     { public: true }],
  // A student joining a chapter with its join code. The QR on the sponsor's
  // handout opens #/join/<code>, so the code arrives already typed.
  [/^\/join(?:\/(.+))?$/,         joinPage,          { public: true }],
  [/^\/resources$/,              resourcesPage,     { public: true }],
  // What is collected, who sees it, when it is deleted. Linked from every footer.
  [/^\/privacy$/,                privacyPage,       { public: true }],
  // The CAJCL Student Waiver, filled in for this convention, to print.
  [/^\/waiver$/,                 waiverPage,        { public: true }],
  // Kept so an old link, a bookmark or a printed sheet still lands
  // somewhere. The arena is now reached from Resources.
  [/^\/certamen$/,               certamenPage,      { scope: "delegate" }],
  [/^\/account$/,                accountPage,       {}],
  [/^\/roster$/,                 rosterPage,        { scope: "sponsor" }],
  // A chair opening one chapter's roster. Same page, same endpoint -- the
  // server already accepts ?school_id for an administrative scope and refuses
  // it for everyone else, so this adds a route and no new authority.
  // `/person/N` is the audit log's way of pointing at one row: the roster opens
  // on that person and highlights them. A `#` inside the hash never worked --
  // the router matches the whole thing, so "#/roster/5#person-9" matched
  // nothing and landed on "not found".
  [/^\/roster\/(\d+)(?:\/person\/(\d+))?$/, rosterPage, { scope: "registration" }],
  [/^\/roster\/import$/,         importPage,        { scope: "sponsor" }],
  // A chair pasting for a chapter that cannot get its own spreadsheet in.
  // Same page and the same two endpoints, both of which already accept a
  // school_id from an administrative scope and refuse it from everyone else.
  [/^\/roster\/(\d+)\/import$/,   importPage,        { scope: "registration" }],
  [/^\/invoice$/,                invoicePage,       { scope: "sponsor" }],
  // A sponsor covering more than one chapter names the one they mean. See
  // migration 007; without it the roster switches chapter and the invoice
  // silently does not.
  [/^\/invoice\/(\d+)$/,          invoicePage,       { scope: "sponsor" }],
  // Chapter team entries. `chapter` is carried by a sponsor and by any
  // delegate the sponsor has made chapter leader, which is exactly who may
  // speak for a chapter about how many teams it is bringing.
  [/^\/teams$/,                  teamsPage,         { scope: ["chapter", "registration"] }],
  [/^\/teams\/(\d+)$/,            teamsPage,         { scope: "registration" }],
  [/^\/activity-sheet$/,         activitySheetPage, { scope: "delegate" }],
  // A sponsor or a chair filling in a delegate's form for them. Same page,
  // same rules; only the endpoint it reads and writes changes.
  [/^\/activity-sheet\/(\d+)$/,   activitySheetPage, { scope: ["sponsor", "registration"] }],
  [/^\/adult-sheet$/,            adultSheetPage,    {}],
  [/^\/overview$/,               overviewPage,      { scope: "registration" }],
  [/^\/check-in$/,               checkinPage,       { scope: "registration" }],
  // The Chapters page is part of Overview now; old links land there.
  [/^\/dashboard$/,              overviewPage,      { scope: "registration" }],
  // Each chapter's scanned-forms folder in Google Drive.
  [/^\/scanned-forms$/,          scansPage,         { scope: "registration" }],
  // Signup counts and announcements, for every board member.
  [/^\/board$/,                  boardPage,         { scope: ["board", "*", "registration", "academics"] }],
  [/^\/entries$/,                academicsPage,     { scope: ["academics", "awards"] }],
  // Pre-convention contests. A delegate enters their own; a chapter enters
  // Publicity, and a chair can open any chapter's page the way they open its
  // roster. Judging is for judges ONLY; the chairs read the results, with
  // names, and set the rules and how many places, but do not rank.
  [/^\/contests$/,               contestsPage,      { scope: "delegate" }],
  [/^\/chapter-contests$/,       chapterContestsPage, { scope: ["chapter", "registration", "academics"] }],
  [/^\/chapter-contests\/(\d+)$/, chapterContestsPage, { scope: ["registration", "academics"] }],
  [/^\/judging$/,                judgingPage,       { scope: "judge" }],
  [/^\/judging\/(\d+)$/,         judgingPage,       { scope: "judge" }],
  [/^\/contest-submissions$/,    contestSubmissionsPage, { scope: ["registration", "academics", "awards"] }],
  [/^\/contest-results$/,        contestResultsPage, { scope: ["academics", "awards"] }],
  [/^\/contest-results\/(\d+)(?:\/(rules))?$/, contestResultsPage, { scope: ["academics", "awards"] }],
  // The at-convention photo contest. Delegates send photos; the Activities
  // chair sees them all and runs the categories.
  [/^\/photos$/,                 photosPage,        { scope: "delegate" }],
  [/^\/photo-contest(?:\/(categories))?$/, photoContestPage, { scope: "activities" }],
  // The activities potluck. Attendees pick on their own sheets; the Activities
  // chair keeps the list of activities and sees who is helping.
  [/^\/potluck$/,                potluckPage,       { scope: "activities" }],
  // The convention schedule. Everybody reads it; the Logistics chair keeps it.
  [/^\/schedule$/,               schedulePage,      { public: true }],
  [/^\/schedule\/edit$/,         scheduleEditorPage, { scope: "logistics" }],
  // Olympika. Delegates sign up; the Athletics Director runs it.
  [/^\/olympika$/,               olympikaPage,      { scope: "delegate" }],
  [/^\/athletics(?:\/(\d+))?$/,  athleticsPage,     { scope: "athletics" }],
  // Long text pages written in Google Docs. The pages themselves are static
  // files (/p/<slug>.html, scripts/build_pages.py); this is where they are kept.
  [/^\/site-pages$/,             sitePagesPage,     { scope: ["registration", "academics"] }],
  [/^\/admin$/,                  adminPage,         { scope: "*" }],
  [/^\/audit$/,                  auditPage,         { scope: "*" }],
];

const appNode = () => document.getElementById("app");

/* The welcome page's markup lives in index.html, not in JavaScript, so that a
 * visitor arriving while Modal is cold sees a finished page rather than a
 * spinner -- and so scripts/build_snapshot.py has one place to write the
 * numbers into.
 *
 * The router clears #app before every render, which would destroy it. So the
 * original children are lifted into a fragment once, at boot, before anything
 * has had a chance to clear them, and welcomePage appends a fresh clone.
 * index.html stays the single source of truth and nothing is duplicated in JS.
 */
let snapshotTemplate = null;

function captureSnapshot() {
  // COPIES, and leaves the markup on screen.
  //
  // This used to move the children into the fragment, which emptied #app the
  // instant this module ran -- so a visitor saw the finished welcome page
  // painted, then watched it vanish and be replaced by "Waking up the
  // server…". The page they already had was the one they wanted.
  //
  // Leaving it in place means the only thing that ever replaces it is the
  // router, synchronously, with a clone of the same markup.
  snapshotTemplate = document.createDocumentFragment();
  for (const child of Array.from(appNode().childNodes)) {
    add(snapshotTemplate, child.cloneNode(true));
  }
}

export function snapshotMarkup() {
  return snapshotTemplate ? snapshotTemplate.cloneNode(true) : null;
}

/* ------------------------------------------------------------------------ */

async function boot() {
  // Before anything can clear #app.
  captureSnapshot();

  api.setUnauthorizedHandler(() => {
    api.token.clear();
    state.me = null;
  });

  // The banners as they were last time, drawn at once: on a repeat visit the
  // demo marker or an announcement then does not push the page down when the
  // server answers a moment later.
  try {
    const kept = JSON.parse(localStorage.getItem(BANNERS_KEY) || "null");
    if (kept) {
      state.demoMode = !!kept.demo;
      state.announcements = kept.announcements || [];
      renderBanners();
    }
  } catch (ignored) { /* nothing kept, or storage is off */ }

  // The static snapshot in index.html is already on screen. Replace it quietly
  // once the API answers, and leave it alone if the API never does.
  loadPublicFacts();
  loadTextPages();

  window.addEventListener("hashchange", route);
  registerWorker();
  await route();
}

/* sw.js keeps the bundle, fonts and images on the device (GitHub Pages only
 * lets a browser keep them ten minutes). Not on a local checkout, where the
 * files change with every edit. */
function registerWorker() {
  const local = location.hostname === "localhost" || location.hostname === "127.0.0.1";
  if (local || !("serviceWorker" in navigator)) return;
  navigator.serviceWorker.register("sw.js").catch(() => { /* just slower */ });
}

const BANNERS_KEY = "cajcl.banners";

function keepBanners() {
  try {
    localStorage.setItem(BANNERS_KEY, JSON.stringify({
      demo: state.demoMode, announcements: state.announcements || [] }));
  } catch (ignored) { /* storage is off */ }
}

async function loadPublicFacts() {
  try {
    const convention = await api.get("/public/convention");
    state.convention = convention;
    state.demoMode = !!convention.demo_mode;
    applySnapshot(convention);
  } catch (ignored) {
    /* The build-time snapshot stands. A visitor arriving at a cold site sees a
       complete page; they simply see slightly older numbers. */
  }
  renderBanners();
  loadAnnouncements();
}

/* The long text pages the build wrote (scripts/build_pages.py). A file on this
 * site, not an API call, so it works while the server is asleep. A site with no
 * such pages, or a local checkout that never ran the build, has no file; either
 * way the navigation simply has no extra links. */
async function loadTextPages() {
  try {
    const response = await fetch("pages.json", { cache: "no-cache" });
    if (!response.ok) return;
    const list = await response.json();
    if (Array.isArray(list)) {
      state.textPages = list;
      renderNav();
      // Resources lists them too; if it is what the visitor landed on, it was
      // drawn before the file arrived.
      if (location.hash === "#/resources") route();
    }
  } catch (ignored) { /* no pages; nothing to add */ }
}

export function applySnapshot(convention) {
  const set = (key, value) => {
    if (value === undefined || value === null || value === "") return;
    document.querySelectorAll(`[data-snapshot="${key}"]`)
      .forEach((node) => { node.textContent = value; });
  };
  set("theme_latin", convention["convention.theme_latin"]);
  set("theme_english", convention["convention.theme_english"]);
  set("theme_citation", convention["convention.theme_citation"]);
  set("masthead_line",
    `${convention["convention.ordinal"]} State Convention · ` +
    `${convention["convention.venue_name"]}`);
  set("heading",
    `The ${convention["convention.ordinal"]} California Junior Classical ` +
    `League State Convention`);
}

/* ------------------------------------------------------------------------ */

/* WHICH NAVIGATION IS CURRENT.
 *
 * Every page fetches, so `route()` sits at an `await` for as long as the
 * network takes. Click one tab and then another quickly and there are two of
 * these in flight; whichever finishes LAST wins the screen, which is not
 * necessarily the one that was clicked last. The nav highlight comes from
 * `location.hash` and is right, so the symptom is a page showing one tab's
 * contents under another tab's highlight.
 *
 * Two things fix it, and both are needed. `stale()` stops an overtaken
 * navigation from writing anything more itself; and each navigation renders
 * into its OWN container, so a page that is still fetching when a newer one
 * arrives finds its container detached and paints into nothing.
 */
let navigation = 0;

async function route() {
  const ticket = ++navigation;
  const stale = () => ticket !== navigation;
  const path = location.hash.replace(/^#/, "") || "/";

  for (const [pattern, page, options] of ROUTES) {
    const match = pattern.exec(path);
    if (!match) continue;

    if (!options.public) {
      await ensureSession();
      if (stale()) return;
      if (!state.me) { location.hash = "#/sign-in"; return; }

      // A student waiting for approval is told, the moment it happens, rather
      // than whenever they next sign in. Only for them: everyone else's answer
      // never changes while they are looking.
      if (state.me.approval === "pending") {
        await refreshApproval();
        if (stale()) return;
      }

      // THE NAV IS DRAWN FIRST, before anything can return early.
      //
      // It used to come after the scope check, so a signed-in person refused a
      // page was left looking at the SIGNED-OUT navigation — "Welcome" and
      // "Sign in" — with no way to reach anything and every reason to believe
      // signing in had failed.
      renderNav();

      // `scope` may be a list: some pages are open to more than one chair.
      // The server's guard already allows both; without this the route was
      // narrower than the endpoint, so an awards chair was refused a page the
      // API would happily have served them.
      const needed = [].concat(options.scope || []);
      if (needed.length && !needed.some(hasScope)) {
        renderBanners();
        renderNoAccess(needed.join(" or "));
        return;
      }
    } else if (api.token.get() && !state.me) {
      // No statusHost: this is a PUBLIC page and it is already readable. The
      // cold-start ladder clears whatever it is given before drawing itself,
      // so passing #app here blanked a finished welcome page to show a spinner
      // for a request the visitor did not ask for and does not need.
      await ensureSession({ quiet: true });
      if (stale()) return;
    }

    renderNav();
    renderBanners();

    // The page's own container, replaced wholesale on every navigation. A
    // slower page that resolves after this point is holding a node that is no
    // longer in the document, so its render is a no-op rather than a surprise.
    const host = el("div");
    clear(appNode());
    add(appNode(), host);
    // The page being replaced no longer answers for unsaved work. Its own
    // guard, if it had one, went with its DOM.
    forgetGuards();
    try {
      await page(host, match.slice(1));
    } catch (error) {
      if (!stale()) renderFailure(error);
    }
    return;
  }

  location.hash = "#/";
}

/* After a person saves their own sheet: ask again where their registration
 * stands, so the dot on the Registration tab changes without a reload. */
export async function refreshOwnStatus() {
  try {
    const fresh = await api.get("/auth/me");
    if (state.me && fresh && fresh.person_id === state.me.person_id) {
      state.me.registration_state = fresh.registration_state;
      state.me.registration_complete = fresh.registration_complete;
      state.me.olympika = fresh.olympika;
      renderNav();
    }
  } catch (ignored) { /* the dot stays as it was until the next page load */ }
}

async function refreshApproval() {
  try {
    const fresh = await api.get("/auth/me");
    if (state.me) state.me.approval = fresh.approval;
  } catch (ignored) { /* the banner just stays as it was */ }
}

async function ensureSession({ quiet = false } = {}) {
  if (state.me || !api.token.get()) return;
  try {
    state.me = await api.get("/auth/me",
                             quiet ? {} : { statusHost: appNode() });
    state.demoMode = !!state.me.demo_mode;
  } catch (error) {
    state.me = null;
    // Only a 401 means the session is over. A slow or unreachable server (a
    // cold start, a dropped connection) used to sign people out too, which is
    // why leaving the Certamen page could land on a signed-out site.
    if (error && error.status === 401) api.token.clear();
  }
}

/**
 * Take up a session the server has just handed us, without asking who it is.
 *
 * `/auth/redeem` and `/auth/impersonate` both return the same body `/auth/me`
 * would, so calling it afterwards is a second round trip for an answer already
 * in hand. On a cold container that is two waits where the person can only see
 * the second one, and it happens at the single worst moment: the very first
 * thing anybody does on the site.
 *
 * `sessions` is the one field not in that body. Only the account page wants it
 * and that page fetches /auth/me for itself.
 */
/**
 * Where somebody lands after signing in.
 *
 * NOT the welcome page. They have just typed a code or scanned a QR, which is
 * an act with an intention behind it, and the welcome page answers none of
 * them. A delegate wants their form; a sponsor wants their roster.
 *
 * Whatever this returns has to be a page that person can actually open, or the
 * router bounces them straight back to the sign-in screen.
 */
export function landingFor(person) {
  if (!person) return "#/";
  const scopes = person.scopes || [];
  const can = (scope) => scopes.includes("*") || scopes.includes(scope);

  // Their own form comes first, whatever else they do here. Matched on the
  // ROLE rather than the scope: `*` says yes to everything, and would send a
  // delegate administrator to a sponsor's roster instead of their own sheet.
  const roles = person.roles || [];
  if (person.person_type === "delegate") return "#/activity-sheet";
  if (roles.includes("sponsor")) return "#/roster";
  // An adult administrator who is no chapter's sponsor -- the Convention
  // Presidents account above all -- has no form of their own to fill in.
  if (roles.includes("admin")) return "#/admin";
  if (person.person_type === "adult") return "#/adult-sheet";
  if (can("registration")) return "#/overview";
  return "#/";
}

/**
 * Does this person hold a role BY NAME, rather than a scope that covers it?
 *
 * `hasScope` answers "may they", and `*` says yes to everything — right for
 * authorisation, wrong for navigation. An administrator may open any roster;
 * that does not make their own chapter's roster their job. The sponsor still
 * runs the chapter, and a chair who needs to change something signs in as
 * them from Chapters, which the audit log records.
 */
export function holdsRole(role) {
  return !!state.me && (state.me.roles || []).includes(role);
}

export function adopt(person) {
  state.me = person || null;
  state.demoMode = !!(person && person.demo_mode);
}

export function hasScope(scope) {
  if (!state.me) return false;
  const scopes = state.me.scopes || [];
  return scopes.includes("*") || scopes.includes(scope);
}

/* ------------------------------------------------------------------------ */

async function magicLink(host, [raw]) {
  const code = decodeURIComponent(raw);

  // Strip the credential from the address bar before anything else, so it does
  // not survive in history, a screenshot, or a shared tab.
  history.replaceState(null, "", location.pathname + location.search + "#/");

  add(host, el("p", { class: "label" }, "Signing you in"));

  if (!checkSymbolOk(code)) {
    add(host, el("div", { class: "waking waking--failed" },
      el("p", { class: "label label--ink" }, "That code did not scan cleanly"),
      el("p", {}, "Try scanning again, or type the code from your sheet."),
      el("a", { class: "btn", href: "#/sign-in" }, "Type it instead")));
    return;
  }

  try {
    const result = await api.post("/auth/redeem",
      { code, via_magic_link: true, trusted: trustedTokens() }, { statusHost: host });
    // A scanned QR is even more purposeful than a typed code: somebody has
    // their sheet in their hand, so it lands where a typed one does.
    clear(host);
    await finishSignIn(host, result);
  } catch (error) {
    clear(host);
    add(host, el("div", { class: "waking waking--failed" },
      el("p", { class: "label label--ink" }, "That code did not work"),
      el("p", {}, error.message),
      el("a", { class: "btn", href: "#/sign-in" }, "Type your code instead")));
  }
}

/* ------------------------------------------------------------------------ */

/* The theme toggle.
 *
 * ONE ICON, NO LABEL, at the far end of the nav. It is the only control on the
 * site that changes nothing about the convention, so it sits apart from
 * everything that does and never competes for the eye.
 *
 * Three states, two of them reachable from here. With nothing stored the site
 * follows the operating system, which is what most people want and what they
 * get without ever finding this button. Pressing it writes an explicit choice
 * that then outlives their system switching over at sunset.
 *
 * The icon shows what you would GET, not what you are in: a moon means "go
 * dark". Showing the current state is the other convention and it is the one
 * people misread, because a button usually pictures its effect.
 */
function currentTheme() {
  const stored = safeRead();
  if (stored) return stored;
  return window.matchMedia
      && window.matchMedia("(prefers-color-scheme: dark)").matches
    ? "dark" : "light";
}

function safeRead() {
  try {
    const value = localStorage.getItem("theme");
    return value === "dark" || value === "light" ? value : null;
  } catch (error) {
    return null;                         // private mode, or storage blocked
  }
}

function themeToggle() {
  const dark = currentTheme() === "dark";
  const label = dark ? "Switch to light mode" : "Switch to dark mode";

  const svg = (paths) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    node.setAttribute("viewBox", "0 0 24 24");
    node.setAttribute("width", "18");
    node.setAttribute("height", "18");
    node.setAttribute("fill", "none");
    node.setAttribute("stroke", "currentColor");
    node.setAttribute("stroke-width", "1.7");
    node.setAttribute("stroke-linecap", "round");
    node.setAttribute("aria-hidden", "true");
    for (const d of paths) {
      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.setAttribute("d", d);
      node.appendChild(path);
    }
    return node;
  };

  // A sun to go back to light; a crescent to go dark.
  const sun = ["M12 4.5v-2", "M12 21.5v-2", "M4.5 12h-2", "M21.5 12h-2",
               "M6.7 6.7 5.3 5.3", "M18.7 18.7l-1.4-1.4",
               "M6.7 17.3l-1.4 1.4", "M18.7 5.3l-1.4 1.4",
               "M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9z"];
  const moon = ["M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"];

  const control = el("button", {
    type: "button",
    class: "nav__theme",
    "aria-label": label,
    title: label,
    onclick: () => {
      const next = currentTheme() === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      try {
        localStorage.setItem("theme", next);
      } catch (error) { /* the page still switches; it just will not persist */ }
      renderNav();
    },
  });
  control.appendChild(svg(dark ? sun : moon));
  return control;
}

function renderNav() {
  const nav = document.getElementById("nav");
  clear(nav);

  const link = (href, text) => {
    const a = el("a", { href }, text);
    if (location.hash === href) a.setAttribute("aria-current", "page");
    return a;
  };

  add(nav, link("#/", "Welcome"), link("#/schedule", "Schedule"));
  // Plain links to static pages, not routes: each is its own document.
  add(nav, ...state.textPages.filter((page) => page.show_in_nav).map(
    (page) => el("a", { href: page.path }, page.nav_label || page.title)));

  if (state.me) {
    /* TWO GROUPS, AND THE ORDER IS THE POINT.
     *
     * First what this person has to DO -- their own registration, their
     * chapter's roster. Then, set apart, what they can do because of a role
     * they hold. A convention president is a delegate with an activity sheet
     * to fill in like everybody else, and running the two together made their
     * own form the seventh item in a row of eight.
     */
    /* THEIR OWN REGISTRATION, MARKED WHEN IT IS NOT DONE.
     *
     * A tab that looks the same whether or not you have anything left to do
     * is a tab nobody opens twice. The marker is a dot and the word goes
     * semibold — never colour alone, which is the rule everywhere else here
     * too, and the dot carries a title for anyone hovering. */
    /* The dot: red while their sheet is not done; grey once it is and a scan
     * of a form is still to come (nothing for them to do but wait); none when
     * everything is in. A board member who is not attending has no
     * Registration tab at all. */
    const withDot = (anchor, kind, title) => {
      if (kind === "todo") anchor.classList.add("nav__todo");
      add(anchor, el("span", { class: kind === "todo" ? "nav__dot" : "nav__dot nav__dot--quiet",
                               title, "aria-hidden": "true" }),
          el("span", { class: "visually-hidden" }, ` — ${title.toLowerCase()}`));
      return anchor;
    };
    const ownLink = (href) => {
      const anchor = link(href, "Registration");
      const where = state.me.registration_state;
      if (where === "not_started" || where === "in_progress") {
        return withDot(anchor, "todo", "Not finished");
      }
      if (where === "forms_missing") return withDot(anchor, "quiet", "Waiting for your forms");
      return anchor;
    };
    const attending = state.me.attending !== false;

    if (state.me.person_type === "delegate") {
      if (attending) add(nav, ownLink("#/activity-sheet"));
      add(nav, link("#/contests", "Contests"));
      // Olympika appears once the Athletics Director opens an event, with a
      // dot until they have signed up for something.
      const olympika = state.me.olympika;
      if (olympika && olympika.open_events > 0) {
        const anchor = link("#/olympika", "Olympika");
        add(nav, olympika.signed_up ? anchor : withDot(anchor, "todo", "Sign-ups are open"));
      }
      add(nav, link("#/photos", "Photos"), link("certamen/", "Certamen"));
    } else if (state.me.person_type === "adult") {
      // NOT gated on scope. This used to be hidden from anyone holding `*`,
      // on the assumption that an administrator is not an attendee -- but a
      // sponsor with admin rights is very much attending, and their own form
      // sat there reading "Not yet" with no way to reach it.
      if (attending) add(nav, ownLink("#/adult-sheet"));
    }
    if (holdsRole("sponsor")) {
      add(nav, link("#/roster", "Roster"), link("#/invoice", "Invoice"));
    }
    // A chapter leader is a delegate whose one extra job is this page, so for
    // them it is the whole reason they were given the role.
    if (hasScope("chapter")) {
      add(nav, link("#/teams", "Chapter"));
      // A sponsor's chapter-wide contests page. A chapter leader already has
      // "Contests" for their own entries, so theirs is named for what it holds.
      add(nav, link("#/chapter-contests",
                    holdsRole("sponsor") ? "Contests" : "Publicity"));
    }

    const administrative = [];
    if (hasScope("registration")) {
      // "Overview", not "Registration". Almost every board member is a
      // STUDENT — a delegate at their own chapter who also holds a convention
      // role — so the personal link above already says Registration, and two
      // identical words in one nav bar is a coin toss. Its siblings are nouns
      // for what they show: Overview, Chapters, Check-in.
      administrative.push(["#/overview", "Overview"],
                          ["#/scanned-forms", "Scans"],
                          ["#/check-in", "Check-in"],
                          ["#/contest-submissions", "Submissions"]);
    }
    if (hasScope("academics") || hasScope("awards")) {
      administrative.push(["#/entries", "Entries"],
                          ["#/contest-results", "Results"]);
    }
    // By ROLE, not scope: `*` holds every scope, and an administrator is not
    // thereby a judge. The Contest Judge role is what makes somebody one.
    if (holdsRole("contest_judge")) {
      administrative.push(["#/judging", "Judging"]);
    }
    if (hasScope("activities")) {
      administrative.push(["#/photo-contest", "Photo contest"],
                          ["#/potluck", "Potluck"]);
    }
    if (hasScope("athletics")) {
      administrative.push(["#/athletics", "Athletics"]);
    }
    if (hasScope("logistics")) {
      administrative.push(["#/schedule/edit", "Schedule"]);
    }
    if (hasScope("registration") || hasScope("academics")) {
      administrative.push(["#/site-pages", "Pages"]);
    }
    // Every board member: how many chose each activity, and announcements.
    if (hasScope("board")) {
      administrative.push(["#/board", "Board"]);
    }
    if (hasScope("*")) {
      administrative.push(["#/admin", "Settings"], ["#/audit", "Log"]);
    }
    if (administrative.length) {
      add(nav, el("span", { class: "nav__divider", "aria-hidden": "true" }));
      // Italic as well as divided. On a phone the nav wraps, and the divider
      // can end up at the end of a line where it separates nothing.
      add(nav, ...administrative.map(([href, text]) => {
        const anchor = link(href, text);
        anchor.classList.add("nav__admin");
        return anchor;
      }));
    }

    /* RESOURCES, THE NAME, SIGN OUT AND THE THEME ICON TRAVEL TOGETHER.
     *
     * One element rather than four loose children, because a narrow screen
     * broke the group wherever it happened to run out of room — usually
     * leaving the theme icon alone on a line by itself, which read as a
     * mistake. Wrapped, they either all fit or all move.
     *
     * Resources is out here because everything it links to is somewhere else:
     * a practice app, a Discord server. It does not belong among the tabs
     * that are this person's work, where it read as another thing to
     * complete. */
    add(nav, el("span", { class: "nav__you" },
      link("#/resources", "Resources"),
      link("#/account", state.me.first_name || "Account"),
      // Visible on every page. Not in a menu. Assume shared devices.
      el("button", {
        class: "btn btn--small nav__signout", type: "button", onclick: signOut,
      }, "Sign out"),
      themeToggle()));
  } else {
    // Joining is how most students register, so it is in the bar, not only
    // behind a link on the sign-in page.
    add(nav, link("#/join", "Join"));
    add(nav, el("span", { class: "nav__you" },
      link("#/resources", "Resources"),
      link("#/sign-in", "Sign in"),
      themeToggle()));
  }
}

function signOut() {
  /* ASK FIRST IF THERE IS UNSAVED WORK.
   *
   * `guardUnsaved` catches a closing tab and a followed link. Sign-out is
   * neither — it throws the token away and re-renders — so a delegate could
   * sign out from the middle of a half-filled activity sheet, lose all of it,
   * and be told about it on their NEXT sign-in, when the draft was already
   * gone. The confirm is synchronous for the same reason it is in
   * `guardUnsaved`: this has to decide before it clears the token.
   */
  if (unsavedWork()
      && !window.confirm("You have unsaved answers.\n\n"
                         + "Sign out and lose them?")) {
    return;
  }

  /* INSTANT, AND THE ORDER IS THE POINT.
   *
   * Forget the session here first, then leave. The server call is fired and
   * NOT awaited: on a cold container it took several seconds, during which
   * somebody who had just asked to be signed out was still looking at their
   * own roster on a shared computer.
   *
   * Nothing is lost by not waiting. The token is already gone from this
   * browser, so this device cannot use it either way. The request revokes it
   * server-side so no OTHER device can — and if it never arrives, the session
   * expires on its own and they can sign out again from the account page.
   *
   * `keepalive` is what makes that true: the browser finishes the request even
   * though the page has already moved on.
   */
  api.token.clear();
  api.adminToken.clear();
  state.me = null;
  location.hash = "#/";
  route();

  api.post("/auth/logout", {}, { keepalive: true })
     .catch(() => { /* the token is gone from this browser regardless */ });
}

export async function endImpersonation() {
  try { await api.post("/auth/impersonate/end", {}); } catch (ignored) { /* ignore */ }
  const admin = api.adminToken.get();
  api.adminToken.clear();
  if (admin) api.token.set(admin); else api.token.clear();
  state.me = null;
  // Back to the chapter roster the Edit button was on, when there was one.
  let back = null;
  try {
    back = sessionStorage.getItem("impersonation.return");
    sessionStorage.removeItem("impersonation.return");
  } catch (ignored) { /* private mode */ }
  location.hash = back || "#/overview";
  await route();
}

/* ------------------------------------------------------------------------ */

function renderBanners() {
  const host = document.getElementById("banners");
  clear(host);

  // The demonstration-data marker. The demo is projected in a room full of
  // teachers; nobody should have to wonder whether these are real children.
  //
  // The wording is narrower than it was, and deliberately. Real board members
  // now have real accounts here, so "every name is invented" became false the
  // moment scripts/add_board.py first ran. The promise worth making is the one
  // about minors, and it is still true: no delegate, parent, or chapter on this
  // site is a real person.
  if (state.demoMode) {
    add(host, el("div", { class: "banner banner--demo" },
      el("span", { class: "banner__label" }, "Demonstration data"),
      el("span", {}, "Every chapter, delegate, and parent on this site is " +
                     "invented. No real student appears anywhere.")));
  }

  // A student who joined with the chapter's join code and has not been
  // approved. Nothing is blocked for them; this only says why they are not yet
  // counted.
  if (state.me && state.me.approval === "pending") {
    add(host, el("div", { class: "banner banner--info" },
      el("span", { class: "banner__label" }, "Preliminary"),
      el("span", {},
        "Finish your sheet. Your sponsor then checks it and approves your "
        + "registration.")));
  }

  const impersonation = state.me && state.me.impersonation;
  if (impersonation && impersonation.active) {
    add(host, el("div", { class: "banner banner--impersonating on-dark" },
      el("span", { class: "banner__label" },
        impersonation.can_write ? "Editing as another person" : "Viewing as another person"),
      el("span", {},
        `${impersonation.by} is ${impersonation.can_write ? "editing" : "viewing"} `
        + `the site as ${state.me.first_name} ${state.me.last_name}`
        + (impersonation.can_write ? ". Changes are saved as them." : ", read-only.")),
      button("Stop", { variant: "btn--small", onclick: endImpersonation })));
  }

  for (const announcement of state.announcements || []) {
    add(host, el("div", { class: `banner banner--${announcement.level}` },
      el("span", { class: "banner__label" },
        announcement.level === "critical" ? "Important" : "Notice"),
      el("span", {}, announcement.body_md)));
  }
}

/* The banners as an administrator just left them, from the list they edit:
 * a banner taken down disappears from their own page at once, without waiting
 * for the public list (cached for 30 seconds) to catch up. */
export function showAnnouncements(rows) {
  const now = new Date().toISOString();
  state.announcements = (rows || []).filter((row) => row.active
    && (!row.starts_at || row.starts_at <= now)
    && (!row.ends_at || row.ends_at > now));
  renderBanners();
  keepBanners();
}

async function loadAnnouncements() {
  // Two layers. The live value wins; the committed static file is what still
  // works with Modal completely down.
  let announcements = [];
  try {
    const body = await api.get("/public/announcements");
    announcements = body.announcements || [];
  } catch (ignored) {
    try {
      const response = await fetch("announcement.json", { cache: "no-cache" });
      if (response.ok) {
        const fallback = await response.json();
        if (fallback && fallback.active && fallback.body_md) announcements = [fallback];
      }
    } catch (ignored) { /* nothing to show */ }
  }
  state.announcements = announcements;
  renderBanners();
  keepBanners();
}

/* ------------------------------------------------------------------------ */

function renderNoAccess(scope) {
  clear(appNode());
  add(appNode(),
    el("h1", {}, "You do not have access to that page"),
    el("p", {}, "Your account cannot open this page. If it should, email "
              + "state@uhsjcl.org with the page you were trying to open."),
    el("div", { class: "btn-row" },
      el("a", { class: "btn btn--primary", href: landingFor(state.me) },
        "Go to your page"),
      el("a", { class: "btn", href: "#/" }, "Welcome page")));
}

function renderFailure(error) {
  clear(appNode());
  add(appNode(), 
    el("div", { class: "waking waking--failed" },
      el("p", { class: "label label--ink" }, "This page could not load"),
      el("p", {}, error && error.message ? error.message
        : "Something went wrong. Nothing you entered has been lost."),
      el("div", { class: "btn-row" },
        button("Try again", { variant: "btn--primary", onclick: () => route() }),
        el("a", { class: "btn", href: "#/" }, "Welcome page"))));
}

export { route };

boot();
