/* ui.js — small helpers for building DOM.
 *
 * No framework and no build step. The whole frontend is plain ES modules served
 * by GitHub Pages, which means a future commissioner can open a file, change a
 * line, and see the result without installing anything. That is worth more here
 * than any framework's conveniences.
 *
 * Everything below builds real elements with real text nodes, so nothing on
 * this site interpolates user data into HTML. There is no innerHTML anywhere
 * outside renderMarkdown, which escapes first.
 */

/** Create an element. Attributes starting with `on` become listeners. */
/* NOTHING TYPED ON THIS SITE IS REMEMBERED BY THE BROWSER: names, login
 * tokens, addresses. A shared school computer should not offer the next
 * person what the last one typed. Every input, textarea, select and form is
 * autocomplete="off" unless it is a one-time sign-in code (which the phone
 * fills in from the email, and nothing stores). */
const FORM_TAGS = new Set(["input", "textarea", "select", "form"]);

export function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  if (FORM_TAGS.has(tag) && attrs.autocomplete !== "one-time-code") {
    attrs = { ...attrs, autocomplete: "off" };
  }
  for (const [key, value] of Object.entries(attrs)) {
    if (value === null || value === undefined || value === false) continue;
    if (key.startsWith("on") && typeof value === "function") {
      node.addEventListener(key.slice(2).toLowerCase(), value);
    } else if (key === "class") {
      node.className = value;
    } else if (key === "dataset") {
      Object.assign(node.dataset, value);
    } else if (value === true) {
      node.setAttribute(key, "");
    } else {
      node.setAttribute(key, String(value));
    }
  }
  append(node, children);
  return node;
}

function append(node, children) {
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    if (child instanceof Node) node.append(child);
    else appendText(node, String(child));
  }
}

/* EVERY EMAIL ADDRESS IS A LINK. Text that contains one -- "state@uhsjcl.org"
 * in a sentence, or in an error message from the server -- gets a mailto link
 * for it, everywhere on the site, without each page having to remember.
 * Skipped where a link cannot or should not go: inside a link already, and in
 * form controls (an <option>, a <textarea>, a <button>). */
const EMAIL = /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}/g;
const NO_LINKS = new Set(["A", "OPTION", "TEXTAREA", "BUTTON", "SELECT", "TITLE",
                          "SCRIPT", "STYLE", "LABEL"]);

function appendText(node, text) {
  if (NO_LINKS.has(node.tagName) || (node.closest && node.closest("a, button"))
      || text.indexOf("@") < 0) {
    node.append(document.createTextNode(text));
    return;
  }
  let last = 0;
  for (const match of text.matchAll(EMAIL)) {
    if (match.index > last) node.append(document.createTextNode(text.slice(last, match.index)));
    const link = document.createElement("a");
    link.href = `mailto:${match[0]}`;
    link.textContent = match[0];
    node.append(link);
    last = match.index + match[0].length;
  }
  if (last < text.length) node.append(document.createTextNode(text.slice(last)));
}

/** A name that may carry *italics* (catalog items: "*garum* Games"). */
export function richName(text) {
  const parts = [];
  const source = String(text || "");
  const pattern = /\*([^*]+)\*/g;
  let index = 0;
  let match;
  while ((match = pattern.exec(source)) !== null) {
    if (match.index > index) parts.push(source.slice(index, match.index));
    parts.push(el("em", {}, match[1]));
    index = match.index + match[0].length;
  }
  if (index < source.length) parts.push(source.slice(index));
  return parts;
}

/** The same name as plain text, for places that cannot hold markup. */
export function plainName(text) {
  return String(text || "").replace(/\*([^*]+)\*/g, "$1");
}

/**
 * Append children to an existing node. USE THIS, NEVER `node.append(...)`.
 *
 * The DOM's own `append` stringifies whatever it is given, so a conditional
 * child written the ordinary way --
 *
 *     host.append(error ? errorSummary(error) : null, field({...}))
 *
 * -- puts the literal word "null" on the page when there is no error. It is a
 * text node, so it survives every review that looks at markup, and it appeared
 * above roughly half the headings on this site before anyone noticed.
 *
 * `el()` has always filtered its children through the same helper this uses.
 * The rule is enforced by backend/tests/test_frontend.py rather than left to
 * memory.
 */
export function add(node, ...children) {
  append(node, children);
  return node;
}

export function clear(node) {
  while (node.firstChild) node.firstChild.remove();
  return node;
}

/* --------------------------------------------------------------------------
 * Formatting
 * ----------------------------------------------------------------------- */

