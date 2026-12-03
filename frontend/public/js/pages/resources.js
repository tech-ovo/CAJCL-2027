/* Resources — the convention's documents, practice tools, and places to find
 * other people practising.
 *
 * Everything here is OUTSIDE this site. That is the whole reason the page
 * exists: the links were accumulating in the navigation, where a Certamen
 * practice app sat beside Registration and Check-in as though it were another
 * piece of convention paperwork. One tab, set apart at the end of the row, is
 * the honest shape — these are things to go and do, not things to complete.
 *
 * It is public. A delegate who has not signed in, or a parent looking over a
 * shoulder in October, should be able to reach practice material without a
 * code.
 */

import { add, el, clear } from "../ui.js";
import { state } from "../main.js";

/* THE CONVENTION'S DOCUMENTS, as links to their living copies.
 *
 * The Convention Book, the Cover Letter, the Medical Form and the CAJCL
 * Waiver are Google Docs that keep being corrected; a PDF kept here would go
 * stale the first time one changed. So the site links to the originals and
 * keeps no copies. `href: null` is "not published yet". Change a link here
 * when CAJCL moves a document. */
export const DOCUMENTS = [
  { name: "Convention Book",
    href: "https://docs.google.com/document/d/1q5xBGyAozf3JtL6N8blXZFfsGHOnn_J1VQzP8TvCXeY/edit?usp=sharing",
    what: "Registration, fees, deadlines, activities and the schedule." },
  { name: "Cover Letter",
    href: "https://docs.google.com/document/d/1IvPRblu-lbXjq4N9SXLsH-VKvJdMO4rjHk1bVBRAwyM/edit?usp=sharing",
    what: "The one-page summary sent to every sponsor." },
  { name: "White Book",
    href: "https://www.cajcl.org/uploads/1/0/2/9/102953942/white_book_2026_updated.pdf",
    what: "Contest rules and judging." },
  { name: "Medical Form",
    href: "https://docs.google.com/document/d/15Jc5uGnH0xQ7MimOBaA_94qZ0w3N6nRTJMJ6z1nw6DI/edit?tab=t.luvfxdo5ghvv#heading=h.y34v4aw5j8i1",
    what: "Every attendee, on paper. Mailed with the chapter's check." },
  { name: "CAJCL Waiver", href: null,
    what: "Every student, on paper, signed by a parent. Coming soon." },
  { name: "Hotel information",
    href: "https://docs.google.com/document/d/1KFRwIat7SU7E4bZ84ZAnC0SmDp5Tikq9/edit?usp=sharing&ouid=101748031599437881606&rtpof=true&sd=true",
    what: "Hotels near University High School, with any group rates." },
  { name: "CAJCL chapter database",
    href: "https://n442.fmphost.com/fmi/webd#",
    what: "Sponsors start Convention registration here first." },
];

/* Ordered by how likely somebody is to want it, not alphabetically. The
 * Certamen arena is the thing this page is mostly visited for.
 *
 * `internal` links stay inside this site; the rest leave it, and say so. */
const RESOURCES = [
  {
    name: "Certamen Arena",
    where: "state.uhsjcl.org/certamen",
    href: "certamen/",
    internal: true,
    what: "Practice buzzing on real questions, alone or against the clock. "
        + "Built by the University High School JCL technology chairs, and "
        + "hosted here.",
  },
  {
    name: "Celerius",
    where: "timothychen.org",
    href: "https://timothychen.org/latin/celerius/",
    what: "Practising Latin inflections, Certamen-style. Drill endings at the "
        + "speed a match actually moves.",
  },
  {
    name: "CAJCL Certamen Scrimmages",
    where: "Discord",
    href: "https://discord.gg/cgkYcWYGYj",
    what: "Regular scrimmages against other California chapters. The fastest "
        + "way to find out what a real match feels like before March.",
  },
];

export async function resourcesPage(host) {
  clear(host);

  add(host,
    el("h1", {}, "Resources"),
    el("p", { class: "lede" },
      "The convention's documents, and places to practise. Everything here is "
      + "open to anybody, no login token needed."),

    el("h2", {}, "Documents"),
    el("p", { class: "small muted" },
      "Links to the current versions. Print the Medical Form and the Waiver; "
      + "they are signed by hand and mailed with your chapter's check."),
    el("div", { class: "resources" },
      ...DOCUMENTS.map((item) => item.href
        ? el("a", { class: "resource", href: item.href, target: "_blank",
                    rel: "noopener noreferrer" },
            el("span", { class: "resource__head" },
              el("span", { class: "resource__name" }, item.name)),
            el("span", { class: "resource__what" }, item.what))
        : el("div", { class: "resource" },
            el("span", { class: "resource__head" },
              el("span", { class: "resource__name" }, item.name),
              el("span", { class: "label" }, "Coming soon")),
            el("span", { class: "resource__what" }, item.what)))),

    el("h2", {}, "Practice"),

    el("div", { class: "resources" },
      ...RESOURCES.map((item) => el("a", {
        class: "resource",
        href: item.href,
        // External links open in a new tab so a half-finished form on this
        // site is not thrown away by following one. `noopener` because the
        // opened page must not get a handle on this one.
        target: item.internal ? null : "_blank",
        rel: item.internal ? null : "noopener noreferrer",
      },
        el("span", { class: "resource__head" },
          el("span", { class: "resource__name" }, item.name),
          el("span", { class: "label" }, item.where)),
        el("span", { class: "resource__what" }, item.what)))),

    // The long text pages from Google Docs (js/pages/sitepages.js), including
    // any left out of the menu bar. Absent until the build has written them.
    state.textPages.length ? el("section", {},
      el("h2", {}, "Convention information"),
      el("ul", {}, ...state.textPages.map((page) =>
        el("li", {}, el("a", { href: page.path }, page.title))))) : null,

    el("p", { class: "small muted" },
      "More to come. If you have made something other chapters would use, or "
      + "know of something that belongs here, write to ",
      el("a", { href: "mailto:state@uhsjcl.org" }, "state@uhsjcl.org"),
      "."));
}
