/* The sponsor's roster.
 *
 * One table of thirty people, from ONE query. Compact enough that thirty rows
 * fit on a laptop without scrolling, and a labelled row-group on a phone rather
 * than a table scrolled sideways.
 */

import * as api from "../api.js";
import { add, el, clear, table, button, emptyState, loadingRows,
         fullName, personNumber, ask, check, tell, nextSort,
         field, input, select, localDate } from "../ui.js";
import { state, route, hasScope, adopt } from "../main.js";
import { joinCodePanel } from "./joincode.js";
import { emailDraft } from "../draft.js";

/* The chair's own login token, once typed for Edit, kept for this sitting
 * only: memory, never storage, gone on reload. */
const stepUp = { code: null };

export async function rosterPage(host, params = []) {
  // Set when a chapter is named in the URL. A sponsor reaching their own
  // roster leaves it null and the server uses their school.
  const schoolId = params[0] ? Number(params[0]) : null;
  // WHO IS LOOKING, not which URL they used. This decides whether the page is
  // the chair's read-only view of somebody else's chapter or a sponsor's own
  // working roster, and it used to be `schoolId !== null` -- which was the
  // same question until a sponsor could cover a second chapter. Reaching that
  // one names it in the URL, and it is still their roster to work on.
  const asChair = schoolId !== null && hasScope("registration");
  // A person to scroll to and highlight, named in the URL by the audit log.
  const focusId = params[1] ? Number(params[1]) : null;
  const path = asChair ? `/sponsor/roster?school_id=${schoolId}` : "/sponsor/roster";

  let data = null;
  const UNSORTED = { key: "last_name", direction: "asc" };
  let sort = { ...UNSORTED };
  let showCancelled = false;
  // Who is ticked, for a code reissue ("reissue") or for marking forms
  // ("forms", chairs only). Null until one is turned on, so the roster is not
  // covered in checkboxes for a job most days do not involve.
  let selecting = null;
  const picked = new Set();
  // Set by whichever bar is showing: refreshes its count and buttons when a
  // row is ticked, without re-rendering the page.
  let updateBar = () => {};

  add(host, loadingRows(8, "Loading the roster"));
  data = await api.get(path, { statusHost: host });
  // A cancelled person is hidden until asked for; showing them is the only way
  // a link to one can land anywhere.
  if (focusId && data.people.some((p) => p.id === focusId
                                   && p.approval !== "pending"
                                   && p.status !== "active")) {
    showCancelled = true;
  }
  render();
  if (focusId) showPerson(focusId);

  function showPerson(id) {
    const row = host.querySelector(`tr[data-id="${id}"]`);
    if (!row) {
      host.prepend(el("div", { class: "banner banner--info",
                               style: "margin-bottom:1.5rem" },
        el("span", { class: "banner__label" }, "Not on this roster"),
        el("span", {}, `Person #${id} is not listed here. They may belong to `
                     + "another chapter, or be an administrator.")));
      return;
    }
    row.classList.add("is-target");
    row.scrollIntoView({ block: "center" });
  }

  async function reload() {
    data = await api.get(path);
    render();
  }

  function render() {
    clear(host);
    const school = data.school;
    const stats = data.stats || {};

    // STUDENTS WHO JOINED WITH THE CODE AND ARE WAITING live in their own
    // panel, not among the roster. They are not billed or counted until
    // approved, so a row that looked like everybody else's would mislead.
    const waiting = data.people.filter(
      (p) => p.approval === "pending" && p.status === "active");

    const people = data.people
      .filter((p) => p.approval !== "pending")
      .filter((p) => showCancelled || p.status === "active")
      .sort(compare);

    const cancelledCount = data.people.filter(
      (p) => p.approval !== "pending" && p.status !== "active").length;

    add(host,
      asChair
        ? el("p", {}, el("a", { href: "#/overview" }, "← All chapters"))
        : null,

      // A chapter with no active sponsor is a real state -- the sponsor
      // cancelled, or the chapter was created before anyone was named -- and it
      // is worth saying out loud, because nobody can sign in to work on it.
      asChair && !sponsorOf(data.people)
        ? el("div", { class: "banner banner--info", style: "margin-bottom:1.5rem" },
            el("span", { class: "banner__label" }, "No sponsor"),
            el("span", {}, "Nobody can sign in to manage this chapter's roster "
                         + "or receive its invoice."),
            // Used to say "add one from Settings", which was wrong twice:
            // Settings is admin-only, and Settings → Roles grants a role to
            // somebody who already has an account. This makes the account.
            button("Add sponsor", {
              variant: "btn--small btn--primary",
              onclick: () => addSponsor(school),
            }),
            // The other way a chapter gets a sponsor: somebody who already
            // sponsors one. A teacher covering two schools in a district does
            // not want, and should not have, two accounts and two codes.
            button("Use existing sponsor", {
              variant: "btn--small",
              onclick: () => shareSponsor(school),
            }))
        : null,

      substitutionBanner(),

      el("section", { class: "grid" },
        el("div", { class: "span-8" },
          el("h1", {}, asChair ? school.name : "Roster"),
          chapterSwitch(school),
          el("p", { class: "lede" },
            asChair
              ? "Everyone this chapter is bringing. To mark forms received, "
                + "choose Mark forms and tick the people."
              : "Students and adults join with your chapter's join code. Once "
                + "someone has finished their sheet, check it and approve them; "
                + "after that only you can change their registration. Forms "
                + "show as received once the Registration Chairs have checked "
                + "them."),
          formsFolderLink(school)),
        el("div", { class: "span-4" },
          el("dl", { class: "detail" },
            el("dt", {}, "Delegates"), el("dd", { class: "mono" }, stats.delegates_active || 0),
            el("dt", {}, "Adults"), el("dd", { class: "mono" }, stats.adults_active || 0),
            waiting.length
              ? el("dt", {}, "Waiting")
              : null,
            waiting.length
              ? el("dd", { class: "mono" }, waiting.length)
              : null,
            el("dt", {}, "Complete"),
            el("dd", { class: "mono" },
              `${(stats.delegates_complete || 0) + (stats.adults_complete || 0)}`)))),

      // THE PREFERRED WAY IN, so it comes first and carries the weight. Pasting
      // a roster still works and is one button away.
      joinCodePanel({
        school,
        reload,
        forChair: asChair,
        print: () => openPrintView(asChair
          ? `/sponsor/join-sheet?school_id=${schoolId}`
          : "/sponsor/join-sheet"),
      }),

      waiting.length ? pendingPanel(waiting, school) : null,

      el("div", { class: "btn-row" },
        // A chair gets this too. A sponsor whose spreadsheet will not paste is
        // a support call, and until this existed the only answer was to find a
        // president to sign in as them.
        el("a", { class: "btn",
                  href: asChair ? `#/roster/${schoolId}/import` : "#/roster/import" },
          "Paste roster"),
        button("Add person", { onclick: () => addPerson(school) }),
        asChair ? null
          : el("a", { class: "btn",
                      href: schoolId ? `#/invoice/${schoolId}` : "#/invoice" },
               "View invoice"),
        el("a", { class: "btn",
                  href: asChair ? `#/teams/${schoolId}` : "#/teams" },
          "Teams and potluck"),
        button("Preview packet", {
          // The warning used to be a paragraph under the button row, where
          // nothing connected it to this button. Asked at the moment of
          // clicking, it is unmissable and it is about the thing being done.
          onclick: async () => {
            const ok = await check({
              title: "Preview the packet",
              body: ["The sheets show blocks where the login tokens would be.",
                     "To give someone a working sheet, use Issue new codes."],
              confirmLabel: "Show preview",
            });
            if (!ok) return;
            openPrintView(asChair
              ? `/sponsor/packet?school_id=${schoolId}`
              : "/sponsor/packet");
          },
        }),
        hasScope("registration") && selecting !== "reissue"
          ? button(selecting === "forms" ? "Done marking" : "Mark forms", {
              variant: selecting === "forms" ? "btn--quiet" : "",
              onclick: () => {
                selecting = selecting === "forms" ? null : "forms";
                picked.clear();
                render();
              },
            })
          : null,
        selecting !== "forms"
          ? button(selecting === "reissue" ? "Cancel reissue" : "Issue new codes", {
              variant: selecting === "reissue" ? "btn--quiet" : "",
              onclick: () => {
                selecting = selecting === "reissue" ? null : "reissue";
                picked.clear();
                render();
              },
            })
          : null,
        cancelledCount
          ? button(showCancelled
              ? "Hide cancelled"
              : `Show ${cancelledCount} cancelled`, {
              variant: "btn--quiet",
              onclick: () => { showCancelled = !showCancelled; render(); },
            })
          : null),

      chapterNote(school),
      selecting === "reissue" ? reissueBar(people) : null,
      selecting === "forms" ? formsBar(people) : null,

      people.length
        ? table(columns(), people, {
            sort,
            onSort: changeSort,
            rowId: (row) => row.id,
            rowClass: (row) => [
              row.status !== "active" ? "is-inactive" : null,
              row.person_type === "adult" ? "is-adult" : null,
            ].filter(Boolean).join(" ") || null,
            caption: `Roster for ${school.name}`,
          })
        : waiting.length
          ? null
          : emptyState(
              "No delegates yet",
              "Give the join sheet above to each student once their signed "
              + "forms are in. They register themselves, and you approve them "
              + "here. Or paste a roster.",
              el("a", { class: "btn", href: "#/roster/import" },
                "Paste roster")),
    );
  }

  /* People who joined with the chapter's join code and are waiting for the
   * sponsor. They can already fill in their sheet; nothing about them counts
   * toward the invoice or the totals until they are approved, and approval
   * waits until their sheet is finished (Convention Book, Step 3). Denying one
   * removes everything they entered.
   *
   * A chair sees the list but not the buttons: whether someone belongs in a
   * chapter is the sponsor's call. */
  function pendingPanel(waiting, school) {
    const rows = [...waiting].sort(compare);
    const ready = rows.filter(finished);
    return el("section", { class: "panel", style: "margin-bottom:1.5rem" },
      el("h2", {}, `Waiting for approval (${rows.length})`),
      el("p", { class: "small muted" },
        "They joined with your join code and are not on your invoice yet. "
        + "Approve each one once their sheet is finished and correct. Denying "
        + "someone removes everything they entered."),
      table([
        { key: "name", label: "Name", sortable: true,
          render: (row) => el("span", {}, fullName(row), sayIt(row)) },
        { key: "position", label: "Position", render: (row) => position(row) },
        { key: "grade", label: "Grade", render: (row) => row.grade || "—" },
        { key: "latin_level", label: "Latin",
          render: (row) => row.latin_level || "—" },
        { key: "joined_at", label: "Joined", sortable: true,
          render: (row) => el("span", { style: "white-space:nowrap" }, joinedText(row.joined_at)) },
        { key: "form_status", label: "Sheet", render: formState },
        { key: "actions", label: "Actions",
          render: (row) => asChair
            ? el("span", { class: "muted" }, "—")
            : el("span", { class: "row-actions" },
                finished(row)
                  ? button("Approve", {
                      variant: "btn--small btn--primary",
                      onclick: () => approve(row),
                    })
                  : null,
                button("Deny", {
                  variant: "btn--small btn--danger",
                  onclick: () => deny(row),
                }),
                button("New code", {
                  variant: "btn--small btn--quiet",
                  onclick: () => regenerate(row),
                })) },
      ], rows, { rowId: (row) => row.id, sort, onSort: changeSort,
                 caption: `Waiting for approval at ${school.name}` }),
      asChair || ready.length < 2
        ? null
        : el("div", { class: "btn-row" },
            button(`Approve all ${ready.length} finished`, {
              onclick: () => approveAll(ready.length, school),
            })));
  }

  /* Finished their part online: the sheet submitted, or waived by a chair.
   * SCL adults have no sheet. */
  function finished(row) {
    return row.form_status === "submitted" || !!row.activity_sheet_waived
      || (row.person_type === "adult" && row.adult_type === "scl");
  }

  async function approveAll(count, school) {
    const ok = await check({
      title: `Approve all ${count}?`,
      body: "Everyone with a finished sheet joins your roster and invoice, and "
          + "can no longer change their own registration. Anyone still "
          + "working on theirs is left alone.",
      confirmLabel: "Approve them",
    });
    if (!ok) return;
    try {
      await api.post("/sponsor/approve-all", { school_id: school.id });
      await reload();
    } catch (error) {
      await tell({ body: error.message });
    }
  }

  async function approve(row) {
    try {
      await api.post(`/sponsor/people/${row.id}/approve`, {});
      await reload();
    } catch (error) {
      await tell({ body: error.message });
    }
  }

  async function deny(row) {
    const ok = await check({
      title: `Deny ${fullName(row)}?`,
      body: ["Everything they entered is removed, and their login token stops "
             + "working. This cannot be undone.",
             "If they still want to come they can join again with the code."],
      confirmLabel: "Deny and remove", cancelLabel: "Keep waiting",
      danger: true,
    });
    if (!ok) return;
    try {
      await api.post(`/sponsor/people/${row.id}/deny`, {});
      await reload();
    } catch (error) {
      await tell({ body: error.message });
    }
  }

  /* EDIT: everything about one person in one place.
   *
   * Details (name, pronunciation, grade, Latin level, sign-in email) are saved
   * with the Save button. Everything below them takes effect at once: approve
   * or unlock, waive or require each form, mark scans and paper (chairs),
   * chapter leader, and opening the site as them. The roster reloads when the
   * dialog closes if anything changed. */
  async function editPerson(row) {
    let changed = false;
    const delegate = row.person_type === "delegate";
    const chair = hasScope("registration");
    const first = input({ value: row.first_name || "" });
    const middle = input({ value: row.middle_name || "" });
    const last = input({ value: row.last_name || "" });
    const suffix = input({ value: row.suffix || "" });
    const say = input({ value: row.pronunciation || "", maxlength: "100" });
    const middleSchool = data.school && data.school.level === "MS";
    const grade = select([["", "Not set"],
      ...(middleSchool ? [6, 7, 8] : [9, 10, 11, 12]).map((g) => [String(g), String(g)])]);
    grade.value = row.grade ? String(row.grade) : "";
    const level = select([["", "Not set"],
      ...(middleSchool ? ["MS-1", "MS-2", "MS-3"]
                       : ["HS-1", "HS-2", "HS-3", "HS-Adv"]).map((l) => [l, l])]);
    level.value = row.latin_level || "";
    const email = input({ type: "email", value: row.login_email || row.email || "" });
    const showEmail = chair && row.signs_in_with_email;

    async function act(path, body = {}) {
      try {
        await api.post(path, body);
        changed = true;
        return true;
      } catch (error) {
        await tell({ body: error.message });
        return false;
      }
    }

    /* One line of the Registration section: what it is, where it stands, and
     * the buttons that change it. `state()` is re-read after each press. */
    function line(label, state, buttons) {
      const status = el("span", { class: "edit-line__state" });
      const controls = el("span", { class: "row-actions" });
      const paint = () => {
        clear(status); add(status, state());
        clear(controls); add(controls, ...buttons().filter(Boolean));
      };
      paint();
      line.repaint.push(paint);
      return el("div", { class: "edit-line" },
        el("span", { class: "edit-line__label" }, label), status, controls);
    }
    line.repaint = [];
    const repaint = () => line.repaint.forEach((paint) => paint());

    const sheetLine = line(delegate ? "Activity sheet" : "Registration sheet",
      () => formState(row),
      () => [
        delegate && !row.activity_sheet_waived
          ? el("a", { class: "btn btn--small btn--quiet",
                      href: `#/activity-sheet/${row.id}` }, "Open sheet")
          : null,
        chair && delegate
          ? button(row.activity_sheet_waived ? "Require" : "Waive", {
              variant: "btn--small btn--quiet",
              onclick: async () => {
                if (await act(`/admin/people/${row.id}/waive-activity-sheet`,
                              { waived: !row.activity_sheet_waived })) {
                  row.activity_sheet_waived = row.activity_sheet_waived ? 0 : 1;
                  repaint();
                }
              },
            })
          : null,
        chair && (data.forms_closed || row.forms_unlocked)
          ? button(row.forms_unlocked ? "Close again" : "Reopen", {
              variant: "btn--small btn--quiet",
              onclick: async () => {
                if (await act(`/admin/people/${row.id}/unlock-forms`,
                              { unlocked: !row.forms_unlocked })) {
                  row.forms_unlocked = row.forms_unlocked ? 0 : 1;
                  repaint();
                }
              },
            })
          : null,
      ]);

    const approvalLine = row.adult_type === "sponsor" ? null : line("Approval",
      () => row.approved_at
        ? el("span", { class: "pill pill--done" }, "Approved")
        : el("span", { class: "pill" }, finished(row) ? "Ready to approve" : "Not yet"),
      () => [
        asChair && !chair ? null
          : row.approved_at
            ? button("Unlock", {
                variant: "btn--small btn--quiet",
                onclick: async () => {
                  if (await act(`/sponsor/people/${row.id}/unlock`)) {
                    row.approved_at = null;
                    repaint();
                  }
                },
              })
            : finished(row)
              ? button("Approve", {
                  variant: "btn--small btn--primary",
                  onclick: async () => {
                    if (await act(`/sponsor/people/${row.id}/approve`)) {
                      row.approved_at = new Date().toISOString();
                      row.approval = "approved";
                      repaint();
                    }
                  },
                })
              : null,
      ]);

    const forms = delegate
      ? [["Waiver", "student_waiver", "waiver"], ["Medical form", "medical", "medical"]]
      : [["Medical form", "medical", "medical"]];
    const formLines = forms.map(([label, formType, key]) => line(label,
      () => row[`${key}_waived`]
        ? el("span", { class: "pill" }, "Waived")
        : el("span", { class: "paper-state__row" },
            mark(row[`${key}_received`], "Scan"),
            mark(row[`${key}_paper`], "Paper")),
      () => !chair ? [] : row[`${key}_waived`]
        ? [button("Require", {
            variant: "btn--small btn--quiet",
            onclick: () => setForm(formType, key, "waive", false),
          })]
        : [
            button(row[`${key}_received`] ? "Scan not received" : "Scan received", {
              variant: "btn--small",
              onclick: () => setForm(formType, key, "scan", !row[`${key}_received`]),
            }),
            button(row[`${key}_paper`] ? "Paper not received" : "Paper received", {
              variant: "btn--small",
              onclick: () => setForm(formType, key, "paper", !row[`${key}_paper`]),
            }),
            button("Waive", {
              variant: "btn--small btn--quiet",
              onclick: () => setForm(formType, key, "waive", true),
            }),
          ]));

    async function setForm(formType, key, kind, received) {
      if (await act("/admin/paper-forms", {
        person_ids: [row.id], form_type: formType, kind, received })) {
        const column = { scan: "received", paper: "paper", waive: "waived" }[kind];
        row[`${key}_${column}`] = received ? 1 : 0;
        repaint();
      }
    }

    const leaderLine = delegate && row.approval === "approved" ? line("Chapter leader",
      () => row.is_chapter_leader
        ? el("span", { class: "pill pill--done" }, "Yes")
        : el("span", { class: "muted" }, "No"),
      () => [button(row.is_chapter_leader ? "Remove" : "Make chapter leader", {
        variant: "btn--small btn--quiet",
        onclick: async () => {
          if (await act(`/sponsor/people/${row.id}/chapter-leader`,
                        { granted: !row.is_chapter_leader })) {
            row.is_chapter_leader = row.is_chapter_leader ? 0 : 1;
            repaint();
          }
        },
      })]) : null;

    const asThem = hasScope("*") || (chair && !row.holds_global);
    let openAs = false;

    const save = await check({
      title: fullName(row),
      body: [
        el("h3", { class: "label label--ink" }, "Details"),
        el("div", { class: "grid" },
          el("div", { class: "span-6" }, field({ id: "edit-first", label: "First name", control: first })),
          el("div", { class: "span-6" }, field({ id: "edit-last", label: "Last name", control: last })),
          el("div", { class: "span-6" }, field({ id: "edit-middle", label: "Middle name", control: middle })),
          el("div", { class: "span-6" }, field({ id: "edit-suffix", label: "Suffix", control: suffix })),
          el("div", { class: "span-12" }, field({ id: "edit-say", label: "How to say their name", control: say })),
          delegate ? el("div", { class: "span-6" }, field({ id: "edit-grade", label: "Grade", control: grade })) : null,
          delegate ? el("div", { class: "span-6" }, field({ id: "edit-level", label: "Latin level", control: level })) : null,
          showEmail ? el("div", { class: "span-12" }, field({
            id: "edit-email", label: "Sign-in email", control: email,
            help: "Their sign-in codes go here." })) : null),
        el("h3", { class: "label label--ink" }, "Registration"),
        sheetLine, approvalLine, ...formLines, leaderLine,
        asThem
          ? el("p", {}, button(`Open the site as ${row.first_name || "them"}`, {
              variant: "btn--small btn--quiet",
              onclick: () => {
                openAs = true;
                const dialog = document.querySelector("dialog.dialog");
                if (dialog) dialog.close();
              },
            }))
          : null,
      ],
      confirmLabel: "Save details",
      cancelLabel: "Close",
    });

    if (openAs) { await impersonate(row); return; }
    if (save) {
      if (!first.value.trim() && !last.value.trim()) {
        await tell({ title: "That needs a name",
                     body: "Leave at least a first or last name, then try again." });
      } else {
        try {
          await api.patch(`/sponsor/people/${row.id}`, {
            first_name: first.value.trim(),
            middle_name: middle.value.trim() || null,
            last_name: last.value.trim(),
            suffix: suffix.value.trim() || null,
            pronunciation: say.value.trim() || null,
            ...(delegate ? {
              grade: grade.value ? Number(grade.value) : null,
              latin_level: level.value || null,
            } : {}),
          });
          changed = true;
          const wanted = email.value.trim();
          if (showEmail && wanted && wanted !== (row.login_email || row.email || "")) {
            await api.post(`/admin/people/${row.id}/login-email`, { email: wanted });
          }
        } catch (error) {
          await tell({ body: error.message });
        }
      }
    }
    if (changed) await reload();
  }

  function mark(ok, word) {
    return el("span", { class: ok ? "pill pill--done" : "pill pill--missing" },
      ok ? `${word} ✓` : `No ${word.toLowerCase()}`);
  }

  /* Add one person to a roster.
   *
   * Pasting is how a roster is BUILT; this is how it is corrected. A chapter
   * that gains one delegate in February should not have to paste a second list
   * and reason about what the de-duplicator will make of it.
   *
   * Their code is minted here and shown once, exactly like a reissue, because
   * there is no other moment at which it can be read.
   */
  async function addPerson(school) {
    const first = input({ id: "person-first", autocomplete: "off" });
    const last = input({ id: "person-last", autocomplete: "off" });
    const kind = select([["delegate", "Delegate"],
                         ["chaperone", "Chaperone"],
                         ["sponsor", "Sponsor"]], { id: "person-kind" });

    const ok = await check({
      title: `Add one person to ${school.name}`,
      body: [
        el("p", {}, "You will see their login token once, on the next screen. "
                  + "They fill in the rest themselves."),
        field({ id: "person-first", label: "First name", control: first,
                wide: true }),
        field({ id: "person-last", label: "Last name", control: last,
                wide: true }),
        field({ id: "person-kind", label: "They are a", control: kind,
                wide: true }),
      ],
      confirmLabel: "Add them",
    });
    if (!ok) return;

    if (!first.value.trim() && !last.value.trim()) {
      await tell({ title: "That needs a name",
                   body: "Give at least a first or last name, then try again." });
      return;
    }

    const delegate = kind.value === "delegate";
    let created;
    try {
      created = await api.post("/sponsor/people", {
        school_id: schoolId || undefined,
        first_name: first.value.trim(),
        last_name: last.value.trim(),
        person_type: delegate ? "delegate" : "adult",
        adult_type: delegate ? undefined : kind.value,
      });
    } catch (error) {
      await tell({ body: error.message });
      return;
    }

    showCode(`${created.first_name} ${created.last_name}`.trim(), created.code,
             `Give this to ${created.first_name || "them"} with their sheet.`,
             created.id);
  }

  /* One code, shown once, with nothing else on the screen to compete with it.
   * Used by everything that mints a code: a new sponsor, a new person, and a
   * reissue. */
  /* SUBSTITUTES. After activity sheets are due, each person removed opens one
   * place (student or adult) for a substitute; whoever fills it is marked.
   * There is no swap: remove, then add. See roster.check_substitution. */
  function substitutePill(row) {
    return row.is_substitute
      ? el("span", { class: "pill", style: "margin-left:.5rem" }, "Substitute")
      : null;
  }

  function substitutionBanner() {
    const subs = data.substitutions || {};
    if (!subs.active) return null;
    const closes = subs.closes ? localDate(subs.closes) : null;
    return el("div", { class: "banner banner--info", style: "margin-bottom:1.5rem" },
      el("span", { class: "banner__label" }, "Substitutions"),
      el("span", {}, subs.closed
        ? `Substitutions closed on ${closes}.`
        : "Activity sheets are past due. To bring someone new, remove the "
          + "person they replace first; the new person is marked as a "
          + `substitute. Open places: ${subs.delegates} student`
          + `${subs.delegates === 1 ? "" : "s"}, ${subs.adults} adult`
          + `${subs.adults === 1 ? "" : "s"}.`
          + (closes ? ` Last day: ${closes}.` : "")));
  }

  function showCode(name, code, note, personId = null, email = null) {
    clear(host);
    add(host, el("section", { class: "panel", role: "alertdialog",
                              "aria-label": `Login token for ${name}` },
      el("h2", {}, name),
      el("p", { class: "label" }, "Login token"),
      el("p", { class: "tabula__code mono", style: "font-size:1.5rem" }, code),
      el("p", {}, "It is shown only once. " + note),
      el("div", { class: "btn-row" },
        personId
          ? button("Print their sheet", {
              onclick: () => openPrintView("/sponsor/packet", {
                school_id: schoolId || undefined,
                codes: [{ person_id: personId, code }],
              }),
            })
          : null,
        personId
          ? button("Save as PDF (slow)", {
              variant: "btn--quiet",
              onclick: () => savePacketPdf(schoolId,
                                           [{ person_id: personId, code }]),
            })
          : null,
        button("Back to roster", {
          variant: "btn--primary",
          onclick: () => reload(),
        })),
      email ? emailDraft(email, { heading: "Welcome email" }) : null));
  }

  /* WHICH CHAPTER AM I LOOKING AT, when the answer is not always the same one.
   *
   * Almost every sponsor covers one chapter and never sees this. A sponsor who
   * has been given a second -- a teacher who moved schools mid-year, one person
   * covering a district's middle and high school -- gets a line of links, with
   * the one they are on marked. Without it the access is real and unreachable:
   * the roster opens on their own chapter and nothing offers the other.
   */
  function chapterSwitch(school) {
    const mine = (state.me && state.me.schools) || [];
    if (asChair || mine.length < 2) return null;

    return el("p", { class: "small muted", style: "margin-bottom:.5rem" },
      "Chapters you cover: ",
      ...mine.flatMap((entry, index) => [
        index ? " · " : "",
        entry.id === school.id
          ? el("strong", {}, entry.name)
          : el("a", { href: `#/roster/${entry.id}` }, entry.name),
      ]));
  }

  /* Give a sponsor at another chapter access to this one as well.
   *
   * A GRANT WIDENS REACH, NEVER PERMISSION. It says which chapters somebody's
   * existing sponsor scope applies to; it cannot give the scope itself, which
   * is why the list only offers people who already have it. The server refuses
   * anybody else rather than silently creating a row that would do nothing.
   */
  async function shareSponsor(school) {
    let data;
    try {
      data = await api.get(`/admin/schools/${school.id}/sponsors`);
    } catch (error) {
      await tell({ body: error.message });
      return;
    }

    const available = data.available || [];
    const granted = data.granted || [];

    if (!available.length && !granted.length) {
      await tell({
        title: "No other sponsors yet",
        body: "There is nobody at another chapter to share. Add this "
            + "chapter's own sponsor instead.",
      });
      return;
    }

    const who = select(
      available.map((row) => [String(row.id),
                              `${row.first_name} ${row.last_name} — ${row.school_name}`]),
      { id: "share-who" });
    const note = input({ id: "share-note" });

    const rows = el("div", {});
    for (const row of granted) {
      add(rows, el("div", { class: "catalog-item" },
        el("span", {},
          `${row.first_name} ${row.last_name}`,
          el("span", { class: "choice__why" },
            `Their own chapter is ${row.home_school_name}`
            + (row.note ? ` · ${row.note}` : ""))),
        button("Remove access", {
          variant: "btn--small btn--quiet btn--danger",
          onclick: async () => {
            const ok = await check({
              title: `Remove ${row.first_name}'s access to ${school.name}?`,
              body: "They keep their own chapter and their login token. This "
                  + "only stops them seeing this one.",
              confirmLabel: "Remove access", danger: true,
            });
            if (!ok) return;
            try {
              await api.del(`/admin/schools/${school.id}/sponsors/${row.person_id}`);
                await reload();
            } catch (error) { await tell({ body: error.message }); }
          },
        })));
    }

    const ok = await check({
      title: `Who else can act for ${school.name}?`,
      body: [
        el("p", {}, "For one person covering two chapters. They keep their own "
                  + "login token and can then manage this chapter too."),
        granted.length
          ? el("div", {},
              el("p", { class: "label label--ink" }, "Already covering it"),
              rows)
          : null,
        available.length
          ? field({ id: "share-who", label: "Sponsor", control: who, wide: true,
                    help: "Sponsors at other chapters." })
          : el("p", { class: "muted" }, "There is nobody else to add."),
        available.length
          ? field({ id: "share-note", label: "Reason (optional)", control: note,
                    wide: true })
          : null,
      ],
      confirmLabel: available.length ? "Give them access" : "Done",
      cancelLabel: "Close",
    });
    if (!ok || !available.length) return;

    try {
      await api.post(`/admin/schools/${school.id}/sponsors`, {
        person_id: Number(who.value),
        note: note.value.trim() || null,
      });
      await reload();
    } catch (error) {
      await tell({ body: error.message });
    }
  }

  /* Create a chapter's sponsor, and show their code once.
   *
   * A chair adds a chapter from the Chapters page, and until this existed the
   * chapter then sat there with nobody able to sign in to it. The code is
   * shown once and cannot be recovered, so it is displayed on its own with
   * nothing else competing for attention.
   */
  async function addSponsor(school) {
    const first = input({ id: "sponsor-first", autocomplete: "off" });
    const last = input({ id: "sponsor-last", autocomplete: "off" });
    const email = input({ id: "sponsor-email", type: "email",
                          autocomplete: "off" });
    const phone = input({ id: "sponsor-phone", type: "tel", autocomplete: "off" });

    const ok = await check({
      title: `Add the sponsor for ${school.name}`,
      body: [
        el("p", {}, "This creates their account and issues their login token. "
                  + "You will see the code once, on the next screen."),
        field({ id: "sponsor-first", label: "First name", required: true,
                control: first, wide: true }),
        field({ id: "sponsor-last", label: "Last name", required: true,
                control: last, wide: true }),
        field({ id: "sponsor-email", label: "Email", required: true,
                control: email, wide: true,
                help: "Their sign-in codes go here." }),
        field({ id: "sponsor-phone", label: "Phone", control: phone, wide: true,
                help: "For emergencies only." }),
      ],
      confirmLabel: "Create account",
    });
    if (!ok) return;

    if (!first.value.trim() && !last.value.trim()) {
      await tell({ title: "That needs a name",
                   body: "Give the sponsor at least a first or last name, then "
                       + "try again." });
      return;
    }

    let created;
    try {
      created = await api.post(`/admin/schools/${school.id}/people`, {
        first_name: first.value.trim(),
        last_name: last.value.trim(),
        email: email.value.trim(),
        phone: phone.value.trim() || null,
      });
    } catch (error) {
      await tell({ body: error.message });
      return;
    }

    showCode(`${created.first_name} ${created.last_name}`.trim(), created.code,
             "Send it with the email below, from state@uhsjcl.org.",
             created.id, created.email);
  }

  /* A note about the chapter, belonging to nobody in particular.
   *
   * Certamen machines, roughly when the bus gets in, that it has to leave by
   * four. None of it belongs on a delegate's row, and all of it was going into
   * emails that the person on the desk in March never saw.
   *
   * Deliberately a text box and not a time field: "some time after three,
   * depending on traffic" is the true answer, and a field that forces a
   * precision nobody has gets filled in with a lie.
   */
  function chapterNote(school) {
    const box = el("textarea", {
      id: "chapter-note", rows: "3",
      placeholder: "How many Certamen machines? Roughly when do you arrive? "
                 + "Anything the desk should know.",
    }, school.notes || "");
    const status = el("span", { class: "form-note", "aria-live": "polite" });

    return el("details", { class: "panel", style: "margin-bottom:1.5rem" },
      el("summary", {},
        el("span", { class: "label label--ink" }, "Chapter note"),
        school.notes
          ? el("span", { class: "small muted" }, `  ${school.notes.slice(0, 60)}`)
          : el("span", { class: "small muted" }, "  Nothing yet")),
      el("p", { class: "small muted" },
        "Read by the Registration Chairs and the check-in desk."),
      box,
      el("div", { class: "btn-row" },
        button("Save note", {
          onclick: async () => {
            try {
              const result = await api.put("/sponsor/chapter-note", {
                school_id: schoolId || undefined, note: box.value });
              school.notes = result.note;
              clear(status);
              add(status, "Saved.");
            } catch (error) {
              clear(status);
              status.className = "form-note form-note--unsaved";
              add(status, `Not saved: ${error.message}`);
            }
          },
        }),
        status));
  }

  function reissueBar(people) {
    const active = people.filter((p) => p.status === "active");
    const count = picked.size;
    const issue = button(count === 1 ? "Issue 1 new code" : `Issue ${count} new codes`, {
      variant: "btn--primary",
      disabled: count === 0,
      onclick: () => reissue(),
    });
    updateBar = () => {
      clear(issue);
      add(issue, picked.size === 1 ? "Issue 1 new code" : `Issue ${picked.size} new codes`);
      issue.disabled = picked.size === 0;
    };

    return el("div", { class: "panel", style: "margin-bottom:1.5rem" },
      el("h2", {}, "Issue new codes"),
      el("p", { class: "muted" },
        "Tick the people whose login token was lost or never handed out. "
        + "Their old tokens stop working at once, and they are signed out "
        + "everywhere."),
      el("div", { class: "btn-row" },
        button(`Select all ${active.length}`, {
          variant: "btn--small btn--quiet",
          onclick: () => {
            active.forEach((p) => picked.add(p.id));
            render();
          },
        }),
        button("Clear", {
          variant: "btn--small btn--quiet",
          onclick: () => { picked.clear(); render(); },
        }),
        issue));
  }

  /* Shows every new code once, with the print link for exactly those sheets.
   * The codes are not recoverable afterwards -- that is the whole reason this
   * screen exists -- so it does not go away on its own. */
  async function reissue() {
    const ids = [...picked];
    const names = data.people
      .filter((p) => picked.has(p.id))
      .map((p) => fullName(p));

    const ok = await check({
      title: `Issue new codes for ${ids.length} `
             + `${ids.length === 1 ? "person" : "people"}?`,
      // Named, not counted. Ticking the wrong row is the mistake this catches,
      // and a number cannot show it.
      body: [el("ul", {}, ...names.slice(0, 10).map((n) => el("li", {}, n))),
             names.length > 10 ? `…and ${names.length - 10} more` : null,
             "Their current codes stop working immediately."],
      confirmLabel: "Issue codes", danger: true,
    });
    if (!ok) return;

    let result;
    try {
      result = await api.post("/sponsor/regenerate-codes", {
        person_ids: ids, school_id: schoolId || undefined });
    } catch (error) {
      await tell({ body: error.message });
      return;
    }

    clear(host);
    add(host, el("section", { class: "panel", role: "alertdialog",
                              "aria-label": "New login tokens" },
      el("h2", {}, result.issued.length === 1
        ? "One new login token" : `${result.issued.length} new login tokens`),
      el("p", {}, "Print the sheets now: these are shown only once."),
      el("table", { class: "table" },
        el("thead", {}, el("tr", {},
          el("th", { scope: "col" }, "Name"),
          el("th", { scope: "col" }, "New code"))),
        el("tbody", {}, ...result.issued.map((row) => el("tr", {},
          el("td", {}, row.name),
          el("td", { class: "mono" }, row.code))))),
      el("div", { class: "btn-row" },
        // POSTED with the codes above. The GET version of this URL renders
        // blocks, because the stored code is an HMAC -- so the sheets it
        // produced were unusable, which is the opposite of what "print these
        // sheets" promises after a reissue.
        button("Print these sheets", {
          variant: "btn--primary",
          onclick: () => openPrintView("/sponsor/packet", {
            school_id: schoolId || undefined,
            codes: result.issued.map((row) => ({ person_id: row.person_id,
                                                 code: row.code })),
          }),
        }),
        button("Save as PDF (slow)", {
          variant: "btn--quiet",
          onclick: () => savePacketPdf(schoolId,
            result.issued.map((row) => ({ person_id: row.person_id,
                                          code: row.code }))),
        }),
        button("Done", {
          onclick: async () => {
            selecting = null;
            picked.clear();
            await reload();
          },
        }))));
  }

  function tickColumn() {
    return {
      key: "pick", label: selecting === "forms" ? "Select" : "Reissue",
      render: (row) => row.status !== "active"
        ? el("span", { class: "muted" }, "—")
        : el("input", {
            type: "checkbox",
            checked: picked.has(row.id),
            "aria-label": selecting === "forms"
              ? `Select ${fullName(row)}`
              : `Issue a new code for ${fullName(row)}`,
            onchange: (event) => {
              if (event.target.checked) picked.add(row.id);
              else picked.delete(row.id);
              // Only the bar's count and buttons change. Re-rendering the
              // page here made it jump on every tick.
              updateBar();
            },
          }),
    };
  }

  /* `data.school`, not `school`.
   *
   * `columns()` is a sibling of `render()`, not nested inside it, so the
   * `const school` declared there is not in scope here -- and reading it threw
   * "school is not defined" the first time a sponsor with people on their
   * roster opened this page. A chapter with an empty roster renders the empty
   * state instead of a table, never calls this, and looked fine.
   *
   * `data` is a closure variable of the page itself, so it IS in scope, and it
   * is the same object `render` reads from.
   */
  function columns() {
    const tick = selecting ? [tickColumn()] : [];
    const name = { key: "name", label: "Name", sortable: true,
      render: (row) => el("span", {},
        fullName(row),
        row.status !== "active"
          ? el("span", { class: "pill", style: "margin-left:.5rem" },
              row.status === "cancelled_paid" ? "Cancelled · paid" : "Cancelled")
          : null,
        row.is_chapter_leader
          ? el("span", { class: "pill pill--done", style: "margin-left:.5rem" },
              "Chapter leader")
          : null,
        substitutePill(row), notAttendingPill(row), sayIt(row)) };
    // The number printed on their sheet and shown on their account.
    const id = { key: "id", label: "ID", sortable: true,
      render: (row) => el("span", { class: "mono" }, personNumber(data.school, row)) };
    const rest = [
      { key: "joined_at", label: "Joined", sortable: true,
        render: (row) => el("span", { style: "white-space:nowrap" }, joinedText(row.joined_at)) },
      { key: "form_status", label: "Sheet", sortable: true, render: formState },
      { key: "approved_at", label: "Approved", render: approvalState },
      { key: "paper", label: "Forms", render: (row) => paperState(row) },
      { key: "actions", label: "Actions", render: (row) => actions(row) },
    ];
    if (asChair) {
      return [...tick, name, id,
        { key: "position", label: "Position", sortable: true,
          render: (row) => position(row) }, ...rest];
    }
    return [...tick, name, id,
      { key: "position", label: "Position", sortable: true,
        render: (row) => position(row) },
      { key: "grade", label: "Grade", render: (row) => row.grade || "—" },
      { key: "latin_level", label: "Latin", render: (row) => row.latin_level || "—" },
      ...rest];
  }

  /* Where their own sheet has got to: Not started (never signed in), In
   * progress (signed in, not submitted), Finished, or Waived (a chair decided
   * they need none). SCL adults have no sheet. */
  function formState(row) {
    if (row.person_type === "adult" && row.adult_type === "scl") {
      return el("span", { class: "muted" }, "None needed");
    }
    const word = row.activity_sheet_waived ? ["", "Waived"]
      : row.form_status === "submitted" ? ["pill--done", "Finished"]
      : row.has_signed_in ? ["", "In progress"]
      : ["pill--missing", "Not started"];
    return el("span", {},
      el("span", { class: `pill ${word[0]}`.trim() }, word[1]),
      row.forms_unlocked
        ? el("span", { class: "pill", style: "margin-left:.35rem" }, "Reopened")
        : null);
  }

  /* Approved (locked for them), an Approve button once their sheet is
   * finished, or a dash. Sponsors are not approved. */
  function approvalState(row) {
    if (row.adult_type === "sponsor" || row.status !== "active") {
      return el("span", { class: "muted" }, "—");
    }
    if (row.approved_at) return el("span", { class: "pill pill--done" }, "✓ Approved");
    if (finished(row) && (!asChair || hasScope("registration"))) {
      return button("Approve", { variant: "btn--small btn--primary",
                                 onclick: () => approve(row) });
    }
    return el("span", { class: "muted" }, "—");
  }

  /* What this person is, in the words the convention uses. `adult_type_other`
   * holds the actual title for a board member -- "Registration Chair" beats
   * "Other" for anyone reading the list. */
  function position(row) {
    // The board title first: a convention president is a delegate, and
    // "Delegate" is true but not what a chair scanning this list needs.
    if (row.board_title) return row.board_title;
    if (row.person_type === "delegate") return "Delegate";
    if (row.adult_type_other) return row.adult_type_other;
    return {
      sponsor: "Sponsor", chaperone: "Chaperone", scl: "SCL",
    }[row.adult_type] || "Adult";
  }

  /* Impersonation needs the admin's own code typed again. That step-up is the
   * point: a walked-away laptop should not be one click from reading a
   * chapter's roster as its sponsor. */
  function sponsorOf(people) {
    return (people || []).find(
      (p) => p.person_type === "adult" && p.adult_type === "sponsor"
             && p.status === "active") || null;
  }

  /* Edit = sign in as them, with editing on.
   *
   * One screen with everything they can change, exactly as they see it, for
   * the delegate whose sheet will not save or the sponsor who is stuck. The
   * chair's own login token is asked for once per sitting (kept in memory
   * only, gone on reload) and checked by the server every time. */
  async function impersonate(person) {
    let code = stepUp.code;
    if (!code) {
      code = await ask({
        title: `Edit as ${fullName(person)}`,
        body: "You will see the site as they do, with editing on, for thirty "
            + "minutes. It is recorded in the log.",
        label: "Your own login token",
        confirmLabel: "Continue",
        secret: true,
      });
      if (!code) return;
      code = code.trim();
    }

    try {
      const result = await api.post("/auth/impersonate", {
        target_person_id: person.id, admin_code: code, edit: true });
      stepUp.code = code;
      // Keep the chair's own token so Stop can restore it, and the page they
      // came from so Stop brings them back to this chapter.
      api.adminToken.set(api.token.get());
      api.token.set(result.token);
      try { sessionStorage.setItem("impersonation.return", location.hash); }
      catch (ignored) { /* private mode: Stop goes to the dashboard */ }
      adopt(result.person);
      // Where they land has to be a page THEY can open. A delegate has no
      // roster, and sending them to one bounces straight to "no access".
      location.hash = person.person_type === "delegate"
        ? "#/activity-sheet"
        : (person.adult_type === "sponsor" ? "#/roster" : "#/adult-sheet");
      await route();
    } catch (error) {
      stepUp.code = null;   // ask again next time, in case it was the token
      await tell({ body: error.message });
    }
  }

  /* Read-only here: the Registration Chairs tick these (Mark forms, or Edit).
   * The scan counts toward completion; the signed paper arrives by mail. */
  function paperState(row) {
    const forms = row.person_type === "delegate"
      ? [["Waiver", "waiver"], ["Medical", "medical"]]
      : [["Medical", "medical"]];
    return el("span", { class: "paper-state" },
      ...forms.map(([label, key]) => el("span", { class: "paper-state__row" },
        el("span", { class: "small" }, label),
        row[`${key}_waived`]
          ? el("span", { class: "pill" }, "Waived")
          : el("span", { class: "paper-state__marks" },
              mark(row[`${key}_received`], "Scan"),
              mark(row[`${key}_paper`], "Paper")))));
  }

  /* Chairs: tick people, then press one button. Two rows (the forms), four
   * buttons each: scan received or not, paper received or not. */
  function formsBar(people) {
    const active = people.filter((p) => p.status === "active");
    const status = el("p", { class: "small muted", role: "status" });
    const count = el("span", {});
    const buttons = [];

    async function mark(formType, kind, received) {
      if (!picked.size) return;
      try {
        const result = await api.post("/admin/paper-forms", {
          person_ids: [...picked], form_type: formType, kind, received });
        picked.clear();
        await reload();
        if (result.skipped) {
          await tell({ title: "Some were skipped",
                       body: `${result.skipped} skipped: adults have no waiver.` });
        }
      } catch (error) {
        clear(status);
        add(status, error.message);
      }
    }

    const cell = (formType, kind, received, text) => {
      const node = button(text, {
        variant: received ? "btn--small btn--primary" : "btn--small",
        onclick: () => mark(formType, kind, received),
      });
      buttons.push(node);
      return el("td", {}, node);
    };
    const row = (label, formType) => el("tr", {},
      el("th", { scope: "row" }, label),
      cell(formType, "scan", true, "Received"),
      cell(formType, "scan", false, "Not received"),
      cell(formType, "paper", true, "Received"),
      cell(formType, "paper", false, "Not received"));

    updateBar = () => {
      clear(count);
      add(count, picked.size === 1 ? "1 person selected"
                                    : `${picked.size} people selected`);
      buttons.forEach((node) => { node.disabled = picked.size === 0; });
    };

    const panel = el("div", { class: "panel mark-forms" },
      el("h2", {}, "Mark forms"),
      el("p", { class: "muted" },
        "Tick the people, then press a button. A scan counts toward their "
        + "registration being complete; the signed paper comes later by mail."),
      el("div", { class: "btn-row" },
        el("strong", {}, count),
        button(`Select all ${active.length}`, {
          variant: "btn--small btn--quiet",
          onclick: () => { active.forEach((p) => picked.add(p.id)); render(); },
        }),
        button("Clear", {
          variant: "btn--small btn--quiet",
          onclick: () => { picked.clear(); render(); },
        })),
      el("table", { class: "table mark-forms__grid" },
        el("thead", {}, el("tr", {},
          el("td", {}),
          el("th", { scope: "colgroup", colspan: "2" }, "Scan in the folder"),
          el("th", { scope: "colgroup", colspan: "2" }, "Paper in the mail"))),
        el("tbody", {},
          row("Waiver (delegates)", "student_waiver"),
          row("Medical form", "medical"))),
      status);
    updateBar();
    return panel;
  }

  /* "How to say your name", typed when they joined. */
  function sayIt(row) {
    return row.pronunciation
      ? el("span", { class: "small muted", style: "display:block" },
          `Say: ${row.pronunciation}`)
      : null;
  }

  function notAttendingPill(row) {
    return row.attending === 0
      ? el("span", { class: "pill", style: "margin-left:.5rem",
                     title: "Keeps their sign-in and roles; not counted or billed" },
          "Not attending")
      : null;
  }

  /* Where the sponsor uploads scans of the signed forms. */
  function formsFolderLink(school) {
    if (!school.forms_folder_url) return null;
    return el("p", {},
      el("a", { class: "btn btn--small", href: school.forms_folder_url,
                target: "_blank", rel: "noreferrer" },
        "Scanned forms folder ↗"),
      el("span", { class: "small muted", style: "margin-left:.5rem" },
        asChair ? "Shared with this chapter's sponsors."
                : "Upload a scan of every signed waiver and medical form here."));
  }

  /* Three buttons: New code, Edit, Cancel (Restore once cancelled).
   * Everything else lives in Edit. */
  function actions(row) {
    const wrap = el("span", { class: "row-actions" });
    if (row.status === "active") {
      add(wrap,
        button("New code", { variant: "btn--small", onclick: () => regenerate(row) }),
        button("Edit", { variant: "btn--small", onclick: () => editPerson(row) }),
        button("Cancel", {
          variant: "btn--small btn--danger",
          onclick: async () => {
            const ok = await check({
              title: `Cancel ${fullName(row)}?`,
              body: "They can be restored later, and the roster keeps their row.",
              confirmLabel: "Cancel them", cancelLabel: "Keep them",
              danger: true,
            });
            if (!ok) return;
            try {
              await api.post(`/sponsor/people/${row.id}/cancel`, {});
              await reload();
            } catch (error) {
              await tell({ body: error.message });
            }
          },
        }));
    } else {
      add(wrap, button("Restore", {
        variant: "btn--small",
        onclick: async () => {
          try {
            await api.post(`/sponsor/people/${row.id}/restore`, {});
            await reload();
          } catch (error) {
            await tell({ body: error.message });
          }
        },
      }));
    }
    return wrap;
  }

  /* Regeneration shows the new code ONCE and immediately offers the reprint.
   * Without the reprint the sponsor is holding a packet page whose QR no longer
   * works, with no obvious way to produce a new one. */
  async function regenerate(row) {
    const name = fullName(row);
    const ok = await check({
      title: `Issue a new code for ${name}?`,
      body: "Their old login token stops working at once, so give them the "
            + "new sheet.",
      confirmLabel: "Issue new code", danger: true,
    });
    if (!ok) return;

    const result = await api.post(`/sponsor/people/${row.id}/regenerate-code`, {});
    const dialog = el("div", { class: "panel", role: "alertdialog",
                               "aria-label": `New code for ${name}` },
      el("p", { class: "label" }, "New login token"),
      el("p", { class: "tabula__code mono", style: "font-size:1.5rem" }, result.code),
      el("p", {},
        `Shown only once. Print the new sheet now and give it to ${row.first_name}.`),
      el("div", { class: "btn-row" },
        button("Print their new sheet", {
          variant: "btn--primary",
          onclick: () => openPrintView("/sponsor/packet", {
            school_id: schoolId || undefined,
            codes: [{ person_id: row.id, code: result.code }],
          }),
        }),
        button("Save as PDF (slow)", {
          variant: "btn--quiet",
          onclick: () => savePacketPdf(schoolId,
                                       [{ person_id: row.id, code: result.code }]),
        }),
        button("Done", { onclick: async () => { dialog.remove(); await reload(); } })));

    clear(host);
    add(host, dialog);
  }

  /* First click sorts, second reverses, third goes back to the usual order.
   * "Joined" starts NEWEST first, because the question it answers is "who
   * just joined?" -- a stranger who got hold of the join code shows up at the
   * top. */
  function changeSort(key) {
    sort = nextSort(sort, key, UNSORTED, key === "joined_at" ? "desc" : "asc");
    render();
  }

  function compare(a, b) {
    const direction = sort.direction === "asc" ? 1 : -1;
    const pick = (row) => {
      if (sort.key === "name") return `${row.last_name} ${row.first_name}`.toLowerCase();
      // "Position" is computed, not stored -- row.position does not exist, so
      // sorting on it compared "" against "" and left the order untouched.
      if (sort.key === "position") return position(row).toLowerCase();
      // Done first when ascending: submitted, waived, then not yet.
      if (sort.key === "form_status") {
        return row.form_status === "submitted" ? "0"
          : row.activity_sheet_waived ? "1" : row.has_signed_in ? "2" : "3";
      }
      const value = row[sort.key];
      return value === null || value === undefined ? "" : String(value).toLowerCase();
    };
    // Adults and delegates stay grouped, because a sponsor reads the roster as
    // two lists -- EXCEPT when the chosen column is the one that says which is
    // which. Grouping first there means clicking "Position" appears to do
    // nothing at all, since the grouping has already decided the order.
    const groupingWouldWin = sort.key !== "position" && sort.key !== "person_type";
    if (groupingWouldWin && a.person_type !== b.person_type) {
      return a.person_type < b.person_type ? -1 : 1;
    }
    return pick(a) < pick(b) ? -direction : pick(a) > pick(b) ? direction : 0;
  }
}