export function money(cents) {
  const value = (cents || 0) / 100;
  const text = value.toLocaleString("en-US", { style: "currency", currency: "USD" });
  return text;
}

/** Render a stored UTC instant in California time, which is the only time
 *  zone this convention has ever cared about. */
export function localDate(iso, { withTime = false } = {}) {
  if (!iso) return "";

  /* A BARE DATE IS A CALENDAR DATE, NOT AN INSTANT.
   *
   * `received_on` is stored as "2027-01-12" — the day somebody wrote on a
   * cheque, with no time and no time zone. `new Date("2027-01-12")` reads it
   * as UTC midnight, which in California is four o'clock the PREVIOUS
   * afternoon, so every cheque was logged a day early. Rendered here from its
   * own parts, it stays the day it was written.
   */
  const calendarDay = /^\d{4}-\d{2}-\d{2}$/.test(iso);
  const date = calendarDay
    ? new Date(Number(iso.slice(0, 4)), Number(iso.slice(5, 7)) - 1,
               Number(iso.slice(8, 10)))
    : new Date(iso);
  if (Number.isNaN(date.getTime())) return "";

  const options = { year: "numeric", month: "long", day: "numeric" };
  // A calendar day has no zone to convert into. Everything else is a real
  // instant and is shown in California time, because that is where the
  // convention is and where every deadline falls.
  if (!calendarDay) options.timeZone = "America/Los_Angeles";
  if (withTime && !calendarDay) {
    options.hour = "numeric";
    options.minute = "2-digit";
  }
  return date.toLocaleString("en-US", options);
}

/**
 * The number printed beside a name or a chapter.
 *
 * `№` was unreadable at the size the tabula uses it -- at 11px it is a grey
 * smudge, and half the people who saw it did not know what it was. `#` is the
 * sign everyone already reads as "number".
 */
export function chapterNumber(school) {
  return `#${String(school && school.number ? school.number : 0).padStart(2, "0")}`;
}

export function personNumber(school, person) {
  const chapter = String(school && school.number ? school.number : 0)
    .padStart(2, "0");
  const within = String(person && person.school_seq ? person.school_seq : 0)
    .padStart(3, "0");
  return `#${chapter}${within}`;
}

export function fullName(person) {
  return [person.first_name, person.middle_name, person.last_name, person.suffix]
    .filter(Boolean).join(" ");
}

/* --------------------------------------------------------------------------
 * The tabula — the site's signature element.
 *
 * Used wherever the site identifies a person, a chapter, or an entry. There is
 * deliberately no second signature device, so this is the only such helper.
 * ----------------------------------------------------------------------- */

export function tabula({ label, name, left, right }) {
  return el("div", { class: "tabula" },
    el("p", { class: "label" }, label),
    el("p", { class: "tabula__name" }, name),
    (left || right) && el("div", { class: "tabula__row" },
      left ? el("span", { class: "tabula__code" }, left) : el("span"),
      right ? el("span", { class: "tabula__id" }, right) : null
    )
  );
}

/* --------------------------------------------------------------------------
 * Forms
 * ----------------------------------------------------------------------- */

/**
 * A labelled field. Help text sits BELOW the input, so fields in a row line up
 * whether or not one of them has help.
 */
export function field({ id, label, help, required, error, warning, control, wide }) {
  const describedBy = [];
  if (help) describedBy.push(`${id}-help`);
  if (error) describedBy.push(`${id}-error`);

  if (control) {
    control.id = id;
    if (describedBy.length) control.setAttribute("aria-describedby", describedBy.join(" "));
    if (error) control.setAttribute("aria-invalid", "true");
    if (required) control.required = true;
  }

  return el("div", { class: wide ? "field field--wide" : "field" },
    el("label", { for: id }, label,
      required ? el("span", { class: "field__required" }, "required") : null),
    control,
    help ? el("p", { class: "field__help", id: `${id}-help` }, help) : null,
    error ? el("p", { class: "field__error", id: `${id}-error` }, error) : null,
    warning ? el("p", { class: "field__warning" }, warning) : null,
  );
}

export function input(attrs = {}) { return el("input", { type: "text", ...attrs }); }

export function select(options, attrs = {}) {
  return el("select", attrs, ...options.map(([value, text, selected]) =>
    el("option", { value, selected: selected || null }, text)));
}

