/* The registration chair dashboard.
 *
 * Fifty schools in one table, served from `school_stats` -- never a COUNT and
 * never a query per row. Sortable, with a visible affordance and aria-sort.
 *
 * Exempt chapters are excluded from the outstanding-balance total so that
 * number stays meaningful: a chair looking at "still owed" wants the figure
 * they can actually chase.
 */

import * as api from "../api.js";
import { add, el, clear, table, button, nextSort, money, field, input, select, errorSummary, loadingRows, localDate } from "../ui.js";
import { openPrintView } from "./roster.js";
import { joinCodePanel, formatJoinCode } from "./joincode.js";
import { emailDraft } from "../draft.js";
import { phoneLookup } from "../phones.js";

export async function dashboardPage(host) {
  let data = null;
  const UNSORTED = { key: "name", direction: "asc" };
  let sort = { ...UNSORTED };
  let panel = null;      // the open side panel: payment, or a new chapter

  add(host, loadingRows(10, "Loading chapters"));
  data = await api.get("/admin/registration", { statusHost: host });
  render();

  async function reload() {
    data = await api.get("/admin/registration");
    render();
  }

  function render() {
    clear(host);
    const totals = data.totals;
    const rows = [...data.schools].sort(compare);

    add(host, 
      el("section", { class: "grid" },
        el("div", { class: "span-8" },
          el("h1", {}, "Chapters"),
          el("p", { class: "lede" },
            "How large each chapter is, how far along its attendees are, and " +
            "what it has paid.")),
        el("div", { class: "span-4" },
          el("div", { class: "totals" },
            el("div", { class: "totals__row" },
              el("span", {}, "Chapters"),
              el("span", { class: "mono" }, totals.chapters)),
            el("div", { class: "totals__row" },
              el("span", {}, "Delegates"),
              el("span", { class: "mono" }, totals.delegates)),
            totals.delegates_pending
              ? el("div", { class: "totals__row" },
                  el("span", {}, "Preliminary delegates"),
                  el("span", { class: "mono" }, totals.delegates_pending))
              : null,
            el("div", { class: "totals__row" },
              el("span", {}, "Adults"),
              el("span", { class: "mono" }, totals.adults)),
            el("div", { class: "totals__row" },
              el("span", {}, "Collected"),
              el("span", { class: "mono" }, money(totals.collected_cents))),
            el("div", { class: "totals__row totals__row--final" },
              el("span", {}, "Still owed"),
              el("span", { class: "mono" }, money(totals.outstanding_cents)))))),

      el("div", { class: "btn-row" },
        button("Add a chapter", {
          variant: "btn--primary",
          onclick: () => { panel = { kind: "school" }; render(); },
        })),

      phoneLookup(),

      // Room under the popup before the table starts. Every popup here ends in
      // a button row, and a button row's own bottom margin is dropped when it is
      // the last thing in its container, so the table sat flush against it.
      panel
        ? el("div", { style: "margin-bottom:var(--space-7)" }, renderPanel())
        : null,

      table(columns(), rows, {
        sort,
        onSort: (key) => { sort = nextSort(sort, key, UNSORTED); render(); },
        rowClass: (row) => row.status === "withdrawn" ? "is-inactive" : null,
        caption: "Registered chapters",
        scroll: true,
      }));
  }

  function columns() {
    return [
      { key: "name", label: "Chapter", sortable: true,
        render: (row) => el("span", {},
          row.name,
          row.billing_exempt
            ? el("span", { class: "pill", style: "margin-left:.5rem" }, "Not billed")
            : null,
          row.status === "withdrawn"
            ? el("span", { class: "pill", style: "margin-left:.5rem" }, "Withdrawn")
            : null) },
      { key: "level", label: "Level", sortable: true },
      // Complete / attending, for delegates then adults: one column instead
      // of four, so the table fits a laptop and scrolls less on a phone.
      { key: "complete", label: "Complete", sortable: true,
        render: (row) => {
          const line = (done, total, noun) => el("span", {
            style: "display:block; white-space:nowrap",
            title: `${done} of ${total} ${noun} complete`,
          }, el("span", { class: "mono" }, `${done}/${total}`), ` ${noun}`,
            total && done === total
              ? el("span", { class: "pill pill--done", style: "margin-left:.4rem" }, "✓")
              : null);
          return el("span", {},
            line(row.delegates_complete || 0, row.delegates_active || 0, "delegates"),
            line(row.adults_complete || 0, row.adults_active || 0, "adults"));
        } },
      // Joined with the chapter's join code and not yet approved by their
      // sponsor. Beside the delegate count, never inside it.
      { key: "delegates_pending", label: "Prelim.", num: true, sortable: true,
        render: (row) => row.delegates_pending
          ? el("span", { class: "pill" }, row.delegates_pending)
          : el("span", { class: "muted" }, "—") },
      { key: "amount_owed_cents", label: "Owed", num: true, sortable: true,
        render: (row) => money(row.amount_owed_cents) },
      { key: "amount_paid_cents", label: "Paid", num: true, sortable: true,
        render: (row) => money(row.amount_paid_cents) },
      { key: "balance", label: "Balance", num: true, sortable: true,
        render: (row) => row.billing_exempt
          ? el("span", { class: "muted" }, "—")
          : money((row.amount_owed_cents || 0) - (row.amount_paid_cents || 0)) },
      { key: "actions", label: "Actions",
        render: (row) => el("span", { style: "display:flex;gap:.5rem;flex-wrap:wrap" },
          button("Payment", {
            variant: "btn--small",
            onclick: () => { panel = { kind: "payment", school: row }; render(); },
          }),
          // What has already been recorded. A chair about to enter a cheque
          // needs to know whether somebody else entered it this morning, and
          // the balance alone does not say.
          button("Records", {
            variant: "btn--small btn--quiet",
            onclick: () => { panel = { kind: "records", school: row }; render(); },
          }),
          // "Roster" used to open the printable packet, which is not a roster
          // and cannot be edited. It now opens the chapter's actual roster;
          // the packet is its own button, named after what it produces.
          el("a", { class: "btn btn--small", href: `#/roster/${row.id}` },
            "Roster"),
          // The code a chair forwards to the sponsor, and the one place a chair
          // can close or replace it without opening the roster.
          button("Join code", {
            variant: "btn--small btn--quiet",
            onclick: () => { panel = { kind: "join", school: row }; render(); },
          }),
          // A chapter's own details -- its name above all. Created from this
          // page in a hurry, so a typo in one is normal and used to be
          // permanent.
          button("Edit", {
            variant: "btn--small btn--quiet",
            onclick: () => { panel = { kind: "school", school: row }; render(); },
          }),
          button("Packet", {
            variant: "btn--small btn--quiet",
            onclick: () => openPrintView(`/sponsor/packet?school_id=${row.id}`),
          })) },
    ];
  }

  /* ------------------------------------------------------------------ */

  function renderPanel() {
    if (panel.kind === "created") return createdPanel(panel.created);
    if (panel.kind === "join") {
      // The row as it is NOW: changing the code reloads the table, and the
      // panel must show the new one rather than the row it was opened with.
      const fresh = data.schools.find((s) => s.id === panel.school.id)
        || panel.school;
      return joinCodePanel({
        school: fresh,
        reload,
        print: () => openPrintView(`/sponsor/join-sheet?school_id=${fresh.id}`),
        forChair: true,
        onDone: () => { panel = null; render(); },
        margin: "0",
      });
    }
    if (panel.kind === "payment") return paymentPanel(panel.school);
    if (panel.kind === "paid") {
      return el("div", { class: "panel" },
        el("h2", {}, `Payment recorded for ${panel.school.name}`),
        el("p", {}, "The Convention Book promises sponsors an email when their "
          + "check arrives. Here it is, ready to send."),
        emailDraft(panel.email, { heading: "Payment received email" }),
        el("div", { class: "btn-row" },
          button("Done", { variant: "btn--primary",
                           onclick: () => { panel = null; render(); } })));
    }
    if (panel.kind === "records") return recordsPanel(panel.school);
    return schoolPanel(panel.school || null);
  }

  /* A chapter has just been made, with its sponsors. Their login tokens are
   * on this screen ONCE (only a hash is stored), so everything the chair
   * needs to write to them is here together: the tokens, the join code, the
   * join sheet, and a drafted email to check and send by hand. */
  function createdPanel(created) {
    const shown = formatJoinCode(created.join_code);
    const sponsors = created.sponsors || [];
    return el("div", { class: "panel" },
      el("h2", {}, `${created.name} added`),
      el("div", { class: "banner banner--info", style: "margin-bottom:var(--space-5)" },
        el("span", { class: "banner__label" }, "Shown once"),
        el("span", {}, "Copy the email below before you leave this page. The "
          + "login tokens cannot be shown again; if they are lost, issue new "
          + "ones from the chapter's roster.")),
      sponsors.length
        ? table([
            { key: "name", label: "Sponsor",
              render: (row) => `${row.first_name} ${row.last_name}` },
            { key: "code", label: "Login token",
              render: (row) => el("span", { class: "mono" }, row.code) },
            { key: "email", label: "Sign-in codes go to" },
          ], sponsors, { caption: "Sponsor login tokens" })
        : el("p", { class: "muted" }, "No sponsors yet. Add them from the "
            + "chapter's roster with Add the sponsor."),
      el("p", {}, el("span", { class: "label" }, "Join code "),
        el("span", { class: "mono" }, shown)),
      folderNote(created.forms_folder),
      el("div", { class: "btn-row" },
        button("Download the join sheet (PDF)", {
          onclick: () => api.postFile("/sponsor/join-sheet.pdf",
                                      { school_id: created.id },
                                      "join-sheet.pdf"),
        }),
        button("Print the join sheet", {
          variant: "btn--quiet",
          onclick: () => openPrintView(`/sponsor/join-sheet?school_id=${created.id}`),
        })),
      emailDraft(created.email, { heading: "Welcome email" }),
      el("div", { class: "btn-row" },
        el("a", { class: "btn", href: `#/roster/${created.id}` }, "Open the roster"),
        button("Done", { variant: "btn--primary",
                         onclick: () => { panel = null; render(); } })));
  }

  /* The chapter's scanned-forms folder: made and shared with the sponsors as
   * the chapter was created. A share Drive refused is named here and in the
   * email, so nobody finds out from a sponsor a week later. */
  function folderNote(folder) {
    if (!folder) return null;
    const failed = folder.failed || [];
    return el("div", { style: "margin-bottom:var(--space-5)" },
      folder.url
        ? el("p", {}, el("span", { class: "label" }, "Scanned forms folder "),
            el("a", { href: folder.url, target: "_blank", rel: "noreferrer" },
              "Open in Drive ↗"))
        : el("p", { class: "muted" }, "The scanned-forms folder could not be made"
            + (folder.error ? `: ${folder.error}` : ".")
            + " Try again from Scans."),
      failed.length
        ? el("div", { class: "banner banner--info" },
            el("span", { class: "banner__label" }, "Not shared"),
            el("span", {}, "Drive would not share the folder with "
              + failed.map((f) => `${f.name || f.email} (${f.email})`).join(", ")
              + ". Usually the address is not a Google account. The email "
              + "below says so; share it by hand or change their sign-in "
              + "email and choose Share again on Scans."))
        : null);
  }

  function paymentPanel(school) {
    let errors = [];
    // The `$` sits in the field rather than in help text underneath, the same
    // way Settings → Values renders a fee. Help text under a label pushes the
    // input out of line with its neighbours in the grid.
    const amount = input({ inputmode: "decimal", placeholder: "e.g., 2500.00" });
    const reference = input({ placeholder: "Check number" });
    const received = el("input", { type: "date" });
    const note = input({ placeholder: "Anything worth remembering" });

    const wrap = el("div", { class: "panel" });

    function draw() {
      clear(wrap);
      add(wrap, 
        el("h2", {}, `Record a payment from ${school.name}`),
        el("p", { class: "muted" },
          "Enter the exact amount received. Payments are never edited — a " +
          "correction is a new entry, and a refund is a negative one."),
        errors.length ? errorSummary(errors) : null,
        el("div", { class: "grid" },
          el("div", { class: "span-3" },
            field({ id: "amount", label: "Amount", required: true,
                    control: el("span", { class: "input-prefix" },
                                el("span", {}, "$"), amount) })),
          el("div", { class: "span-3" },
            field({ id: "reference", label: "Check number", control: reference })),
          el("div", { class: "span-3" },
            field({ id: "received", label: "Date received", control: received })),
          el("div", { class: "span-3" },
            field({ id: "note", label: "Note", control: note }))),
        el("div", { class: "btn-row" },
          button("Record payment", {
            variant: "btn--primary",
            onclick: async () => {
              errors = [];
              const dollars = Number(String(amount.value).replace(/[$,\s]/g, ""));
              if (!Number.isFinite(dollars) || dollars === 0) {
                errors = ["Enter the amount received, in dollars. " +
                          "A refund is entered as a negative number."];
                draw();
                return;
              }
              try {
                const result = await api.post("/admin/payments", {
                  school_id: school.id,
                  amount_cents: Math.round(dollars * 100),
                  method: "check",
                  reference: reference.value || null,
                  received_on: received.value || null,
                  note: note.value || null,
                });
                panel = result.email
                  ? { kind: "paid", school, email: result.email } : null;
                await reload();
              } catch (error) {
                errors = error.errors && error.errors.length
                  ? error.errors : [error.message];
                draw();
              }
            },
          }),
          button("Cancel", { onclick: () => { panel = null; render(); } })));
    }

    draw();
    return wrap;
  }

  /* Every payment recorded against one chapter, and its discount.
   *
   * Payments are APPEND-ONLY: a correction is another row, and a refund is a
   * negative one. That makes this list the answer to "why is the balance
   * that?", which is a question asked in March with somebody's cheque stub in
   * hand, and it is the reason the rows carry who entered each one and when.
   */
  function recordsPanel(school) {
    const wrap = el("div", { class: "panel" });
    add(wrap, el("h2", {}, `Records for ${school.name}`),
              loadingRows(3, "Loading records"));

    api.get(`/admin/payments?school_id=${school.id}`).then((data) => {
      const rows = data.payments || [];
      const paid = rows.reduce((sum, row) => sum + row.amount_cents, 0);

      clear(wrap);
      add(wrap,
        el("h2", {}, `Records for ${school.name}`),

        el("dl", { class: "detail", style: "margin-bottom:var(--space-6)" },
          el("dt", {}, "Owed"),
          el("dd", { class: "mono" }, school.billing_exempt
            ? "Not billed" : money(school.amount_owed_cents)),
          el("dt", {}, "Paid"),
          el("dd", { class: "mono" }, money(paid)),
          el("dt", {}, "Balance"),
          el("dd", { class: "mono" }, school.billing_exempt
            ? "—" : money((school.amount_owed_cents || 0) - paid)),
          ...(school.discount_cents
            ? [el("dt", {}, "Discount"),
               el("dd", {}, el("span", { class: "mono" },
                              money(school.discount_cents)),
                 school.discount_reason
                   ? el("span", { class: "small muted" },
                        ` — ${school.discount_reason}`)
                   : null)]
            : [])),

        rows.length
          ? table([
              { key: "received_on", label: "Received",
                render: (row) => row.received_on
                  ? localDate(row.received_on) : "—" },
              { key: "amount_cents", label: "Amount", num: true,
                render: (row) => el("span", { class: "mono" },
                                    money(row.amount_cents)) },
              { key: "reference", label: "Check", render: (row) => row.reference || "—" },
              { key: "note", label: "Note", render: (row) => row.note || "—" },
              { key: "recorded_by", label: "Recorded by",
                render: (row) => el("span", {},
                  [row.recorded_by_first, row.recorded_by_last]
                    .filter(Boolean).join(" ") || "—",
                  // Two different dates, and a dispute needs both: the day
                  // written on the cheque, and the moment somebody entered it.
                  row.created_at
                    ? el("span", { class: "small muted" },
                        `, ${localDate(row.created_at, { withTime: true })}`)
                    : null) },
            ], rows, { caption: `Payments from ${school.name}` })
          : el("p", { class: "muted" },
               "Nothing recorded yet. A payment entered here would appear in "
               + "this list, and the balance above would move with it."),

        /* WHY THE BALANCE MOVED, not just what arrived.
         *
         * The payments above say what came in. This says what changed the
         * amount OWED — a delegate added, somebody cancelled, a discount
         * applied — which is the half of the argument that was missing when a
         * sponsor rings up in March disagreeing with a figure. Both halves in
         * one place, because the dispute is about the difference between them.
         */
        el("h3", { class: "label label--ink", style: "margin-top:var(--space-6)" },
           "What changed this chapter"),
        historyBlock(school),

        el("div", { class: "btn-row" },
          button("Record a payment", {
            variant: "btn--primary",
            onclick: () => { panel = { kind: "payment", school }; render(); },
          }),
          button("Close", { variant: "btn--quiet",
                            onclick: () => { panel = null; render(); } })));
    }).catch((error) => {
      clear(wrap);
      add(wrap, el("h2", {}, `Records for ${school.name}`),
                errorSummary([error.message]),
                el("div", { class: "btn-row" },
                  button("Close", { variant: "btn--quiet",
                                    onclick: () => { panel = null; render(); } })));
    });

    return wrap;
  }

  /* Fetched separately and drawn where it lands, so a slow second request
   * cannot hold up the payments the panel is mostly opened for. */
  function historyBlock(school) {
    const host_ = el("div", {}, el("p", { class: "muted" }, "Loading…"));

    api.get(`/admin/schools/${school.id}/history`).then((data) => {
      const history = data.history || [];
      clear(host_);
      if (!history.length) {
        add(host_, el("p", { class: "muted" },
          "Nothing recorded yet. Adding people, cancelling them, and changing "
          + "a discount all appear here."));
        return;
      }
      add(host_, el("ul", { class: "history" },
        ...history.map((entry) => el("li", {},
          el("span", { class: "history__when small muted" },
             localDate(entry.ts_utc, { withTime: true })),
          el("span", {}, entry.summary)))));
    }).catch((error) => {
      clear(host_);
      add(host_, el("p", { class: "small muted" },
                    `Could not load the history: ${error.message}`));
    });

    return host_;
  }

  /* Adding a chapter is what the chair copies from the CAJCL Database: its
   * name and level, a city only when two chapters share a name, and each
   * sponsor's name, email and phone. Everything else the sponsors do.
   *
   * Correcting one adds the money: a percentage discount (the Book's 75% for a
   * new school), a fixed one, and "not billed". `existing` is null when adding.
   */
  function schoolPanel(existing) {
    const editing = existing !== null;
    let errors = [];
    const name = input({ id: "school-name", placeholder: "e.g. University High School",
                         value: editing ? existing.name : "" });
    const city = input({ id: "school-city",
                         value: editing ? existing.city || "" : "" });
    const level = select([["", "Choose one"], ["HS", "High school"],
                          ["MS", "Middle school"]], { id: "school-level" });
    level.value = editing ? existing.level || "" : "";

    // Editing only.
    const exempt = el("input", { type: "checkbox" });
    if (editing && existing.billing_exempt) exempt.checked = true;
    const percent = input({ id: "discount-percent", inputmode: "numeric", placeholder: "0",
      value: editing && existing.discount_percent ? String(existing.discount_percent) : "" });
    const discount = input({
      id: "discount", inputmode: "decimal", placeholder: "0.00",
      value: editing && existing.discount_cents && !existing.discount_percent
        ? (existing.discount_cents / 100).toFixed(2) : "",
    });
    const reason = input({ id: "reason", value: editing ? existing.discount_reason || "" : "" });

    // Adding only: one sponsor row to start, more with "Add a sponsor".
    const sponsors = [];
    function sponsorRow() {
      const row = {
        first: input({ autocomplete: "off" }),
        last: input({ autocomplete: "off" }),
        email: input({ type: "email", autocomplete: "off" }),
        phone: input({ type: "tel", autocomplete: "off" }),
      };
      sponsors.push(row);
      return row;
    }
    if (!editing) sponsorRow();

    const wrap = el("div", { class: "panel" });

    function sponsorFields() {
      return el("div", { class: "sponsor-rows" },
        ...sponsors.map((row, index) => {
          const id = (key) => `sponsor-${index}-${key}`;
          row.first.id = id("first"); row.last.id = id("last");
          row.email.id = id("email"); row.phone.id = id("phone");
          return el("div", { class: "sponsor-row" },
            field({ id: id("first"), label: "First name", required: true, control: row.first }),
            field({ id: id("last"), label: "Last name", required: true, control: row.last }),
            field({ id: id("email"), label: "Email", required: true, control: row.email }),
            field({ id: id("phone"), label: "Phone", control: row.phone }),
            sponsors.length > 1
              ? button("Remove", { variant: "btn--small btn--quiet",
                  onclick: () => { sponsors.splice(index, 1); draw(); } })
              : el("span", {}));
        }));
    }

    function draw() {
      clear(wrap);
      add(wrap,
        el("h2", {}, editing ? `Edit ${existing.name}` : "Add a chapter"),
        el("p", { class: "muted" },
          editing
            ? "Changing the name changes it everywhere, including on sheets "
              + "printed from now on. Nobody's login token is affected."
            : "Copy these from the CAJCL Database once the chapter is in good "
              + "standing. A school with both middle and high school delegates "
              + "registers twice."),
        errors.length ? errorSummary(errors) : null,
        el("div", { class: "grid" },
          el("div", { class: "span-5" },
            field({ id: "school-name", label: "Chapter name", required: true, control: name })),
          el("div", { class: "span-3" },
            field({ id: "school-level", label: "Level", required: true, control: level })),
          el("div", { class: "span-4" },
            field({ id: "school-city", label: "City",
                    help: "Only if another chapter has the same name.",
                    control: city }))),
        editing ? null : el("h3", { class: "label label--ink" }, "Sponsors"),
        editing ? null : el("p", { class: "small muted" },
          "Each sponsor gets their own login token. Their sign-in codes go to "
          + "the email you type here. The phone is for emergencies only."),
        editing ? null : sponsorFields(),
        editing || sponsors.length >= 4 ? null : el("div", { class: "btn-row" },
          button("Add a sponsor", { variant: "btn--small",
                                    onclick: () => { sponsorRow(); draw(); } })),
        editing ? el("div", { class: "grid" },
          el("div", { class: "span-3" },
            field({ id: "discount-percent", label: "Discount (%)",
                    control: el("span", { class: "input-prefix" }, percent,
                                el("span", {}, "%")) })),
          el("div", { class: "span-3" },
            field({ id: "discount", label: "Discount ($)",
                    control: el("span", { class: "input-prefix" },
                                el("span", {}, "$"), discount) })),
          el("div", { class: "span-6" },
            field({ id: "reason", label: "Discount reason", control: reason }))) : null,
        editing ? el("div", { class: "btn-row" },
          button("New school: 75% off", { variant: "btn--small btn--quiet",
            onclick: () => { percent.value = "75";
                             if (!reason.value) reason.value = "New school"; } })) : null,
        editing ? el("label", { class: "choice" }, exempt,
          el("span", {},
            el("span", { class: "choice__name" }, "This chapter is not billed"),
            el("span", { class: "choice__why" },
              "Rare: a chapter that attends but pays nothing at all. SCL members "
              + "inside a chapter are never billed anyway."))) : null,
        el("div", { class: "btn-row" },
          button(editing ? "Save changes" : "Add the chapter", {
            variant: "btn--primary",
            onclick: async () => {
              errors = [];
              try {
                if (editing) {
                  const dollars = Number(String(discount.value || 0)
                    .replace(/[$,\s]/g, "")) || 0;
                  await api.patch(`/admin/schools/${existing.id}`, {
                    name: name.value.trim(), city: city.value.trim(),
                    level: level.value,
                    billing_exempt: exempt.checked,
                    discount_percent: Number(percent.value || 0),
                    discount_cents: Math.round(dollars * 100),
                    discount_reason: reason.value.trim() || null,
                  });
                  panel = null;
                } else {
                  const created = await api.post("/admin/schools", {
                    name: name.value.trim(), city: city.value.trim(),
                    level: level.value,
                    sponsors: sponsors.map((row) => ({
                      first_name: row.first.value.trim(),
                      last_name: row.last.value.trim(),
                      email: row.email.value.trim(),
                      phone: row.phone.value.trim() || null,
                    })),
                  });
                  panel = { kind: "created", created };
                }
                await reload();
              } catch (error) {
                errors = error.errors && error.errors.length
                  ? error.errors : [error.message];
                draw();
              }
            },
          }),
          button("Cancel", { onclick: () => { panel = null; render(); } })));
    }

    draw();
    return wrap;
  }

  function compare(a, b) {
    const direction = sort.direction === "asc" ? 1 : -1;
    const pick = (row) => {
      if (sort.key === "complete") {
        const done = (row.delegates_complete || 0) + (row.adults_complete || 0);
        const total = (row.delegates_active || 0) + (row.adults_active || 0);
        return total ? done / total : -1;
      }
      if (sort.key === "balance") {
        return (row.amount_owed_cents || 0) - (row.amount_paid_cents || 0);
      }
      const value = row[sort.key];
      return typeof value === "number" ? value
        : String(value === null || value === undefined ? "" : value).toLowerCase();
    };
    const left = pick(a); const right = pick(b);
    return left < right ? -direction : left > right ? direction : 0;
  }
}
