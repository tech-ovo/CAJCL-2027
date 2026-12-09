/* The Board page: what delegates have signed up for, and the announcement
 * banner. For every board member (scope `board`). Counts only: no names and
 * no chapters, which is why everyone on the board may see it. */

import * as api from "../api.js";
import { add, el, clear, emptyState, loadingRows, localDate,
         richName } from "../ui.js";
import { announcementsPanel } from "../announcements.js";

export async function boardPage(host) {
  add(host, loadingRows(8, "Loading signups"));
  const data = await api.get("/board/signups", { statusHost: host });
  clear(host);

  const categories = [];
  for (const item of data.items) {
    let group = categories.find((c) => c.key === item.category_key);
    if (!group) {
      group = { key: item.category_key, name: item.category, items: [] };
      categories.push(group);
    }
    group.items.push(item);
  }

  add(host,
    el("h1", {}, "Signups"),
    el("p", { class: "lede" },
      "How many delegates have chosen each activity so far. Activity sheets "
      + "can change until "
      + (data.deadline ? localDate(data.deadline) : "the deadline")
      + ", so these are not final."),
    categories.length
      ? el("div", {}, ...categories.map((group) => el("section", { class: "board-group" },
          el("h2", {}, group.name),
          el("div", { class: "table-wrap" },
            el("table", { class: "table" },
              el("caption", { class: "visually-hidden" }, group.name),
              el("thead", {}, el("tr", {},
                el("th", { scope: "col" }, "Activity"),
                el("th", { scope: "col", class: "num" }, "MS"),
                el("th", { scope: "col", class: "num" }, "HS"),
                el("th", { scope: "col", class: "num" }, "Total"))),
              el("tbody", {}, ...group.items.map((item) => el("tr", {},
                el("td", {}, richName(item.name),
                  item.registration_scope === "chapter" && item.chapter_entries
                    ? el("span", { class: "small muted" },
                        ` · ${item.chapter_entries} chapter `
                        + (item.chapter_entries === 1 ? "entry" : "entries"))
                    : null),
                el("td", { class: "num" }, item.chosen_ms),
                el("td", { class: "num" }, item.chosen_hs),
                el("td", { class: "num" }, item.chosen)))))))))
      : emptyState("Nothing chosen yet",
                   "Counts appear as delegates fill in their activity sheets."),
    el("h2", { class: "section-gap" }, "Announcements"));

  await announcementsPanel(host);
}