/** Buttons carry active, specific labels: "Add 28 delegates", not "Submit". */
/**
 * A button. If its `onclick` returns a promise, the button handles the wait.
 *
 * EVERY BUTTON THAT TALKS TO THE SERVER MUST BE IDEMPOTENT OR DISABLED, and
 * this makes the second one automatic. While the promise is outstanding the
 * button is disabled, keeps its width, and shows a spinner in place of its
 * label; a second click cannot land at all. It comes back by itself whether
 * the promise resolves or rejects.
 *
 * The alternative people actually do — replacing the screen with a loading
 * bar — is worse than doing nothing: the thing you just pressed vanishes, so
 * you cannot tell whether the press registered, and the page you were reading
 * goes with it.
 *
 * The width is frozen before the label is swapped. Without that, "Record
 * payment" becomes a spinner and the button collapses to 3rem, moving every
 * button beside it while somebody is still looking at where they clicked.
 */
export function button(text, { variant = "", onclick, ...attrs } = {}) {
  const node = el("button",
    { type: "button", class: `btn ${variant}`.trim(), ...attrs }, text);

  if (typeof onclick === "function") {
    node.onclick = async (event) => {
      const result = onclick(event);
      if (!result || typeof result.then !== "function") return result;

      const width = node.getBoundingClientRect().width;
      if (width) node.style.minWidth = `${Math.ceil(width)}px`;
      node.disabled = true;
      node.setAttribute("aria-busy", "true");
      const label = Array.from(node.childNodes);
      clear(node);
      add(node, el("span", { class: "btn__spinner", "aria-hidden": "true" }),
                el("span", { class: "visually-hidden" }, "Working"));
      try {
        return await result;
      } finally {
        clear(node);
        add(node, ...label);
        node.removeAttribute("aria-busy");
        node.disabled = false;
        node.style.minWidth = "";
      }
    };
  }
  return node;
}

/* --------------------------------------------------------------------------
 * Feedback
 * ----------------------------------------------------------------------- */

/**
 * A summary of blocking errors, announced politely and focusable.
 *
 * ONE ERROR GETS NO HEADING AND NO BULLET. "There is one thing to fix",
 * followed by a single bullet, is two lines of packaging around one sentence —
 * and on the sign-in form, where the only thing that can ever be wrong is the
 * code, the heading was pure ceremony. A list earns its shape when there is
 * more than one thing in it.
 */
export function errorSummary(errors) {
  const list = (errors || []).filter(Boolean);
  if (!list.length) return null;

  const node = el("div", { class: "form-errors", role: "alert", tabindex: "-1" });
  if (list.length === 1) {
    add(node, el("p", { style: "margin:0" }, list[0]));
  } else {
    add(node,
      el("h2", {}, `There are ${list.length} things to fix`),
      el("ul", {}, ...list.map((message) => el("li", {}, message))));
  }
  requestAnimationFrame(() => node.focus());
  return node;
}

export function emptyState(heading, message, action) {
  return el("div", { class: "empty" },
    el("h3", {}, heading),
    el("p", {}, message),
    action || null);
}

/** A designed loading state shaped like the thing being loaded. */
export function loadingRows(count = 5, what = "Loading") {
  return el("div", { class: "loading-rows", "aria-hidden": "true" },
    ...Array.from({ length: count }, () => el("div", {}, what)));
}

/* --------------------------------------------------------------------------
 * A very small Markdown subset, matching the one the printed documents use.
 * Escapes first, then allows bold, links and lists. Deliberately not a library.
 * ----------------------------------------------------------------------- */

export function renderMarkdown(text) {
  const wrap = el("div", { class: "prose" });
  let list = null;

  for (const raw of String(text || "").split("\n")) {
    const line = raw.trim();
    if (line.startsWith("- ") || line.startsWith("* ")) {
      if (!list) { list = el("ul"); wrap.append(list); }
      list.append(el("li", {}, ...inline(line.slice(2))));
      continue;
    }
    list = null;
    if (line) wrap.append(el("p", {}, ...inline(line)));
  }
  return wrap;
}

