/* Sign in with a code.
 *
 * The check symbol is validated HERE, before any request is sent, so a typo
 * produces immediate feedback rather than an attempt against the rate limiter.
 * A delegate who fumbles their code five times would otherwise lock themselves
 * out of their own account for an hour.
 */

import * as api from "../api.js";
import { add, el, clear, field, input, button, errorSummary } from "../ui.js";
import { checkSymbolOk, formatCode } from "../codes.js";
import { state, route, adopt, landingFor } from "../main.js";
import { verifyStep, trustedTokens } from "../verify.js";

/* Shared with the QR sign-in in main.js: a session, or for a sponsor or chair
 * on a browser not remembered, the emailed-code step in `host` first. */
export async function finishSignIn(host, result) {
  if (result.verify) {
    verifyStep(host, result.verify, (done) => finishSignIn(host, done));
    return;
  }
  api.token.set(result.token);
  // The response already says who this is, so the next page renders from it
  // instead of asking again.
  adopt(result.person);
  // Not the welcome page: somebody who has just typed a code has an
  // intention, and the welcome page answers none of them.
  location.hash = landingFor(result.person);
  await route();
}

export async function signInPage(host) {
  let error = null;

  function render() {
    clear(host);

    /* THIRTEEN BOXES, GROUPED 3-5-5, WITH THE DASHES DRAWN IN.
     *
     * A single field looked like it wanted the dashes typed, and people typed
     * them — into a field that stripped and re-inserted them, so the caret
     * jumped and characters appeared to vanish. The boxes remove the question:
     * the dashes are printed between the groups and are not typed at all.
     *
     * It also shows the shape of the thing. A code is 3 + 5 + 5 and the sheet
     * prints it that way, so somebody transcribing from paper can see where
     * they are without counting.
     *
     * Everything the old field forgave, these still forgive: lower case, the
     * confusable letters, and a pasted code with its dashes in.
     */
    const boxes = [];

    function codeValue() {
      const raw = boxes.map((box) => box.value).join("");
      return formatCode(raw);
    }

    function focusBox(index) {
      const box = boxes[Math.max(0, Math.min(boxes.length - 1, index))];
      if (box) { box.focus(); box.select(); }
    }

    function fill(from, text) {
      // A paste, or a code typed faster than one box at a time. Dashes and
      // spaces are dropped; everything else lands one character per box.
      const characters = String(text).replace(/[^A-Za-z0-9]/g, "").toUpperCase();
      let index = from;
      for (const character of characters) {
        if (index >= boxes.length) break;
        boxes[index].value = character;
        index += 1;
      }
      focusBox(index);
    }

    for (let position = 0; position < 13; position += 1) {
      const box = el("input", {
        type: "text",
        class: "code-box mono",
        inputmode: position < 3 ? "text" : "latin",
        maxlength: "1",
        spellcheck: "false",
        autocapitalize: "characters",
        autocomplete: position === 0 ? "one-time-code" : "off",
        "aria-label": `Character ${position + 1} of 13`,
        onfocus: (event) => event.target.select(),
        oninput: (event) => {
          const typed = event.target.value;
          if (typed.length > 1) {          // a paste landed in one box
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
          fill(position, (event.clipboardData || window.clipboardData)
                           .getData("text"));
        },
      });
      boxes.push(box);
    }

    /* THREE GROUPS, NOT FIFTEEN LOOSE CHILDREN, so that a narrow screen can
     * only ever break the row between groups. The sheet prints
     * PPP-XXXXX-XXXXX; a line ending where a dash does is still a line you can
     * read off it, and a line ending in the middle of the five is not.
     *
     * Each dash travels with the group it follows, so a wrapped line ends on
     * the dash rather than starting with one. */
    const group = (...children) =>
      el("div", { class: "code-boxes__group" }, ...children);
    const dash = () =>
      el("span", { class: "code-boxes__dash", "aria-hidden": "true" }, "–");

    const codeInput = el("div",
      { class: "code-boxes", role: "group",
        "aria-label": "Your login token, thirteen characters" },
      group(...boxes.slice(0, 3), dash()),
      group(...boxes.slice(3, 8), dash()),
      group(...boxes.slice(8, 13)));

    const status = el("div");
    const submit = button("Sign in", { variant: "btn--primary", type: "submit" });

    const form = el("form", {
      novalidate: true,
      onsubmit: async (event) => {
        event.preventDefault();
        const code = codeValue();

        if (!checkSymbolOk(code)) {
          error = "Check that login token again. One character is not right.";
          render();
          return;
        }

        error = null;
        submit.disabled = true;
        submit.textContent = "Signing in…";
        try {
          const result = await api.post("/auth/redeem",
            { code, trusted: trustedTokens() }, { statusHost: status });
          await finishSignIn(host, result);
        } catch (problem) {
          error = problem.message;
          render();
        }
      },
    });

    add(form, 
      error ? errorSummary([error]) : null,
      el("div", { class: "field field--wide" },
        el("p", { class: "field__label label label--ink" }, "Your login token"),
        codeInput,
        el("p", { class: "field__help" },
          "On your registration sheet, or shown once when you joined your "
          + "chapter. Case does not matter, and you can paste the whole thing "
          + "into the first box.")),
      el("div", { class: "btn-row" }, submit),
      status,
    );

    add(host, el("section", { class: "with-rail" },
      // Each heading and its text are ONE element. On a phone the rail becomes
      // a wrapping row, and loose children wrapped wherever they fitted.
      el("div", { class: "rail" },
        el("div", { class: "rail__item" },
          el("p", { class: "label label--ink" }, "Signing in"),
          el("p", { class: "small muted" },
            "Scan the square code on your sheet with your phone camera and you "
            + "will not need to type anything at all.")),
        el("div", { class: "rail__item" },
          el("p", { class: "label label--ink" }, "Students and adults"),
          el("p", { class: "small muted" },
            "Your sponsor gives you your chapter's join code once your signed "
            + "paper forms are turned in. ",
            el("a", { href: "#/join" }, "Join your chapter"),
            " and you get a login token of your own.")),
        el("div", { class: "rail__item" },
          el("p", { class: "label label--ink" }, "Lost your login token?"),
          el("p", { class: "small muted" },
            "Your sponsor can issue a new one. The old one stops working the "
            + "moment they do."))),
      el("div", {},
        el("h1", {}, "Sign in"),
        el("p", { class: "lede" },
          "Enter your login token. You will stay signed in on this device."),
        form,
        el("hr", { class: "hair" }),
        el("h2", {}, "Sponsors"),
        el("p", {},
          "Your login token comes by email from a Registration Chair, after "
          + "your chapter has started Convention registration on the ",
          el("a", { href: "https://n442.fmphost.com/fmi/webd#", target: "_blank",
                    rel: "noopener noreferrer" }, "CAJCL database"),
          " and is confirmed in good standing. Questions about standing go to "
          + "Ms. Masoni at ",
          el("a", { href: "mailto:treasurer@cajcl.org" }, "treasurer@cajcl.org"),
          "."),
        el("p", {},
          "The email comes from ",
          el("strong", {}, "state@uhsjcl.org"),
          " within 24 hours of finishing that step. It holds your login token "
          + "and your chapter's join code. If 24 hours have passed and nothing "
          + "has arrived (check your spam folder first), write to ",
          el("a", { href: "mailto:state@uhsjcl.org" }, "state@uhsjcl.org"),
          "."),
        el("p", {},
          "Each time you sign in on a new device we also email you a six-digit "
          + "code from the same address. Add state@uhsjcl.org to your contacts, "
          + "or ask your school to allow it, so the code is not filtered out."),
        el("hr", { class: "hair" }),
        el("p", { class: "small muted" },
          "Using a shared computer? Sign out when you are finished. The button "
          + "is in the bar at the top of every page."),
        el("p", { class: "small muted" },
          el("a", { href: "#/president" }, "Convention President sign-in")))));
  }

  render();
}

/* The President sign-in (#/president): the yearly way in at /_admin/.
 *
 * Login tokens do not survive from one convention to the next, so a new year
 * starts with nobody able to sign in. This emails a six-digit code to the
 * Convention Presidents' shared address (fixed in backend/lib/site.py; changing
 * it takes a commit) and opens the account that sets up the year: the public
 * site's mode, the host chapters, and the board. */
export async function presidentPage(host) {
  let error = null;
  function render() {
    clear(host);
    const send = button("Email me a sign-in code", {
      variant: "btn--primary",
      onclick: async () => {
        try {
          const result = await api.post("/auth/president", {});
          await finishSignIn(host, result);
        } catch (problem) {
          error = problem.message;
          render();
        }
      },
    });
    add(host, el("section", { style: "max-width:38rem" },
      el("h1", {}, "Convention President sign-in"),
      el("p", { class: "lede" },
        "For the Convention Presidents, to set up the site each year: what the "
        + "public sees, the host chapters, and the board."),
      el("p", {},
        "A six-digit code goes to the Convention Presidents' shared address "
        + "(conventionpresident@cajcl.org). Everyone else signs in with their "
        + "own login token."),
      error ? errorSummary([error]) : null,
      el("div", { class: "btn-row" }, send,
        el("a", { class: "btn btn--quiet", href: "#/sign-in" },
          "Sign in with a login token"))));
  }
  render();
}
