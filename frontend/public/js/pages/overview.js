/* The registration chair's one screen.
 *
 * Every chapter, who they are bringing, how far along they are, and what they
 * owe — plus the meal totals the caterer needs.
 *
 * ONE REQUEST, READING FIFTY ROWS. Every number here was counted inside the
 * transaction that changed it, so nothing is aggregated live. See migration
 * 012 for why that matters more than it sounds.
 *
 * The chapters table below the figures is the old Chapters page
 * (dashboard.js), embedded: payments, rosters, join codes, and new chapters.
 */

import * as api from "../api.js";
import { phoneLookup } from "../phones.js";
import { add, el, clear, money, loadingRows } from "../ui.js";
import { dashboardPage } from "./dashboard.js";

export async function overviewPage(host) {
  let data = null;

  add(host, loadingRows(10, "Counting"));
  data = await api.get("/admin/overview", { statusHost: host });
  render();

  function render() {
    clear(host);
    const t = data.totals;

    const table = el("div", {});
    add(host,
      el("h1", {}, "Overview"),
      phoneLookup(),
      headline(t),
      meals(t),
      table);
    dashboardPage(table, [], { embedded: true });
  }

  function headline(t) {
    const pair = (label, value, note) => el("div", { class: "stat" },
      el("span", { class: "stat__value" }, value),
      el("span", { class: "label" }, label),
      note ? el("span", { class: "small muted" }, note) : null);

    return el("div", { class: "stats" },
      pair("Chapters", t.chapters,
           progress(t.chapters_started, t.chapters, "have started")),
      // Split, because almost every question a chair is asked about numbers
      // is really about one level: how many tests to print at each level, how
      // many rooms, which Certamen bracket.
      pair("Delegates", t.delegates.toLocaleString("en-US"),
           `${t.delegates_ms} middle · ${t.delegates_hs} high`
           // Students who joined with a chapter's join code and are waiting on
           // their sponsor. Said beside the figure, never added into it.
           + (t.delegates_pending
              ? ` · ${t.delegates_pending} preliminary, not counted` : "")),
      pair("Adults", t.adults.toLocaleString("en-US"),
           `${t.sponsors} sponsors · ${t.chaperones} chaperones`),
      pair("Forms complete", `${t.complete}/${t.people}`,
           t.people ? `${Math.round(100 * t.complete / t.people)}%` : null),
      pair("Still owed", money(t.outstanding_cents),
           progress(t.chapters_paid, t.chapters, "settled")));
  }

  function progress(done, total, what) {
    if (!total) return null;
    return `${done} of ${total} ${what}`;
  }

  /* Meals get their own block because they answer one specific question, asked
   * by somebody who is not a registration chair, on a deadline that is not the
   * registration deadline. The caterer wants a number; the unanswered count is
   * the part the chairs have to chase. */
  /* The meal block ends one subject and the chapter table begins another.
   * Without this they ran together, and "Total attending" read as a heading
   * for the table under it. */
  function meals(t) {
    const known = t.meal_regular + t.meal_vegetarian + t.meal_gluten_free;
    const rows = [
      ["Regular", t.meal_regular],
      ["Vegetarian", t.meal_vegetarian],
      ["Gluten free", t.meal_gluten_free],
    ];

    return el("section", { style: "margin-bottom:var(--space-7)" },
      el("h2", {}, "Meals"),
      el("p", { class: "muted" },
        `${known.toLocaleString("en-US")} answered, `
        + `${t.meal_unanswered.toLocaleString("en-US")} still to come.`),

      el("div", { class: "totals" },
        ...rows.map(([label, count]) => el("div", { class: "totals__row" },
          el("span", {}, label),
          el("span", { class: "mono" },
            `${count}`,
            known ? el("span", { class: "small muted" },
                       `  ${Math.round(100 * count / known)}%`) : null))),
        el("div", { class: "totals__row" },
          el("span", {}, "Bringing their own",
            el("span", { class: "small muted" }, "  not catered")),
          el("span", { class: "mono" }, t.meal_none || 0)),
        el("div", { class: "totals__row" },
          el("span", {}, "Not answered yet"),
          el("span", { class: "mono" }, t.meal_unanswered)),
        el("div", { class: "totals__row totals__row--final" },
          el("span", {}, "Total attending"),
          el("span", { class: "mono" }, known + t.meal_unanswered))));
  }
}