function inline(text) {
  // **bold** and [a link](https://… or #/page). Any other link target is left
  // as plain text, so nothing written here can become a javascript: link.
  const parts = [];
  let index = 0;
  const pattern = /\*\*(.+?)\*\*|\[([^\]]+)\]\(((?:https?:\/\/|#\/)[^)\s]*)\)/g;
  let match;
  while ((match = pattern.exec(text)) !== null) {
    if (match.index > index) parts.push(text.slice(index, match.index));
    if (match[1] !== undefined) {
      parts.push(el("strong", {}, match[1]));
    } else {
      const external = match[3].startsWith("http");
      parts.push(el("a", { href: match[3],
                           target: external ? "_blank" : null,
                           rel: external ? "noopener noreferrer" : null }, match[2]));
    }
    index = match.index + match[0].length;
  }
  if (index < text.length) parts.push(text.slice(index));
  return parts;
}

/* --------------------------------------------------------------------------
 * Tables
 * ----------------------------------------------------------------------- */

/**
 * A sortable, responsive table. `columns` is
 *   { key, label, num?, center?, render?, sortable? }
 * `rowId(row)` puts a `data-id` on each row, for a page that has to find one.
 * Every cell carries data-label so the mobile row-group layout can name it.
 */
export function table(columns, rows, { sort, onSort, rowClass, rowId, caption,
                                       scroll } = {}) {
  const head = el("tr", {}, ...columns.map((column) => {
    const th = el("th", { class: column.num ? "num" : column.center ? "center" : null,
                          scope: "col" });
    if (column.sortable && onSort) {
      const active = sort && sort.key === column.key;
      th.setAttribute("aria-sort", active
        ? (sort.direction === "asc" ? "ascending" : "descending")
        : "none");
      th.append(el("button", {
        class: "table__sort", type: "button",
        onclick: () => onSort(column.key),
      }, column.label));
    } else {
      th.append(document.createTextNode(column.label));
    }
    return th;
  }));

  const body = el("tbody", {}, ...rows.map((row) =>
    el("tr", { class: rowClass ? rowClass(row) : null,
               "data-id": rowId ? rowId(row) : null },
      ...columns.map((column) => el("td", {
        class: column.num ? "num" : column.center ? "center" : null,
        "data-label": column.label,
      }, column.render ? column.render(row) : row[column.key]))
    )));

  // `scroll`: on a phone, scroll sideways with the first and last columns
  // held in place, instead of the stacked row-groups. For wide tables of
  // numbers (Chapters), where a stack of thirteen labels per row is worse.
  return el("div", { class: scroll ? "table-wrap table-wrap--scroll" : "table-wrap" },
    el("table", { class: scroll ? "table table--scroll" : "table table--responsive" },
      caption ? el("caption", { class: "visually-hidden" }, caption) : null,
      el("thead", {}, head), body));
}

/**
 * The next sort after a click on a column heading: first direction, then the
 * other, then back to `initial` (no column chosen). `first` is the direction
 * a column starts in ("desc" for "who joined most recently").
 */
export function nextSort(sort, key, initial, first = "asc") {
  if (!sort || sort.key !== key) return { key, direction: first };
  if (sort.direction === first) {
    return { key, direction: first === "asc" ? "desc" : "asc" };
  }
  return { ...initial };
}

/* --------------------------------------------------------------------------
 * Leaving a page with unsaved work
 * ----------------------------------------------------------------------- */

/**
 * Warn before abandoning unsaved changes. Returns a function that stops it.
 *
 * `isDirty()` is called at the moment of leaving, not when this is set up, so
 * the caller can keep its own state however it likes.
 *
 * TWO WAYS TO LEAVE, TWO MECHANISMS.
 *   Closing the tab or reloading is `beforeunload`, where the browser shows its
 *   own wording and ignores anything passed to it.
 *
 *   Following a link inside the site is a click on an anchor, and it is caught
 *   in the CAPTURE phase — before the hash changes. A `hashchange` listener
 *   would be too late: by then the router has rebuilt the page and the answers
 *   are already gone. Hash changes cannot be cancelled, which is why this hooks
 *   the click instead.
 */
/* Every page currently guarding unsaved work.
 *
 * `guardUnsaved` catches the two ways a browser leaves a page: closing it, and
 * following a link. Sign-out is neither -- it is a button that throws the
 * token away and re-renders -- so it walked straight past the guard, and the
 * warning only appeared on the NEXT sign-in, about work that was already gone.
 *
 * Anything that navigates by means of its own can ask here first.
 */
const guards = new Set();

/* Forget every guard. The router calls this as it swaps pages, so a page that
 * left one registered -- most do, since `release()` is only returned, never
 * required -- does not answer for a page that is no longer on screen. */
export function forgetGuards() {
  guards.clear();
}

export function unsavedWork() {
  for (const isDirty of guards) {
    try {
      if (isDirty()) return true;
    } catch (error) { /* a page mid-teardown is not dirty */ }
  }
  return false;
}

export function guardUnsaved(isDirty, what = "unsaved changes") {
  const onBeforeUnload = (event) => {
    if (!isDirty()) return;
    event.preventDefault();
    event.returnValue = "";
  };

  const onClick = (event) => {
    if (!isDirty() || event.defaultPrevented || event.button !== 0) return;
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;

    const anchor = event.target.closest && event.target.closest('a[href^="#"]');
    if (!anchor || anchor.getAttribute("href") === location.hash) return;

    // THE ONE NATIVE DIALOG LEFT, and it has to be. Everything else on the
    // site uses `check()` below, which looks like the site rather than like
    // the browser -- but `check()` returns a promise, and this handler must
    // decide before it returns whether to cancel the click. By the time a
    // promise resolves, the navigation has already happened.
    const ok = window.confirm(
      `You have ${what}.\n\nLeave this page and lose them?`);
    if (ok) { release(); return; }
    event.preventDefault();
    event.stopPropagation();
  };

  function release() {
    guards.delete(isDirty);
    window.removeEventListener("beforeunload", onBeforeUnload);
    document.removeEventListener("click", onClick, true);
  }

  guards.add(isDirty);
  window.addEventListener("beforeunload", onBeforeUnload);
  document.addEventListener("click", onClick, true);
  return release;
}

/* --------------------------------------------------------------------------
 * A modal question
 * ----------------------------------------------------------------------- */

/**
 * The scaffolding every dialog here shares: a <dialog> holding a
 * `method="dialog"` form, removed from the document when it closes.
 *
 * `showModal()` traps focus, closes on Escape, restores focus to whatever
 * opened it, and paints a backdrop — none of which is worth reimplementing,
 * and all of which native `alert()` and `confirm()` also do. What those two
 * cannot do is look like this site. Projected in a room, a browser dialog
 * reads as something having gone wrong.
 *
 * `build` receives (form, close) and returns the value the promise resolves
 * to, read at close time rather than returned directly, because the dialog may
 * also be dismissed with Escape or the backdrop.
 */
/* Clicking the dark area around a dialog closes it.
 *
 * A <dialog> fills nothing but its own box, yet the backdrop is painted by the
 * dialog ELEMENT itself — so a click on the dark area lands on the dialog and
 * looks, to a listener, exactly like a click on its contents. Comparing
 * against the element's own rectangle is what tells them apart.
 *
 * `close()` and not "confirm": this is the same as pressing Escape and the
 * same as Cancel, which means any dialog that guards unsaved work in its
 * `cancel` handler guards it here too, for free. The check-in panel does
 * exactly that.
 */
export function closeOnBackdropClick(dialog) {
  dialog.addEventListener("click", (event) => {
    if (event.target !== dialog) return;          // a click on the contents
    const box = dialog.getBoundingClientRect();
    const inside = box.top <= event.clientY && event.clientY <= box.bottom
                && box.left <= event.clientX && event.clientX <= box.right;
    // A click with no coordinates is a keyboard "click" on a focused button,
    // which must not be read as a click on the backdrop.
    if (!inside && (event.clientX || event.clientY)) dialog.close();
  });
}

function dialogue(build) {
  return new Promise((resolve) => {
    const form = el("form", { method: "dialog" });
    const dialog = el("dialog", { class: "dialog" }, form);
    const read = build(form, () => dialog.close());
    closeOnBackdropClick(dialog);

    dialog.addEventListener("close", () => {
      dialog.remove();
      resolve(read());
    });

    add(document.body, dialog);
    dialog.showModal();
    const first = form.querySelector("input, textarea, button");
    if (first) first.focus();
  });
}

/**
 * Yes or no. Resolves true only if the confirming button was pressed.
 *
 * Replaces `window.confirm`. Escape, the backdrop and Cancel all resolve
 * false, so the safe answer is the one you get by doing nothing — which is the
 * opposite of a native confirm's OK-focused default.
 *
 * NOT usable where the answer must be known synchronously. `guardUnsaved` has
 * to decide inside a click handler whether to cancel the navigation, and a
 * promise resolves a turn too late; it keeps `window.confirm` deliberately.
 */
export function check({ title, body, confirmLabel = "Continue",
                        cancelLabel = "Cancel", danger = false } = {}) {
  return dialogue((form, close) => {
    let yes = false;
    add(form,
      el("h2", {}, title),
      ...(Array.isArray(body) ? body : [body]).filter(Boolean)
        .map((line) => (typeof line === "string" ? el("p", {}, line) : line)),
      el("div", { class: "btn-row" },
        button(confirmLabel, {
          variant: danger ? "btn--danger" : "btn--primary",
          type: "submit",
          onclick: () => { yes = true; },
        }),
        button(cancelLabel, { variant: "btn--quiet", onclick: () => close() })));
    return () => yes;
  });
}

/**
 * Say something and wait for it to be acknowledged. Replaces `window.alert`.
 *
 * Used for the failures a person must see before carrying on — a save that did
 * not happen, a pop-up the browser blocked. Anything a page can show inline
 * should be shown inline instead; this is for the moment when there is no
 * inline place left to put it.
 */
export function tell({ title = "That did not work", body } = {}) {
  return dialogue((form, close) => {
    add(form,
      el("h2", {}, title),
      ...(Array.isArray(body) ? body : [body]).filter(Boolean)
        .map((line) => (typeof line === "string" ? el("p", {}, line) : line)),
      el("div", { class: "btn-row" },
        button("Close", { variant: "btn--primary", type: "submit" })));
    return () => undefined;
  });
}


/**
 * Ask for something in a real dialog. Resolves to the value, or null.
 *
 * WHY NOT window.prompt
 *   `prompt()` renders a plain text field with no way to mask it, so an admin
 *   re-entering their own login token typed a live credential in the clear —
 *   visible over a shoulder, offered to the browser's autofill store, and kept
 *   in its history. It also cannot be styled, so it looked like a browser
 *   error rather than part of the site.
 *
 *   `<dialog>` with showModal() traps focus, closes on Escape, restores focus
 *   to whatever opened it, and renders a backdrop, all without a line of
 *   JavaScript to manage any of it.
 *
 * `secret: true` masks the field and turns off autocomplete, so nothing about
 * the value is remembered by the browser.
 */
export function ask({ title, body, label, confirmLabel = "Continue",
                      secret = false, danger = false, value = null } = {}) {
  return dialogue((form, close) => {
    // Masked with CSS, not type="password": a password field is what makes a
    // browser offer to save, and a login token must never be saved.
    const input = el("input", {
      type: "text",
      value: secret ? null : value,
      class: secret ? "mono input--secret" : null,
      id: "ask-value",
      autocomplete: secret ? "off" : null,
      autocapitalize: secret ? "characters" : null,
      spellcheck: "false",
    });

    let answer = null;
    add(form,
      el("h2", {}, title),
      body ? el("p", {}, body) : null,
      field({ id: "ask-value", label, control: input, wide: true }),
      el("div", { class: "btn-row" },
        button(confirmLabel, {
          variant: danger ? "btn--danger" : "btn--primary",
          type: "submit",
          onclick: () => { answer = input.value.trim(); },
        }),
        button("Cancel", {
          variant: "btn--quiet",
          onclick: () => { answer = null; close(); },
        })));
    return () => answer || null;
  });
}

/* --------------------------------------------------------------------------
 * A draft kept in the browser
 * ----------------------------------------------------------------------- */

/**
 * Remember unsaved form state on this device. A safety net, never the record.
 *
 * WHAT THIS IS FOR
 *   A delegate fills in half an activity sheet on a school Chromebook, the
 *   lesson ends, and the tab closes. The server has nothing, because they had
 *   not pressed save. This gets their answers back.
 *
 * WHAT IT IS NOT
 *   Storage. It is per-browser and per-device, invisible to the sponsor, to
 *   the chairs, and to every report. The saved sheet on the server is the only
 *   thing that counts, and the draft is cleared the moment one exists.
 *
 * Every call is wrapped: localStorage throws outright in a private window, in
 * an iframe with site data blocked, and on a browser with storage disabled.
 * None of those should take a form down, so a failure here does nothing at all.
 */
export function draft(key) {
  const name = `cajcl.draft.${key}`;

  return {
    save(value) {
      try {
        localStorage.setItem(name, JSON.stringify(
          { at: new Date().toISOString(), value }));
      } catch (ignored) { /* a draft is a nicety; never fail a form over it */ }
    },

    read() {
      try {
        const raw = localStorage.getItem(name);
        if (!raw) return null;
        const held = JSON.parse(raw);
        // A draft older than the convention is noise, not help.
        const age = Date.now() - new Date(held.at).getTime();
        if (!Number.isFinite(age) || age > 1000 * 60 * 60 * 24 * 30) {
          this.clear();
          return null;
        }
        return held;
      } catch (ignored) {
        return null;
      }
    },

    clear() {
      try { localStorage.removeItem(name); } catch (ignored) { /* nothing */ }
    },
  };
}
