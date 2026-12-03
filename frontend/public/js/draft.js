/* An email the site has WRITTEN for a chair, who reads it and sends it by
 * hand from state@uhsjcl.org. The site itself sends only sign-in codes and the
 * sponsor email-change alert; everything else goes through a person.
 *
 * Three copy buttons -- To, Subject, Body -- because that is how it gets into
 * Gmail: paste, paste, paste. The wording comes from Settings → Printed
 * wording (`sponsor_welcome_email`, `payment_received_email`).
 */

import { el, button } from "./ui.js";

async function copy(text, status) {
  try {
    await navigator.clipboard.writeText(text);
    status.textContent = "Copied.";
  } catch (ignored) {
    status.textContent = "Select the text and copy it by hand.";
  }
}

export function emailDraft(email, { heading = "Email to send" } = {}) {
  if (!email) return null;
  const status = el("span", { class: "form-note", "aria-live": "polite" });
  const to = (email.to || []).join(", ");
  const body = el("textarea", { class: "draft__body", rows: "14", readonly: true },
                  email.body || "");

  const row = (label, value, control) => el("div", { class: "draft__row" },
    el("span", { class: "label" }, label),
    control || el("span", { class: "draft__value" }, value || "—"),
    button(`Copy ${label.toLowerCase()}`, {
      variant: "btn--small btn--quiet",
      onclick: () => copy(value, status),
    }));

  return el("section", { class: "draft" },
    el("h3", { class: "label label--ink" }, heading),
    row("To", to),
    row("Subject", email.subject),
    row("Body", email.body, body),
    el("p", { class: "small muted" },
      "Send it from state@uhsjcl.org. Nothing has been emailed yet. ", status));
}
