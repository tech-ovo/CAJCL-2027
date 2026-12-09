/* Scanned forms: every chapter's Google Drive folder, for the Registration
 * Chairs.
 *
 * Each chapter has a folder ("17 — University High School [HS] — Irvine")
 * shared with its sponsors, who upload a scan of every signed waiver and
 * medical form. This page shows how many files each folder holds (chapters
 * with none first), who it is shared with, and any share that failed, and can
 * set up or re-share folders one chapter per request. */

import * as api from "../api.js";
import { add, el, clear, button, table, loadingRows, tell } from "../ui.js";

export async function scansPage(host) {
  let data = null;
  let busy = null;   // text while walking the chapters

  add(host, loadingRows(8, "Counting files in each folder"));
  data = await api.get("/admin/forms-folders", { statusHost: host });
  render();

  async function reload() {
    data = await api.get("/admin/forms-folders");
    render();
  }

  function render() {
    clear(host);
    const rows = [...data.chapters].sort((a, b) => {
      const fa = a.files === null || a.files === undefined ? -1 : a.files;
      const fb = b.files === null || b.files === undefined ? -1 : b.files;
      if ((fa === 0) !== (fb === 0)) return fa === 0 ? -1 : 1;
      return (a.number || 0) - (b.number || 0);
    });
    const empty = rows.filter((r) => r.files === 0);
    const missing = rows.filter((r) => !r.folder_url);
    const failures = rows.filter((r) => r.failed.length);

    add(host,
      el("h1", {}, "Scanned forms"),
      el("p", { class: "lede" },
        "Each chapter's folder in Google Drive, shared with its sponsors. "
        + "Chapters with no files yet come first. Mark forms received on each "
        + "chapter's roster."),
      data.error
        ? el("div", { class: "banner banner--info", style: "margin-bottom:var(--space-5)" },
            el("span", { class: "banner__label" }, "Drive"),
            el("span", {}, `Could not count files: ${data.error}`))
        : null,
      el("div", { class: "btn-row" },
        button(missing.length
          ? `Set up ${missing.length} missing ${missing.length === 1 ? "folder" : "folders"}`
          : "Share every folder again", {
          variant: "btn--primary",
          disabled: !!busy,
          onclick: () => walk(missing.length ? missing : rows),
        }),
        empty.length
          ? button(`Copy sponsor emails (${empty.length} with no files)`, {
              onclick: () => copyEmails(empty),
            })
          : null),
      busy ? el("p", { class: "small muted", role: "status" }, busy) : null,
      failures.length
        ? el("p", { class: "small" },
            `${failures.length} ${failures.length === 1 ? "chapter has" : "chapters have"} `
            + "an address Drive would not share with (shown in red). Usually "
            + "it is not a Google account; ask the sponsor for one that is, "
            + "and change their sign-in email.")
        : null,
      table([
        { key: "name", label: "Chapter",
          render: (row) => el("span", {},
            row.number ? `${String(row.number).padStart(2, "0")} · ` : "",
            el("a", { href: `#/roster/${row.school_id}` }, row.name),
            ` [${row.level}]`) },
        { key: "files", label: "Files", num: true,
          render: (row) => !row.folder_url
            ? el("span", { class: "pill pill--missing" }, "No folder")
            : row.files === null || row.files === undefined
              ? el("span", { class: "muted" }, "—")
              : row.files === 0
                ? el("span", { class: "pill pill--missing" }, "None yet")
                : String(row.files) },
        { key: "emails", label: "Shared with",
          render: (row) => el("span", { class: "share-list" },
            ...row.emails.map((email) => {
              const failed = row.failed.find((f) => f.email.toLowerCase()
                                                   === email.toLowerCase());
              return el("span", {
                class: failed ? "share-list__failed" : null,
                title: failed ? (failed.error || "Could not share") : null,
              }, failed ? `${email} (not shared)` : email);
            }),
            row.emails.length ? null : el("span", { class: "muted" }, "No sponsor email")) },
        { key: "actions", label: "Actions",
          render: (row) => el("span", { style: "display:flex;gap:.5rem;flex-wrap:wrap" },
            row.folder_url
              ? el("a", { class: "btn btn--small", href: row.folder_url,
                          target: "_blank", rel: "noreferrer" }, "Open ↗")
              : null,
            button(row.folder_url ? "Share again" : "Set up", {
              variant: "btn--small btn--quiet",
              disabled: !!busy,
              onclick: () => walk([row]),
            })) },
      ], rows, { caption: "Scanned-forms folders", scroll: true }));
  }

  /* One chapter per request, so none comes near the server's time limit. */
  async function walk(list) {
    const problems = [];
    for (let i = 0; i < list.length; i += 1) {
      busy = `Working on ${list[i].name} (${i + 1} of ${list.length})…`;
      render();
      try {
        const result = await api.post(`/admin/schools/${list[i].school_id}/forms-folder`, {});
        if (result.error) problems.push(`${list[i].name}: ${result.error}`);
        (result.failed || []).forEach((f) => problems.push(
          `${list[i].name}: could not share with ${f.name || f.email}`));
      } catch (error) {
        problems.push(`${list[i].name}: ${error.message}`);
      }
    }
    busy = null;
    await reload();
    if (problems.length) {
      await tell({ title: "Some folders need attention",
                   body: [el("ul", {}, ...problems.map((p) => el("li", {}, p)))] });
    }
  }

  async function copyEmails(list) {
    const emails = [...new Set(list.flatMap((r) => r.emails))].join(", ");
    try {
      await navigator.clipboard.writeText(emails);
      await tell({ title: "Copied", body: `${emails.split(", ").length} addresses, `
                                          + "ready to paste into Bcc." });
    } catch (ignored) {
      await tell({ title: "Copy these by hand", body: emails });
    }
  }
}
