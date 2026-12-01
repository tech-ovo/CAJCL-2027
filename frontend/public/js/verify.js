/* The emailed sign-in code, for sponsors and convention chairs.
 *
 * /auth/redeem answers `{ verify: { challenge, email, needs_email,
 * can_change_email } }` instead of a session for those accounts, unless this
 * browser was remembered in the last 14 days. This screen takes the code and
 * calls /auth/verify. See backend/lib/twofactor.py.
 *
 * "Remember this browser" stores the token the server returns. Several
 * people may share one computer, so it is a short list rather than one value,
 * and every one is sent to /auth/redeem; the server picks the one that
 * belongs to whoever is signing in.
 */

import * as api from "./api.js";
import { add, el, clear, field, input, button, errorSummary } from "./ui.js";

const TRUSTED_KEY = "trustedBrowsers";
const MAX_TRUSTED = 10;

export function trustedTokens() {
  try {
    const list = JSON.parse(localStorage.getItem(TRUSTED_KEY) || "[]");
    return Array.isArray(list) ? list.filter((t) => typeof t === "string") : [];
  } catch (ignored) {
    return [];
  }
}

function rememberToken(token) {
  const list = [token, ...trustedTokens().filter((t) => t !== token)]
    .slice(0, MAX_TRUSTED);
  try { localStorage.setItem(TRUSTED_KEY, JSON.stringify(list)); } catch (ignored) { /* private mode */ }
}

/* Renders the code step into `host`. `onSignedIn(result)` gets the same body
 * /auth/redeem returns for a session. */
export function verifyStep(host, info, onSignedIn) {
  let error = null;
  let notice = null;
  let email = info.email;
  let needsEmail = Boolean(info.needs_email);
  let changing = needsEmail;
  let remember = false;

  function render() {
    clear(host);
    const status = el("div");

    const codeInput = input({
      inputmode: "numeric", autocomplete: "one-time-code", maxlength: "7",
      class: "mono", style: "max-width:9rem;font-size:1.5rem;letter-spacing:0.2em",
    });
    const rememberBox = el("input", {
      type: "checkbox", id: "verify-remember", checked: remember,
      onchange: (event) => { remember = event.target.checked; },
    });
    const submit = button("Sign in", { variant: "btn--primary", type: "submit" });

    const codeForm = el("form", {
      novalidate: true,
      onsubmit: async (event) => {
        event.preventDefault();
        const code = codeInput.value.replace(/\D/g, "");
        if (code.length !== 6) {
          error = "The code is six digits.";
          render();
          return;
        }
        submit.disabled = true;
        submit.textContent = "Signing in…";
        try {
          const result = await api.post("/auth/verify",
            { challenge: info.challenge, code, remember }, { statusHost: status });
          if (result.trusted) rememberToken(result.trusted);
          await onSignedIn(result);
        } catch (problem) {
          error = problem.message;
          notice = null;
          render();
        }
      },
    },
      field({ id: "verify-code", label: "Code", control: codeInput }),
      el("label", { class: "choice" }, rememberBox,
        el("span", {},
          el("span", { class: "choice__name" },
            "Remember this browser for 14 days"),
          el("span", { class: "choice__why" },
            "Not on a shared or public computer."))),
      el("div", { class: "btn-row" }, submit));

    const resend = button("Send another code", {
      onclick: async () => {
        resend.disabled = true;
        try {
          const result = await api.post("/auth/verify/resend",
            { challenge: info.challenge }, { statusHost: status });
          email = result.email;
          notice = `A new code was sent to ${email}.`;
          error = null;
        } catch (problem) {
          error = problem.message;
          notice = null;
        }
        render();
      },
    });

    const emailInput = input({ type: "email", autocomplete: "email" });
    const emailSubmit = button("Send the code", { variant: "btn--primary", type: "submit" });
    const emailForm = el("form", {
      novalidate: true,
      onsubmit: async (event) => {
        event.preventDefault();
        emailSubmit.disabled = true;
        try {
          const result = await api.post("/auth/verify/email",
            { challenge: info.challenge, email: emailInput.value.trim() },
            { statusHost: status });
          email = result.email;
          needsEmail = false;
          changing = false;
          notice = `A code was sent to ${email}.`;
          error = null;
        } catch (problem) {
          error = problem.message;
          notice = null;
        }
        render();
      },
    },
      field({
        id: "verify-email", label: "Email address", control: emailInput,
        help: needsEmail ? null
          : "This becomes the address your sign-in codes go to. The convention "
            + "chairs are told about the change.",
      }),
      el("div", { class: "btn-row" },
        emailSubmit,
        needsEmail ? null : button("Cancel", {
          onclick: () => { changing = false; error = null; render(); },
        })));

    add(host,
      el("h1", {}, "Check your email"),
      error ? errorSummary([error]) : null,
      notice ? el("p", { class: "banner banner--info", role: "status" }, notice) : null,
      needsEmail
        ? el("p", { class: "lede" },
            "Enter the email address your sign-in codes should go to.")
        : el("p", { class: "lede" },
            `We sent a six-digit code to ${email}. It works for 10 minutes.`),
      changing ? emailForm : codeForm,
      changing ? null : el("hr", { class: "hair" }),
      changing ? null : el("div", { class: "btn-row" },
        resend,
        info.can_change_email
          ? button("Use a different email", {
              onclick: () => { changing = true; error = null; notice = null; render(); },
            })
          : null),
      changing ? null : el("p", { class: "small muted" },
        info.can_change_email
          ? "Nothing arrived? Check your spam folder. A school email filter "
            + "may block it; you can use a different address this first time."
          : "Nothing arrived? Check your spam folder, or write to "
            + "state@uhsjcl.org."),
      status);

    (changing ? emailInput : codeInput).focus();
  }

  render();
}