/** Save the same sheets as a PDF file.
 *
 *  PRINT IS THE FAST PATH; THIS IS NOT, AND THE BUTTON SAYS SO. WeasyPrint
 *  needs Pango and Cairo, which live on a second Modal image that only wakes
 *  when somebody asks for a PDF — half a minute, the first time each day.
 *  Print sits beside it and produces the identical document.
 *
 *  This is for the sponsor who wants a file to keep, or whose print dialog
 *  mangles the page. Returning the promise is what makes the button disable
 *  itself and spin for the whole wait.
 */
export async function savePacketPdf(schoolId, codes) {
  try {
    await api.postFile("/sponsor/packet.pdf",
                       { school_id: schoolId || undefined, codes },
                       "packet.pdf");
  } catch (error) {
    await tell({ title: "The PDF did not build", body: error.message });
  }
}

/** Open a server-rendered print view in a new tab, carrying the session token.
 *  The print views are HTML documents, not JSON, so they are fetched and
 *  written into the new window rather than linked -- a plain link would arrive
 *  without the Authorization header. */
export async function openPrintView(path, body = null) {
  /* `body` turns this into a POST, which the packet needs when it is carrying
   * codes: a query string would put them in the browser's history and in every
   * access log on the way. */
  const target = window.open("", "_blank");
  if (!target) {
    await tell({ title: "The print window was blocked",
                 body: "Your browser stopped this page opening a new tab. "
                       + "Allow pop-ups for this site, then try again." });
    return;
  }
  target.document.write("<p style=\"font:14px system-ui;padding:2rem\">Preparing…</p>");
  try {
    const html = body
      ? await api.postText(path, body)
      : await api.getText(path);
    target.document.open();
    target.document.write(html);
    target.document.close();
  } catch (error) {
    target.document.body.textContent = error.message;
  }
}

/* When someone was added or joined, short enough for a table column:
 * "Nov 29, 3:04 PM", in California time like every other time on the site. */
function joinedText(iso) {
  if (!iso) return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString("en-US", {
    month: "short", day: "numeric", hour: "numeric", minute: "2-digit",
    timeZone: "America/Los_Angeles",
  });
}
