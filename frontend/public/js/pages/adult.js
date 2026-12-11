/* The Adult Registration Sheet.
 *
 * "Please sign up for at least two roles" is a WARNING, not a block. An adult
 * who ignores it can still submit -- some of them genuinely can only do one
 * thing, and refusing the form teaches them the site is broken.
 *
 * Roles needing Latin are shown DISABLED with the requirement stated, the same
 * treatment as an ineligible test, for the same reason.
 *
 * Some roles have choices under them (which days, indoors or outdoors, which
 * Certamen rounds), all ticked when the role is ticked; untick what does not
 * suit. Judging roles show their time from the Convention Book.
 */

import * as api from "../api.js";
import { add, el, clear, field, input, select, button, errorSummary,
         guardUnsaved, draft, richName, localDate } from "../ui.js";
import { refreshOwnStatus, state } from "../main.js";

// Last and never the default; see the note in activity.js.
const MEALS = [["", "Choose one"], ["regular", "Regular"],
               ["vegetarian", "Vegetarian"], ["gluten_free", "Gluten free"],
               ["none", "No meal — I am bringing my own"]];

/* The original four-level scale. Every current role needs either nothing or
 * advanced, but all four are here so a future chair can mark a role as needing
 * intermediate Latin from the dashboard without a schema change. */
const LATIN = [
  ["none", "None"],
  ["novice", "Novice"],
  ["intermediate", "Intermediate"],
  ["advanced", "Advanced"],
];

const TYPES = [
  ["sponsor", "Latin teacher or sponsor"],
  ["chaperone", "Parent or chaperone"],
  ["scl", "SCL"],
  ["other", "Other"],
];

