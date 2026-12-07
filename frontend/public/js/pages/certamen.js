/* Certamen practice (#/certamen).
 *
 * Tossups, read out a word at a time like a moderator would. Buzz (space bar
 * or the button), type the answer, and the server says whether it counts.
 * Every question you get right is one point for your chapter, once per
 * question; the table at the bottom ranks chapters, never people.
 *
 * Open to approved delegates whose Student Activity Sheet is in. The answers
 * stay on the server until you have answered (backend: /me/certamen*).
 */

import * as api from "../api.js";
import { add, el, clear, table, button, field, select, input, errorSummary,
         loadingRows } from "../ui.js";

const WORDS_PER_SECOND = 4;
const LABEL = { grammar: "Grammar", mythology: "Mythology", history: "History",
                culture: "Culture", literature: "Literature",
                novice: "Novice", intermediate: "Intermediate", advanced: "Advanced" };

export async function certamenPage(host) {
  add(host, loadingRows(5, "Loading the arena"));
  let home = await api.get("/me/certamen", { statusHost: host });

  let category = "";
  let difficulty = "";
  let question = null;   // { id, tossup, category, difficulty }
  let words = [];
  let shown = 0;
  let timer = null;
  let phase = "idle";    // idle | reading | buzzed | result
  let result = null;
  let errors = [];

  const textNode = el("p", { class: "arena__text", "aria-live": "off" });
  const answerBox = input({ id: "arena-answer", autocomplete: "off",
                            spellcheck: "false", placeholder: "Your answer" });
  const game = el("section", { class: "panel arena" });
  const scoreNode = el("p", { class: "small muted" });
  const boardNode = el("div");

  function stopReading() {
    if (timer) { clearInterval(timer); timer = null; }
  }

  function readOn() {
    stopReading();
    timer = setInterval(() => {
      shown = Math.min(words.length, shown + 1);
      textNode.textContent = words.slice(0, shown).join(" ");
      if (shown >= words.length) stopReading();
    }, 1000 / WORDS_PER_SECOND);
  }

  async function next() {
    stopReading();
    errors = [];
    result = null;
    try {
      const params = new URLSearchParams();
      if (category) params.set("category", category);
      if (difficulty) params.set("difficulty", difficulty);
      question = await api.get(`/me/certamen/question?${params}`);
      words = question.tossup.split(/\s+/);
      shown = 0;
      phase = "reading";
      textNode.textContent = "";
      drawGame();
      readOn();
    } catch (error) {
      errors = [error.message];
      phase = "idle";
      drawGame();
    }
  }

  function buzz() {
    if (phase !== "reading") return;
    stopReading();
    phase = "buzzed";
    drawGame();
    answerBox.value = "";
    answerBox.focus();
  }

  async function answer(given) {
    if (!question) return;
    stopReading();
    try {
      result = await api.post("/me/certamen/answer",
                              { question_id: question.id, answer: given });
      home.me = result.me;
      phase = "result";
      textNode.textContent = question.tossup;   // the whole question, now
      drawGame();
      drawScore();
      if (result.earned) refreshBoard();
    } catch (error) {
      errors = [error.message];
      drawGame();
    }
  }

  async function refreshBoard() {
    try {
      home = await api.get("/me/certamen");
      drawScore();
      drawBoard();
    } catch (ignored) { /* the old table stays */ }
  }

  function drawGame() {
    clear(game);
    const meta = question
      ? el("p", { class: "label" },
          `${LABEL[question.category] || question.category} · `
          + `${LABEL[question.difficulty] || question.difficulty}`)
      : null;
    add(game,
      errors.length ? errorSummary(errors) : null,
      meta,
      phase === "idle"
        ? el("p", { class: "muted" }, "Press Start. Buzz with the space bar as soon "
            + "as you know it.")
        : textNode);

    if (phase === "reading") {
      add(game, el("div", { class: "btn-row" },
        button("Buzz", { variant: "btn--primary", onclick: buzz }),
        button("Show the whole question", { variant: "btn--quiet", onclick: () => {
          stopReading(); shown = words.length; textNode.textContent = question.tossup;
        } })));
    } else if (phase === "buzzed") {
      const form = el("form", { onsubmit: (event) => {
        event.preventDefault(); answer(answerBox.value);
      } },
        field({ id: "arena-answer", label: "Answer", control: answerBox }),
        el("div", { class: "btn-row" },
          button("Answer", { variant: "btn--primary", type: "submit" }),
          button("Pass", { variant: "btn--quiet", onclick: () => answer("") })));
      add(game, form);
    } else if (phase === "result" && result) {
      add(game,
        el("p", { class: result.correct ? "arena__verdict is-right" : "arena__verdict" },
          result.correct
            ? (result.earned ? "Correct. One point for your chapter."
                             : "Correct (you already had this one).")
            : "Not quite."),
        el("p", {}, el("span", { class: "label" }, "Answer "),
          result.answers.join(" / ")),
        result.explanation ? el("p", { class: "small muted" }, result.explanation) : null,
        el("div", { class: "btn-row" },
          button("Next tossup", { variant: "btn--primary", onclick: next })));
    } else {
      add(game, el("div", { class: "btn-row" },
        button("Start", { variant: "btn--primary", onclick: next })));
    }
  }

  function drawScore() {
    const me = home.me || { answered: 0, correct: 0 };
    scoreNode.textContent = `Your points: ${me.correct}, from ${me.answered} `
      + `tossup${me.answered === 1 ? "" : "s"}.`;
  }

  function drawBoard() {
    clear(boardNode);
    const rows = home.leaderboard || [];
    add(boardNode, rows.length
      ? table([
          { key: "rank", label: "", num: true },
          { key: "chapter", label: "Chapter",
            render: (row) => row.school_id === home.my_school_id
              ? el("strong", {}, row.chapter) : row.chapter },
          { key: "correct", label: "Points", num: true },
          { key: "players", label: "Players", num: true },
          { key: "per_player", label: "Per player", num: true },
        ], rows, { caption: "Chapters by points" })
      : el("p", { class: "muted" }, "No points yet. Be the first."));
  }

  // Space to buzz, N for the next tossup. Not while typing an answer.
  function onKey(event) {
    if (!host.isConnected) { document.removeEventListener("keydown", onKey); return; }
    if (event.target && /INPUT|TEXTAREA|SELECT/.test(event.target.tagName)) return;
    if (event.code === "Space" && phase === "reading") { event.preventDefault(); buzz(); }
    if (event.key === "n" && (phase === "result" || phase === "idle")) next();
  }
  document.addEventListener("keydown", onKey);

  clear(host);
  const filters = el("div", { class: "grid" },
    el("div", { class: "span-4" }, field({ id: "arena-category", label: "Category",
      control: select([["", "All categories"],
        ...home.categories.map((c) => [c, LABEL[c] || c])],
        { id: "arena-category", onchange: (e) => { category = e.target.value; } }) })),
    el("div", { class: "span-4" }, field({ id: "arena-difficulty", label: "Level",
      control: select([["", "All levels"],
        ...home.difficulties.map((d) => [d, LABEL[d] || d])],
        { id: "arena-difficulty", onchange: (e) => { difficulty = e.target.value; } }) })));

  add(host,
    el("h1", {}, "Certamen practice"),
    el("p", { class: "lede" },
      "Tossups, read a word at a time. Every one you get right is a point for "
      + "your chapter."),
    home.can_play
      ? [filters, game, scoreNode]
      : el("div", { class: "panel", style: "margin-bottom:var(--space-6)" },
          el("p", {}, home.reason),
          el("div", { class: "btn-row" },
            el("a", { class: "btn btn--primary", href: "#/activity-sheet" },
              "Open my activity sheet"))),
    el("h2", {}, "Chapters"),
    boardNode);

  drawGame();
  drawScore();
  drawBoard();
}
