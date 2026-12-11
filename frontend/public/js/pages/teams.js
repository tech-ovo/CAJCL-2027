/* Chapter team entries (the Olympika team sports) and the chapter's
 * activities potluck sign-ups.
 *
 * A CHAPTER ENTERS THESE, NOT A DELEGATE. That distinction is the whole reason
 * this page exists separately from the activity sheet. A delegate ticking
 * "Kickball" on their own form would tell the Athletics chair that one person
 * wants to play, which is not a team and cannot be scheduled against anything.
 * What the chair needs is "Pinnacle Bay is bringing two kickball teams", and
 * only somebody who speaks for the chapter can say that.
 *
 * So: the sponsor, or a delegate the sponsor has made chapter leader. Both
 * carry the `chapter` scope, and a registration chair can do it for them.
 *
 * The activity sheet already SHOWED these entries and could not create them —
 * `POST /sponsor/chapter-entries` existed, was tested, and had no caller.
 */

import * as api from "../api.js";
import { add, el, clear, button, table, field, input, select, loadingRows,
         emptyState, check, tell } from "../ui.js";
import { hasScope } from "../main.js";
import { whenText } from "../when.js";

export async function teamsPage(host, params = []) {
  // A chair opening one chapter's teams. A sponsor leaves it null and the
  // server uses their own school, exactly as the roster does.
  const schoolId = params[0] ? Number(params[0]) : null;
  const query = schoolId ? `?school_id=${schoolId}` : "";

  let data = null;
  let potluck = null;

  add(host, loadingRows(5, "Loading"));
  [data, potluck] = await Promise.all([
    api.get(`/sponsor/chapter-entries${query}`, { statusHost: host }),
    api.get(`/sponsor/potluck${query}`, { statusHost: host }),
  ]);
  render();

  async function reload() {
    [data, potluck] = await Promise.all([
      api.get(`/sponsor/chapter-entries${query}`),
      api.get(`/sponsor/potluck${query}`),
    ]);
    render();
  }

  function render() {
    clear(host);
    const entries = data.entries || [];
    const available = data.available || [];

    const sports = available.map((item) => item.name);
    add(host,
      el("h1", {}, "Teams and potluck"),
      hasScope("sponsor") || schoolId
        ? el("p", {}, el("a", { href: schoolId ? `#/roster/${schoolId}` : "#/roster" },
            "← Roster"))
        : null,
      el("h2", {}, "Team sports"),
      el("p", {},
        sports.length
          ? `${listOf(sports)} are entered by the chapter, not by each delegate. `
            + "Enter each team you are bringing so the Athletics Director can "
            + "schedule it."
          : "There are no chapter team events open at the moment."),

      available.length
        ? el("div", { class: "btn-row" },
            button("Enter team", {
              variant: "btn--primary",
              onclick: () => addEntry(available),
            }))
        : null,

      entries.length
        ? table([
            { key: "item_name", label: "Event" },
            // A chapter bringing two kickball teams needs to tell them apart
            // on a bracket, and "A" and "B" is what everybody already writes
            // on the sheet.
            { key: "team_label", label: "Team",
              render: (row) => el("span", { class: "mono" }, row.team_label) },
            { key: "notes", label: "Notes",
              render: (row) => row.notes || "—" },
            { key: "actions", label: "",
              render: (row) => button("Remove", {
                variant: "btn--small btn--quiet btn--danger",
                onclick: () => removeEntry(row),
              }) },
          ], entries, { caption: "Team entries for this chapter" })
        : available.length
          ? el("p", { class: "muted" }, "No teams entered yet.")
          : null,

      potluckSection());
  }

  /* The activities potluck: tick the activities the chapter will help run.
   * Saved as a whole list each time. */
  function potluckSection() {
    const activities = potluck.activities || [];
    const chosen = new Set(potluck.selected || []);
    const status = el("p", { class: "form-note", role: "status" });
    const boxes = activities.map((activity) => {
      const full = activity.spots_left === 0 && !chosen.has(activity.id);
      const box = el("input", { type: "checkbox", value: String(activity.id),
                                checked: chosen.has(activity.id),
                                disabled: full || (!activity.open && !chosen.has(activity.id)) });
      const details = [whenText(activity), activity.location].filter(Boolean).join(" · ");
      return { box, node: el("label", { class: "choice" }, box,
        el("span", {},
          el("strong", {}, activity.name),
          activity.description
            ? el("span", { class: "choice__why" }, activity.description) : null,
          details ? el("span", { class: "choice__why" }, details) : null,
          full ? el("span", { class: "choice__why" }, "Full") : null)) };
    });

    return el("section", { style: "margin-top:var(--space-7)" },
      el("h2", {}, "Activities potluck"),
      activities.length
        ? el("p", {}, "Tick the activities your chapter will help run at "
                    + "convention. The Activities Chairs will contact your "
                    + "sponsor with the details.")
        : el("p", { class: "muted" }, "No activities are asking for help yet."),
      ...boxes.map((b) => b.node),
      activities.length
        ? el("div", { class: "btn-row" },
            button("Save potluck sign-ups", {
              variant: "btn--primary",
              onclick: async () => {
                const ids = boxes.filter((b) => b.box.checked)
                  .map((b) => Number(b.box.value));
                try {
                  const result = await api.put("/sponsor/potluck", {
                    school_id: schoolId || undefined, activity_ids: ids });
                  potluck = result;
                  clear(status);
                  add(status, (result.warnings || []).length
                    ? `Saved. ${result.warnings.join(" ")}` : "Saved.");
                } catch (error) {
                  clear(status);
                  add(status, error.message);
                }
              },
            }),
            status)
        : null);
  }

  function listOf(names) {
    if (names.length < 2) return names.join("");
    return `${names.slice(0, -1).join(", ")}, and ${names[names.length - 1]}`;
  }

  async function addEntry(available) {
    const event = select(
      available.map((item) => [String(item.id), item.name]), { id: "team-item" });
    // "A" for the first, "B" for the second. Eight characters is enough for
    // anything anybody actually writes and short enough to fit a bracket.
    const label = input({ id: "team-label", value: "A", maxlength: "8" });
    const notes = input({ id: "team-notes" });

    const ok = await check({
      title: "Enter a chapter team",
      body: [
        el("p", {}, "One entry per team. A chapter bringing two basketball "
                  + "teams enters Basketball twice, as A and B."),
        field({ id: "team-item", label: "Event", control: event, wide: true }),
        field({ id: "team-label", label: "Team", control: label, wide: true,
                help: "A, B, and so on. Shown on the bracket." }),
        field({ id: "team-notes", label: "Notes", control: notes, wide: true,
                help: "Anything the chair should know. Optional." }),
      ],
      confirmLabel: "Enter team",
    });
    if (!ok) return;

    try {
      await api.post("/sponsor/chapter-entries", {
        school_id: schoolId || undefined,
        item_id: Number(event.value),
        team_label: label.value.trim() || "A",
        notes: notes.value.trim() || null,
      });
      await reload();
    } catch (error) {
      await tell({ body: error.message });
    }
  }

  async function removeEntry(row) {
    const ok = await check({
      title: `Remove ${row.item_name} team ${row.team_label}?`,
      body: "You can enter it again later.",
      confirmLabel: "Remove it", danger: true,
    });
    if (!ok) return;
    try {
      await api.del(`/sponsor/chapter-entries/${row.id}`);
      await reload();
    } catch (error) {
      await tell({ body: error.message });
    }
  }
}
