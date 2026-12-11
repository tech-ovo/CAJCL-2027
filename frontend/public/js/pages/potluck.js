/* The activities potluck, for the Activities Chairs.
 *
 *   #/potluck    the activities that need help, which chapters signed up for
 *                each (with their sponsors), and the form to add or change one
 *
 * An activity is a name, a blurb, and optionally a place, a time and how many
 * chapters are wanted. A chapter's sponsor or chapter leader signs the chapter
 * up on the Chapter page (migration 008).
 *
 * An activity with a time appears on the master schedule by itself.
 */

import * as api from "../api.js";
import { add, el, clear, table, field, input, button, errorSummary,
         emptyState, loadingRows, check, tell } from "../ui.js";
import { whenText } from "../when.js";

function errorsOf(error) {
  return error.errors && error.errors.length ? error.errors : [error.message];
}

function chaptersText(activity) {
  const wanted = activity.capacity === null ? "" : ` of ${activity.capacity}`;
  return `${activity.taken}${wanted}`;
}

export async function potluckPage(host) {
  add(host, loadingRows(6, "Loading the potluck"));
  const data = await api.get("/admin/potluck", { statusHost: host });
  clear(host);

  let editing = null;      // activity id being edited
  let pending = null;      // what was typed into a form that was refused
  let errors = [];
  let expanded = new Set();

  add(host,
    el("h1", {}, "Activities potluck"),
    el("p", { class: "lede" },
      "Activities that need help at convention. Sponsors and chapter leaders "
      + "sign their chapter up. Give an activity a time and it is added to the "
      + "schedule."));
  const body = el("div", {});
  add(host, body);
  draw();

  function draw() {
    clear(body);
    if (data.activities.length) {
      add(body, table([
        { key: "name", label: "Activity",
          render: (row) => el("span", {}, el("strong", {}, row.name),
            row.description
              ? el("span", { class: "small muted photo-description" }, row.description)
              : null) },
        { key: "when", label: "When and where",
          render: (row) => el("span", {},
            row.date ? whenText(row) : el("span", { class: "muted" }, "Not scheduled"),
            row.location
              ? el("span", { class: "small muted", style: "display:block" }, row.location)
              : null) },
        { key: "chapters", label: "Chapters", render: (row) => chaptersText(row) },
        { key: "open", label: "Sign-ups",
          render: (row) => row.open
            ? el("span", { class: "pill pill--done" }, "✓ Open")
            : el("span", { class: "pill" }, "Closed") },
        { key: "actions", label: "",
          render: (row) => el("div", { class: "btn-row" },
            button(expanded.has(row.id) ? "Hide chapters" : "Chapters", {
              variant: "btn--small",
              onclick: () => {
                if (expanded.has(row.id)) expanded.delete(row.id);
                else expanded.add(row.id);
                draw();
              },
            }),
            button(row.open ? "Close" : "Open", {
              variant: "btn--small btn--quiet",
              onclick: () => save(row, { open: !row.open }),
            }),
            button("Edit", {
              variant: "btn--small btn--quiet",
              onclick: () => { editing = row.id; pending = null; errors = []; draw();
                               scrollToForm(); },
            }),
            button("Delete", {
              variant: "btn--small btn--quiet btn--danger",
              onclick: () => remove(row),
            })) },
      ], data.activities, { caption: "Potluck activities" }));

      for (const activity of data.activities.filter((a) => expanded.has(a.id))) {
        add(body, chaptersPanel(activity));
      }
    } else {
      add(body, emptyState("No activities yet",
        "Add the first one below. Sponsors see it as soon as it is added."));
    }

    const current = data.activities.find((a) => a.id === editing) || null;
    add(body, form(current));
  }

  function chaptersPanel(activity) {
    const rows = activity.chapters || [];
    return el("section", { class: "panel", style: "margin-top:1rem" },
      el("h2", {}, `Helping with ${activity.name} (${rows.length})`),
      rows.length
        ? table([
            { key: "school_name", label: "Chapter" },
            { key: "sponsors", label: "Sponsors",
              render: (row) => row.sponsors || "—" },
          ], rows, { caption: `Chapters helping with ${activity.name}` })
        : el("p", { class: "muted" }, "No chapter has signed up yet."));
  }

  function scrollToForm() {
    const target = document.getElementById("potluck-form");
    if (target) target.scrollIntoView({ block: "start" });
  }

  function form(current) {
    const shown = pending || (current ? {
      name: current.name, description: current.description || "",
      location: current.location || "", date: current.date || "",
      start: current.start || "", end: current.end || "",
      capacity: current.capacity === null ? "" : String(current.capacity),
      open: current.open,
    } : { name: "", description: "", location: "", date: "", start: "", end: "",
          capacity: "", open: true });

    const name = input({ value: shown.name, maxlength: data.max_name,
                         placeholder: "Face painting" });
    const description = el("textarea", { rows: 3, maxlength: data.max_description,
      placeholder: "What the chapter will be doing, and what to bring." },
      shown.description);
    const place = input({ value: shown.location, maxlength: data.max_location,
                          placeholder: "Quad" });
    const date = input({ type: "date", value: shown.date });
    const start = input({ type: "time", value: shown.start });
    const end = input({ type: "time", value: shown.end });
    const capacity = input({ type: "number", min: "1", max: String(data.max_capacity),
                             value: shown.capacity, inputmode: "numeric" });
    const open = el("input", { type: "checkbox", checked: shown.open || null });

    const values = () => ({
      name: name.value, description: description.value, location: place.value,
      date: date.value, start: start.value, end: end.value,
      capacity: capacity.value, open: open.checked,
    });

    return el("section", { class: "form-section", id: "potluck-form" },
      el("h2", {}, current ? `Edit “${current.name}”` : "Add activity"),
      el("div", { class: "panel" },
        errorSummary(errors),
        field({ id: "potluck-name", label: "Name", required: true,
                control: name, wide: true }),
        field({ id: "potluck-description", label: "Blurb",
                help: "Shown to sponsors choosing activities.",
                control: description, wide: true }),
        field({ id: "potluck-location", label: "Where", control: place, wide: true }),
        el("div", { class: "grid" },
          el("div", { class: "span-4" },
            field({ id: "potluck-date", label: "Date",
                    help: "Leave the date and times empty if it is not scheduled yet.",
                    control: date })),
          el("div", { class: "span-4" },
            field({ id: "potluck-start", label: "Starts", control: start })),
          el("div", { class: "span-4" },
            field({ id: "potluck-end", label: "Ends", control: end }))),
        field({ id: "potluck-capacity", label: "Chapters wanted",
                help: "Leave empty for no limit.",
                control: capacity }),
        el("label", { class: "choice" }, open,
          el("span", {},
            el("span", { class: "choice__name" }, "Taking sign-ups"),
            el("span", { class: "choice__why" },
              "Untick to stop new sign-ups. Chapters already signed up stay."))),
        el("div", { class: "btn-row" },
          button(current ? "Save changes" : "Add activity", {
            variant: "btn--primary",
            onclick: () => (current ? save(current, values(), true) : create(values())),
          }),
          current ? button("Cancel", {
            variant: "btn--quiet",
            onclick: () => { editing = null; pending = null; errors = []; draw(); },
          }) : null)));
  }

  async function create(values) {
    try {
      const result = await api.post("/admin/potluck", values);
      data.activities.push(result.activity);
      data.activities.sort(compare);
      pending = null;
      errors = [];
      draw();
    } catch (error) {
      pending = values;
      errors = errorsOf(error);
      draw();
    }
  }

  async function save(row, payload, fromForm = false) {
    try {
      const result = await api.patch(`/admin/potluck/${row.id}`, payload);
      // The server's reply carries the activity and its chapters.
      Object.assign(row, result.activity);
      data.activities.sort(compare);
      editing = null;
      pending = null;
      errors = [];
      draw();
    } catch (error) {
      if (fromForm) {
        pending = payload;
        errors = errorsOf(error);
        draw();
      } else {
        await tell({ body: error.message });
      }
    }
  }

  async function remove(row) {
    const sure = await check({
      title: `Delete “${row.name}”?`,
      body: row.taken
        ? `${row.taken} chapter${row.taken === 1 ? " is" : "s are"} signed up and `
          + "will be taken off it. It also comes off the schedule."
        : "No chapter has signed up. It comes off the schedule if it was on it.",
      confirmLabel: "Delete activity",
      danger: true,
    });
    if (!sure) return;
    try {
      await api.del(`/admin/potluck/${row.id}`);
      data.activities = data.activities.filter((a) => a.id !== row.id);
      if (editing === row.id) editing = null;
      draw();
    } catch (error) {
      await tell({ body: error.message });
    }
  }

  /* The server's order: the chair's sort order, then name. A new or changed
   * activity is placed the same way so the table does not jump on reload. */
  function compare(a, b) {
    return (a.sort_order - b.sort_order)
      || String(a.name).toLowerCase().localeCompare(String(b.name).toLowerCase());
  }
}