export async function adultSheetPage(host) {
  let sheet = await api.get("/me/adult-sheet", { statusHost: host });
  let selected = new Set(sheet.selected);
  // The choices under each role: item id -> option ids.
  let opts = copyOptions(sheet.selected_options);
  let person = { ...sheet.person };
  // Approved by their sponsor: read-only for them, not for a chair editing
  // as them. Sponsors are never approved, so their own sheet never locks.
  const asThem = !!(state.me && state.me.impersonation && state.me.impersonation.active);
  const readOnly = () => sheet.locked || (sheet.approved && !asThem);
  /* A SPONSOR IS A LATIN TEACHER. Defaulting them to "None" made every one of
   * them correct the form, and the ones who did not were quietly excluded from
   * the roles that need Latin — Certamen moderating above all.
   *
   * A chaperone is a parent, and "None" is the right default for them.
   *
   * This is only the starting position of a control they can change. Nothing
   * downstream assumes it. */
  let knowledge = person.latin_knowledge
    || (person.adult_type === "sponsor" ? "advanced" : "none");
  let errors = [];
  let warnings = [];
  let saved = false;
  const countNotes = new Map();

  // Same idea as the activity sheet: compare against what the server sent, so
  // that changing something and changing it back counts as no change.
  let original = snapshot();
  let dirty = false;

  // Same safety net as the activity sheet: an adult filling this in on a phone
  // between classes should not lose it to a closed tab.
  const held = draft(`adult.${sheet.person.id}`);
  let restored = false;
  let submitButton = null;
  let unsavedNote = null;

  restoreDraft();
  // The server gated the roles on the Latin answer it has stored, which for a
  // sponsor who has never saved is nothing -- while the menu starts them at
  // Advanced. Gate on what the menu shows, so the two agree from the start.
  applyGates();
  render();
  guardUnsaved(() => dirty, "unsaved changes to your registration form");

  function restoreDraft() {
    const stored = held.read();
    if (!stored || !stored.value) return;
    if (stored.value.snapshot === original) { held.clear(); return; }

    const value = stored.value;
    person = { ...person, ...(value.person || {}) };
    knowledge = value.knowledge || knowledge;
    selected = new Set(value.selected || []);
    opts = copyOptions(value.opts);
    restored = true;
    dirty = true;
  }

  function refreshSubmit() {
    if (!submitButton) return;
    submitButton.disabled = readOnly() || !dirty;

    clear(unsavedNote);
    unsavedNote.className = "form-note";
    if (sheet.locked) {
      add(unsavedNote, "Forms are closed.");
    } else if (readOnly()) {
      add(unsavedNote, "Approved by your sponsor.");
    } else if (dirty) {
      unsavedNote.className = "form-note form-note--unsaved";
      add(unsavedNote, "Unsaved changes. Press Save.");
    } else if (sheet.status === "submitted") {
      add(unsavedNote, "Saved.");
    }
  }

  function snapshot() {
    return JSON.stringify({
      first: (person.first_name || "").trim(),
      last: (person.last_name || "").trim(),
      say: (person.pronunciation || "").trim(),
      email: person.email || "",
      cell_phone: person.cell_phone || "",
      adult_type: person.adult_type || "",
      meal: person.meal || "",
      availability_note: person.availability_note || "",
      knowledge,
      selected: [...selected].sort(),
      opts: Object.fromEntries(Object.entries(opts)
        .filter(([key]) => selected.has(Number(key)))
        .map(([key, list]) => [key, [...list].sort()])),
    });
  }

  function touch() {
    dirty = snapshot() !== original;
    refreshSubmit();
    if (dirty) {
      held.save({ snapshot: snapshot(), person, knowledge,
                  selected: [...selected], opts });
    } else {
      held.clear();
    }
  }

  function render() {
    clear(host);

    if (restored) {
      add(host, el("div", { class: "banner banner--info",
                            style: "margin-bottom:1.5rem" },
        el("span", { class: "banner__label" }, "Restored"),
        el("span", {}, "These are the unsaved answers you had open last time "
                     + "on this device. Check them, then press Save.")));
    }

    if (sheet.locked) {
      add(host, el("div", { class: "waking waking--failed" },
        el("p", { class: "label label--ink" }, "Forms are closed"),
        el("p", {}, "The deadline has passed. If something needs to change, "
                    + "email state@uhsjcl.org.")));
    } else if (readOnly()) {
      add(host, el("div", { class: "status-box status-box--done", role: "status" },
        el("p", {}, "Your sponsor has approved your registration. If something "
                  + "needs to change, ask them.")));
    }

    if (saved && warnings.length) {
      add(host, el("div", { class: "form-errors", role: "status" },
        el("h2", {}, "Saved"),
        ...warnings.map((w) => el("p", { style: "margin:0" }, w))));
    }

    add(host,
      // The medical form is not part of this sheet, so it comes first.
      medicalNote(),
      readOnly() ? null : statusBox(),
      el("h1", {}, "Adult registration sheet"),
      el("p", { class: "lede" },
        "Tell us which events you would help run. Nothing here is binding. "
        + "Save whenever you like and come back to change it"
        + (person.adult_type === "sponsor" ? "." : " until your sponsor approves it.")),
      errors.length ? errorSummary(errors) : null);
    const off = readOnly() || null;

    const form = el("form", {
      novalidate: true,
      onsubmit: (event) => { event.preventDefault(); save(); },
    });

    add(form, 
      el("fieldset", {},
        el("legend", {}, el("h2", {}, "About you")),
        el("div", { class: "grid" },
          el("div", { class: "span-4" }, field({
            id: "first", label: "First name", required: true,
            control: input({ value: person.first_name || "", maxlength: "60", disabled: off,
              oninput: (e) => { person.first_name = e.target.value; touch(); } }),
          })),
          el("div", { class: "span-4" }, field({
            id: "last", label: "Last name", required: true,
            control: input({ value: person.last_name || "", maxlength: "60", disabled: off,
              oninput: (e) => { person.last_name = e.target.value; touch(); } }),
          })),
          el("div", { class: "span-4" }, field({
            id: "say", label: "How to say it (optional)",
            control: input({ value: person.pronunciation || "", maxlength: "100",
              disabled: off, placeholder: "e.g. ZAY-vee-er",
              oninput: (e) => { person.pronunciation = e.target.value; touch(); } }),
          })),
          el("div", { class: "span-6" }, field({
            id: "email", label: "Email", required: true,
            // A sponsor's or chair's email is where their sign-in codes go.
            help: person.email_locked
              ? "To change it, email state@uhsjcl.org."
              : null,
            control: input({
              type: "email", value: person.email || "",
              readonly: person.email_locked ? true : null, disabled: off,
              oninput: (e) => { person.email = e.target.value; touch(); },
            }),
          })),
          el("div", { class: "span-6" }, field({
            id: "phone", label: "Cell phone",
            control: input({
              type: "tel", value: person.cell_phone || "", disabled: off,
              oninput: (e) => { person.cell_phone = e.target.value; touch(); },
            }),
          })),
          el("div", { class: "span-6" }, field({
            id: "type", label: "You are a", required: true,
            control: select(TYPES.map(([v, t]) => [v, t, v === person.adult_type]),
              { disabled: off,
                onchange: (e) => { person.adult_type = e.target.value; touch(); } }),
          })),
          el("div", { class: "span-6" }, field({
            id: "meal", label: "Meal preference",
            control: select(MEALS.map(([v, t]) => [v, t, v === person.meal]),
              { disabled: off,
                onchange: (e) => { person.meal = e.target.value; touch(); } }),
          })),
          el("div", { class: "span-12" }, field({
            id: "latin", label: "How much Latin do you know?", required: true,
            help: "Some roles below need advanced Latin.",
            wide: true,
            control: select(LATIN.map(([v, t]) => [v, t, v === knowledge]),
              { disabled: off,
                onchange: (e) => { knowledge = e.target.value; touch(); regate(); } }),
          })))));

    for (const category of sheet.catalog) {
      const note = el("p", { class: "count-note", "aria-live": "polite" });
      countNotes.set(category.key, { note, category });
      add(form, el("fieldset", {},
        el("legend", {}, el("h2", {}, category.name)),
        category.description ? el("p", { class: "muted" }, category.description) : null,
        note,
        el("div", { class: "choices choices--two" },
          ...category.items.map((item) => choice(category, item)))));
    }

    add(form,
      el("fieldset", {},
        el("legend", { id: "note-legend" }, el("h2", {}, "Notes")),
        el("div", { class: "field field--wide" },
          el("textarea", {
            id: "note", "aria-labelledby": "note-legend", "aria-describedby": "note-help",
            disabled: off,
            oninput: (e) => { person.availability_note = e.target.value; touch(); },
          }, person.availability_note || ""),
          el("p", { class: "field__help", id: "note-help" },
            "Anything else the chairs should know, such as times you cannot "
            + "be there."))),
      el("div", { class: "btn-row" }, buttonRow()));

    add(host, form);
    for (const category of sheet.catalog) refreshCategory(category);
    refreshSubmit();
  }

  /* "Wherever needed!" is an ANSWER, not one role among many.
   *
   * Somebody who ticks it has said "put me anywhere", which makes every other
   * box in the list meaningless — and makes "please choose at least two"
   * meaningless too, since they have already given the most useful answer
   * there is. Both used to stay on screen, so the form went on asking for
   * more after it had got what it wanted.
   */
  function anywhereItem(category) {
    return category.items.find((item) => /^wherever needed/i.test(item.name))
        || null;
  }

  function refreshCategory(category) {
    const entry = countNotes.get(category.key);
    if (!entry) return;

    const anywhere = anywhereItem(category);
    const openToAnything = anywhere ? selected.has(anywhere.id) : false;

    for (const item of category.items) {
      const box = document.getElementById(`role-${item.id}`);
      if (!box) continue;
      const isAnywhere = anywhere && item.id === anywhere.id;
      const off = openToAnything && !isAnywhere;
      box.disabled = !item.eligible_now || readOnly() || off;
      const label = box.closest(".choice");
      if (label) label.classList.toggle("choice--capped", off);
    }

    const chosen = category.items.filter((i) => selected.has(i.id)).length;
    clear(entry.note);
    if (openToAnything) {
      add(entry.note, "You will help wherever you are needed. Untick it to "
                    + "choose particular roles instead.");
      return;
    }
    add(entry.note, `You have chosen ${chosen}.`
      + (category.min_selections && chosen < category.min_selections
          ? " You can save with fewer."
          : ""));
  }

  /* "Submit my registration" read as one-and-final, which is how an adult ends
   * up holding a half-finished form until the deadline. It has always been a
   * save. */
  function buttonRow() {
    // Not a submit button: this one runs `save()` itself, so it can disable
    // itself and show the wait in place of its label. The form's onsubmit
    // stays for the Enter key and calls the same function.
    submitButton = button("Save",
                          { variant: "btn--primary", onclick: () => save() });
    unsavedNote = el("p", { class: "form-note", "aria-live": "polite" });
    return [submitButton, unsavedNote];
  }

  function choice(category, item) {
    const blocked = !item.eligible_now;
    const isSelected = selected.has(item.id);
    const node = el("label", {
      class: "choice" + (blocked ? " choice--blocked" : "") +
             (isSelected ? " choice--selected" : ""),
      for: `role-${item.id}`,
    },
      el("input", {
        type: "checkbox", id: `role-${item.id}`,
        checked: isSelected, disabled: blocked || readOnly(),
        onchange: (event) => {
          const on = event.target.checked;
          if (on) selected.add(item.id); else selected.delete(item.id);
          // A role with choices starts with all of them ticked.
          if (on && item.options.length && !(opts[item.id] || []).length) {
            opts[item.id] = item.options.map((o) => o.id);
          }
          const shown = node.querySelector(".choice__options");
          if (shown) shown.remove();
          if (on && item.options.length) add(node, roleOptions(item));

          // Ticking "wherever needed" clears the specific roles it replaces.
          const anywhere = anywhereItem(category);
          if (on && anywhere && item.id === anywhere.id) {
            for (const other of category.items) {
              if (other.id !== anywhere.id) selected.delete(other.id);
            }
            for (const other of category.items) {
              const box = document.getElementById(`role-${other.id}`);
              if (box && other.id !== anywhere.id) box.checked = false;
              const label = box && box.closest(".choice");
              if (label && other.id !== anywhere.id) {
                label.classList.remove("choice--selected");
              }
            }
          }

          // IN PLACE, NOT A FULL RE-RENDER. `render()` rebuilt the whole form,
          // which threw the reader back to the top of the page every time they
          // ticked a box near the bottom of it.
          const label = event.target.closest(".choice");
          if (label) label.classList.toggle("choice--selected", on);
          refreshCategory(category);
          touch();
        },
      }),
      el("span", {},
        el("span", { class: "choice__name" }, ...richName(item.name),
          // The judging roles' times, from the Convention Book.
          item.description
            ? el("span", { class: "choice__when" }, ` (${item.description})`) : null),
        blocked ? el("span", { class: "choice__why" }, item.reason) : null));
    if (isSelected && item.options.length) add(node, roleOptions(item));
    return node;
  }

  function roleOptions(item) {
    const picked = new Set(opts[item.id] || []);
    return el("span", { class: "choice__options" },
      el("span", { class: "choice__suboptions" },
        ...item.options.map((option) => el("label", { class: "choice__suboption" },
          el("input", {
            type: "checkbox", checked: picked.has(option.id), disabled: readOnly(),
            onchange: (event) => {
              const next = new Set(opts[item.id] || []);
              if (event.target.checked) next.add(option.id); else next.delete(option.id);
              opts[item.id] = [...next];
              touch();
            },
          }),
          option.name))));
  }

  /* Latin knowledge changed: re-gate locally with the rules already in hand. */
  function regate() {
    applyGates();
    render();
  }

  function applyGates() {
    const rank = { none: 0, novice: 1, intermediate: 2, advanced: 3 };
    for (const category of sheet.catalog) {
      for (const item of category.items) {
        const needed = item.min_latin_knowledge;
        if (!needed) { item.eligible_now = true; item.reason = ""; continue; }
        item.eligible_now = rank[knowledge] >= rank[needed];
        item.reason = `Needs ${needed} Latin.`;
        if (!item.eligible_now) selected.delete(item.id);
      }
    }
  }

  /* Where the sheet stands, at the top. Red while it is not saved. */
  function statusBox() {
    const when = sheet.deadline ? localDate(sheet.deadline) : null;
    if (sheet.status === "submitted") {
      return el("div", { class: "status-box status-box--done", role: "status" },
        el("p", {}, "You've finished your registration sheet. You can still "
                    + "change it."));
    }
    return el("div", { class: "status-box status-box--todo", role: "status" },
      el("p", {}, `Please ${restored ? "finish" : "complete"} your registration sheet`
                  + (when ? ` by ${when}.` : ".")));
  }

  /* The adult medical form: its scan in the chapter's folder (what counts)
   * and the signed original. SCL members bring none. */
  function medicalNote() {
    if (person.adult_type === "scl") return null;
    const scan = !!(sheet.paper || {}).adult_medical;
    const paper = !!(sheet.originals || {}).adult_medical;
    const state = (yes) => yes
      ? el("span", { class: "pill pill--done" }, "✓ Received")
      : el("span", { class: "pill pill--missing" }, "Not received");
    return el("div", { class: "panel paper-forms" },
      el("p", { class: "label label--ink" }, "Your medical form"),
      el("table", { class: "paper-forms__table" },
        el("thead", {}, el("tr", {},
          el("th", { scope: "col" }, "Scan"), el("th", { scope: "col" }, "Signed paper"))),
        el("tbody", {}, el("tr", {}, el("td", {}, state(scan)), el("td", {}, state(paper))))),
      scan && paper ? null
        : el("p", { class: "small muted" },
            "Your sponsor scans the signed form and mails the original. The "
            + "Registration Chairs mark it here when it arrives."));
  }

  async function save() {
    errors = [];
    warnings = [];
    try {
      const result = await api.put("/me/adult-sheet", {
        first_name: (person.first_name || "").trim(),
        last_name: (person.last_name || "").trim(),
        pronunciation: (person.pronunciation || "").trim() || null,
        selected_options: Object.fromEntries(Object.entries(opts)
          .filter(([key]) => selected.has(Number(key)))),
        email: person.email || null,
        cell_phone: person.cell_phone || null,
        adult_type: person.adult_type,
        meal: person.meal || null,
        latin_knowledge: knowledge,
        availability_note: person.availability_note || null,
        selected: [...selected],
      });          // the button shows the wait; see ui.js button()

      warnings = result.warnings || [];
      saved = true;
      sheet = await api.get("/me/adult-sheet");
      person = { ...sheet.person };
      selected = new Set(sheet.selected);
      opts = copyOptions(sheet.selected_options);
      knowledge = person.latin_knowledge
        || (person.adult_type === "sponsor" ? "advanced" : "none");
      // What is now on the server becomes the new baseline, and the local
      // copy is only a way to get confused.
      original = snapshot();
      dirty = false;
      restored = false;
      held.clear();
      applyGates();
      render();
      window.scrollTo({ top: 0 });
      refreshOwnStatus();
    } catch (error) {
      errors = error.errors && error.errors.length ? error.errors : [error.message];
      saved = false;
      render();
    }
  }
}

function copyOptions(value) {
  const out = {};
  for (const [key, list] of Object.entries(value || {})) out[key] = [...(list || [])];
  return out;
}
