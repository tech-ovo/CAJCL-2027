/* The site-wide announcement banner: write one, take one down.
 *
 * Shared by Settings → Announcements and the Board page, so every board
 * member can post the "Certamen has moved to the gym" kind of notice.
 *
 * Nothing polls: a page already open changes the next time its reader moves
 * between pages, and the wording says so.
 */

import * as api from "./api.js";
import { add, el, clear, field, input, button, errorSummary, table,
         localDate } from "./ui.js";
import { showAnnouncements } from "./main.js";

export async function announcementsPanel(host) {
  const box = el("div");
  add(host, box);
  let message = null;
  let errors = [];
  await draw();

  async function draw() {
    const body = el("textarea", { id: "ann-body", placeholder:
      "Certamen has moved to the gym. Follow the signs from the quad." });
    const level = el("select", { id: "ann-level" },
      el("option", { value: "info" }, "Notice"),
      el("option", { value: "warning" }, "Important"),
      el("option", { value: "critical" }, "Urgent"));
    const until = input({ id: "ann-until", type: "date" });

    let existing = { announcements: [] };
    try {
      existing = await api.get("/admin/announcements");
      // After publishing or taking one down, this page's own banners match.
      if (message) showAnnouncements(existing.announcements);
    } catch (error) {
      errors = [error.message];
    }

    clear(box);
    add(box,
      message ? el("div", { class: "form-errors", role: "status" },
        el("h2", {}, message)) : null,
      errors.length ? errorSummary(errors) : null,
      el("section", { class: "panel" },
        el("h2", {}, "Put a banner on every page"),
        el("p", { class: "muted" },
          "For a schedule change, a room change, or anything that cannot wait. "
          + "Everyone sees it at the top of the next page they open."),
        field({ id: "ann-body", label: "What it should say", wide: true,
                required: true, control: body }),
        el("div", { class: "grid" },
          el("div", { class: "span-6" },
            field({ id: "ann-level", label: "How urgent", control: level })),
          el("div", { class: "span-6" },
            field({ id: "ann-until", label: "Take it down after",
                    help: "Optional. It disappears at the end of that day.",
                    control: until }))),
        el("div", { class: "btn-row" },
          button("Publish announcement", {
            variant: "btn--primary",
            onclick: async () => {
              errors = [];
              if (!body.value.trim()) {
                errors = ["Write the announcement first."];
                await draw();
                return;
              }
              try {
                await api.post("/admin/announcements", {
                  body_md: body.value, level: level.value, active: true,
                  ends_at: until.value || null });
                message = until.value
                  ? `Published. It comes down after ${until.value}.`
                  : "Published. It stays up until you take it down.";
              } catch (error) { errors = [error.message]; }
              await draw();
            },
          }))),
      el("p", { class: "small muted", style: "margin-top:var(--space-4)" },
        "If the server is down, edit ",
        el("a", {
          href: "https://github.com/tech-ovo/CAJCL-2027/edit/main/frontend/public/announcement.json",
          target: "_blank", rel: "noreferrer",
        }, "announcement.json"),
        " on GitHub and commit it."));

    if (existing.announcements.length) {
      add(box, el("h2", {}, "Recent announcements"),
        table([
          { key: "body_md", label: "Message" },
          { key: "level", label: "Level" },
          { key: "active", label: "Live",
            render: (row) => row.active
              ? el("span", { class: "pill pill--done" }, "On screen")
              : el("span", { class: "pill" }, "Down") },
          { key: "ends_at", label: "Comes down",
            render: (row) => row.ends_at ? localDate(row.ends_at) : "—" },
          { key: "created_at", label: "Created",
            render: (row) => localDate(row.created_at) },
          { key: "actions", label: "Actions",
            render: (row) => button(row.active ? "Take down" : "Put back up", {
              variant: row.active ? "btn--small btn--danger" : "btn--small",
              onclick: async () => {
                errors = [];
                try {
                  await api.post(`/admin/announcements/${row.id}/active`,
                                 { active: !row.active });
                  message = row.active
                    ? "Taken down. It is gone from every page."
                    : "Back up on every page.";
                } catch (error) { errors = [error.message]; }
                await draw();
              },
            }) },
        ], existing.announcements, { caption: "Announcements" }));
    }
  }
}
