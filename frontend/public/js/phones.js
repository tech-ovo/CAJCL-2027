/* Emergency phone lookup, for Registration and Logistics chairs.
 *
 * One box: a chapter, a person, or part of a phone number ("949 555" finds
 * "(949) 555-0101"). Adults only, sponsors first. No contact details are kept
 * for students -- those are on the paper medical forms.
 *
 * Collapsed by default: it is for the bad day, not the everyday. Every lookup
 * is written to the audit log.
 */

import * as api from "./api.js";
import { add, el, clear, table, field, input } from "./ui.js";

const KIND = { sponsor: "Sponsor", chaperone: "Chaperone", scl: "SCL", other: "Adult" };

export function phoneLookup() {
  const box = input({ id: "phone-q", type: "search", autocomplete: "off",
                      placeholder: "Chapter, name, or number" });
  const results = el("div", { "aria-live": "polite" });
  let timer = null;
  let latest = 0;

  async function search() {
    const q = box.value.trim();
    const mine = ++latest;
    if (q.length < 2) { clear(results); return; }
    clear(results);
    add(results, el("p", { class: "muted", role: "status" }, "Searching…"));
    try {
      const data = await api.get(`/admin/phones?q=${encodeURIComponent(q)}`);
      if (mine !== latest) return;   // a newer search has started
      clear(results);
      if (!data.results.length) {
        add(results, el("p", { class: "muted" }, "Nobody matches that."));
        return;
      }
      add(results, table([
        { key: "name", label: "Name",
          render: (r) => `${r.first_name} ${r.last_name}` },
        { key: "adult_type", label: "Role",
          render: (r) => r.board_title || KIND[r.adult_type] || "Adult" },
        { key: "school_name", label: "Chapter",
          render: (r) => r.school_city ? `${r.school_name} (${r.school_city})`
                                       : r.school_name },
        { key: "cell_phone", label: "Phone",
          render: (r) => r.cell_phone
            ? el("a", { href: `tel:${r.cell_phone.replace(/[^\d+]/g, "")}`,
                        class: "mono" }, r.cell_phone)
            : el("span", { class: "muted" }, "none on file") },
        { key: "email", label: "Email",
          render: (r) => r.email
            ? el("a", { href: `mailto:${r.email}` }, r.email) : "—" },
      ], data.results, { caption: "Phone numbers" }),
      data.more ? el("p", { class: "small muted" },
        `${data.more} more. Type more of the name or number.`) : null);
    } catch (error) {
      clear(results);
      add(results, el("p", { class: "muted" }, error.message));
    }
  }

  box.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(search, 250);
  });

  return el("details", { class: "panel", style: "margin-bottom:var(--space-6)" },
    el("summary", {}, el("span", { class: "label label--ink" }, "Phone lookup")),
    el("p", { class: "small muted" },
      "Sponsors, chaperones, and SCL members. For emergencies; every search is "
      + "logged."),
    field({ id: "phone-q", label: "Search", control: box }),
    results);
}
