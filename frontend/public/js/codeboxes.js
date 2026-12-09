/* One box per character, with the dashes drawn in: the login token (3-5-5)
 * and the join code (4-4).
 *
 * Only letters and digits can be entered. A dash or a space typed on a phone
 * used to take a box and shift everything after it; now it is simply ignored.
 * Lower case becomes upper case, and a pasted code (dashes and all) lands one
 * character per box from wherever it was pasted.
 *
 * Each group is one element, so a narrow screen can only break the row
 * between groups, and each dash travels with the group it follows.
 */

import { el } from "./ui.js";

export function codeBoxes({ groups, label, value = "", autofocus = false }) {
  const total = groups.reduce((sum, n) => sum + n, 0);
  const boxes = [];

  function focusBox(index) {
    const box = boxes[Math.max(0, Math.min(boxes.length - 1, index))];
    if (box) { box.focus(); box.select(); }
  }

  function fill(from, text) {
    const characters = String(text).replace(/[^A-Za-z0-9]/g, "").toUpperCase();
    let index = from;
    for (const character of characters) {
      if (index >= boxes.length) break;
      boxes[index].value = character;
      index += 1;
    }
    focusBox(index);
  }

  for (let position = 0; position < total; position += 1) {
    boxes.push(el("input", {
      type: "text",
      class: "code-box mono",
      maxlength: "1",
      spellcheck: "false",
      autocapitalize: "characters",
      autocomplete: "off",
      "aria-label": `Character ${position + 1} of ${total}`,
      onfocus: (event) => event.target.select(),
      onbeforeinput: (event) => {
        if (event.data && event.data.length === 1 && /[^A-Za-z0-9]/.test(event.data)) {
          event.preventDefault();
        }
      },
      oninput: (event) => {
        const typed = event.target.value.replace(/[^A-Za-z0-9]/g, "");
        if (typed.length > 1) {          // a paste or autofill landed in one box
          event.target.value = "";
          fill(position, typed);
          return;
        }
        event.target.value = typed.toUpperCase();
        if (typed) focusBox(position + 1);
      },
      onkeydown: (event) => {
        if (event.key === "Backspace" && !event.target.value) {
          event.preventDefault();
          const previous = boxes[position - 1];
          if (previous) { previous.value = ""; focusBox(position - 1); }
        } else if (event.key === "ArrowLeft") {
          event.preventDefault(); focusBox(position - 1);
        } else if (event.key === "ArrowRight") {
          event.preventDefault(); focusBox(position + 1);
        }
      },
      onpaste: (event) => {
        event.preventDefault();
        fill(position, (event.clipboardData || window.clipboardData).getData("text"));
      },
    }));
  }

  const parts = [];
  let start = 0;
  groups.forEach((size, index) => {
    const children = boxes.slice(start, start + size);
    if (index < groups.length - 1) {
      children.push(el("span", { class: "code-boxes__dash", "aria-hidden": "true" }, "–"));
    }
    parts.push(el("div", { class: "code-boxes__group" }, ...children));
    start += size;
  });

  const node = el("div", { class: "code-boxes", role: "group", "aria-label": label },
                  ...parts);

  const initial = String(value || "").replace(/[^A-Za-z0-9]/g, "").toUpperCase();
  for (let i = 0; i < Math.min(initial.length, total); i += 1) {
    boxes[i].value = initial[i];
  }
  if (autofocus) requestAnimationFrame(() => focusBox(Math.min(initial.length, total - 1)));

  return {
    node,
    boxes,
    /** The characters typed, without dashes, upper case. */
    raw: () => boxes.map((box) => box.value).join(""),
    /** Grouped with dashes, the way it is printed. */
    formatted: () => {
      const raw = boxes.map((box) => box.value).join("");
      const out = [];
      let at = 0;
      for (const size of groups) {
        const piece = raw.slice(at, at + size);
        if (piece) out.push(piece);
        at += size;
      }
      return out.join("-");
    },
    complete: () => boxes.every((box) => box.value),
    focus: () => focusBox(0),
  };
}
