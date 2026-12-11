"""Static checks on the frontend.

There is no bundler and no Node toolchain -- the whole site is plain ES modules
served straight by GitHub Pages, which is what lets a future commissioner open a
file, change a line, and see the result without installing anything.

The price of no bundler is that nothing catches a mistyped import path until a
browser silently fails to load a module. These checks pay that price back:
every import must resolve, every imported name must actually be exported, and
the palette must stay in tokens.css where the next commissioner can find it.
"""

from __future__ import annotations

import json
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "frontend" / "public"
JS_FILES = sorted([p for p in PUBLIC.rglob("*.js") if "certamen" not in p.parts])

IMPORT_RE = re.compile(
    r'^\s*import\s+(?P<names>.+?)\s+from\s+["\'](?P<path>[^"\']+)["\']',
    re.MULTILINE)
EXPORT_RE = re.compile(
    r'^\s*export\s+(?:async\s+)?(?:function|const|let|class)\s+(\w+)', re.MULTILINE)
EXPORT_LIST_RE = re.compile(r'^\s*export\s*\{([^}]+)\}', re.MULTILINE)


def exported_names(path: pathlib.Path) -> set[str]:
    source = path.read_text(encoding="utf-8")
    names = set(EXPORT_RE.findall(source))
    for group in EXPORT_LIST_RE.findall(source):
        names.update(part.strip().split(" as ")[-1].strip()
                     for part in group.split(",") if part.strip())
    return names


def imported_names(clause: str) -> tuple[set[str], bool]:
    """(named imports, is_namespace_import)"""
    clause = clause.strip()
    if clause.startswith("*"):
        return set(), True
    match = re.search(r"\{([^}]*)\}", clause)
    if not match:
        return set(), False       # default import; we have none, but be lenient
    return {part.strip().split(" as ")[0].strip()
            for part in match.group(1).split(",") if part.strip()}, False


@pytest.mark.parametrize("path", JS_FILES, ids=lambda p: p.name)
def test_every_import_resolves(path):
    source = path.read_text(encoding="utf-8")
    for match in IMPORT_RE.finditer(source):
        target = match.group("path")
        assert target.startswith("."), \
            f"{path.name} imports {target!r} from the network; everything is local"
        resolved = (path.parent / target).resolve()
        assert resolved.exists(), f"{path.name} imports {target!r}, which does not exist"


@pytest.mark.parametrize("path", JS_FILES, ids=lambda p: p.name)
def test_every_imported_name_is_exported(path):
    source = path.read_text(encoding="utf-8")
    for match in IMPORT_RE.finditer(source):
        names, namespace = imported_names(match.group("names"))
        if namespace or not names:
            continue
        target = (path.parent / match.group("path")).resolve()
        available = exported_names(target)
        missing = names - available
        assert not missing, (
            f"{path.name} imports {sorted(missing)} from {target.name}, "
            f"which exports {sorted(available)}")


@pytest.mark.parametrize("path", JS_FILES, ids=lambda p: p.name)
def test_module_parses(path):
    """Every module must actually be valid JavaScript.

    There is no bundler and no Node toolchain here, so nothing else catches a
    syntax error until a browser silently refuses to load the module and the
    page renders as a blank white rectangle. This check found two unclosed
    function calls that reviewing the code by eye did not.

    esprima understands up to roughly ES2018, which is a useful ceiling rather
    than a limitation: delegates arrive on whatever phone they own, and
    `catch {}` (Safari 11.1), `??` (Safari 13.1) and `||=` (Safari 14) each cut
    off a slice of them for no benefit. Keeping inside what this parser accepts
    keeps the site working on an old handed-down iPhone.
    """
    esprima = pytest.importorskip("esprima")
    try:
        esprima.parseModule(path.read_text(encoding="utf-8"))
    except Exception as error:  # esprima raises its own Error type
        pytest.fail(f"{path.name} is not valid JavaScript: {error}")


# ---------------------------------------------------------------------------
# The design rules that are easy to break by accident
# ---------------------------------------------------------------------------

HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")


def test_colours_live_only_in_tokens_css():
    """docs/design.md: write the palette once as custom properties in a single
    tokens.css. No hex literals anywhere else.

    This is the file next year's commissioners re-skin from. A stray hex in
    app.css is a colour they will not find."""
    offenders = {}
    # The Certamen arena's built CSS is included: it is written against the
    # same tokens, and linking the site's own stylesheets is what keeps it on
    # brand. Its bundled JS is not -- minified React is full of false hits.
    css_files = list(PUBLIC.rglob("*.css"))
    for path in css_files + JS_FILES + [PUBLIC / "index.html"]:
        if path.name == "tokens.css":
            continue
        found = HEX.findall(path.read_text(encoding="utf-8"))
        if found:
            offenders[str(path.relative_to(ROOT))] = found
    assert offenders == {}, f"hex colours outside tokens.css: {offenders}"


def test_every_palette_token_is_defined():
    tokens = (PUBLIC / "tokens.css").read_text(encoding="utf-8")
    for name in ("--ink", "--purple", "--gold", "--blue", "--lavender",
                 "--ivory", "--slate", "--mist", "--white", "--focus"):
        assert f"{name}:" in tokens, f"{name} is missing from tokens.css"


def test_gold_is_never_a_focus_ring():
    """Gold on ivory is 2.06:1 and fails the 3:1 minimum for a non-text
    indicator. A gold focus ring is a ring some people cannot see."""
    css = (PUBLIC / "app.css").read_text(encoding="utf-8")
    for block in re.findall(r"outline[^;]*;", css):
        assert "--gold" not in block, f"gold used as an outline: {block}"
    tokens = (PUBLIC / "tokens.css").read_text(encoding="utf-8")
    focus_line = [l for l in tokens.splitlines() if l.strip().startswith("--focus:")][0]
    assert "gold" not in focus_line


def test_reduced_motion_is_respected():
    css = (PUBLIC / "app.css").read_text(encoding="utf-8")
    assert "prefers-reduced-motion" in css


def test_dark_mode_redefines_every_alias():
    """Dark mode works by swapping the semantic aliases and nothing else.

    Components name `--text` and `--page-bg`, never `--ink` or `--ivory`, so the
    whole site inverts by redefining one block. The failure that makes is silent
    and ugly: miss one alias and that single colour stays in light mode, which
    usually means black text on a navy panel.

    Both blocks are checked. `@media (prefers-color-scheme: dark)` serves
    somebody who has never touched the toggle; `[data-theme="dark"]` serves
    somebody who has, including on a system set to light.
    """
    tokens = (PUBLIC / "tokens.css").read_text(encoding="utf-8")

    light = tokens[tokens.index(":root {"):tokens.index("}\n\n/* ---")]
    aliases = set(re.findall(r"^  (--[\w-]+):\s*var\(", light, re.M))
    assert len(aliases) > 10, "the alias block moved; this is reading the wrong thing"

    for block in ('@media (prefers-color-scheme: dark)', ':root[data-theme="dark"]'):
        start = tokens.index(block)
        end = tokens.index("\n}\n", tokens.index("--status-pending", start))
        defined = set(re.findall(r"(--[\w-]+):\s*", tokens[start:end]))
        missing = sorted(aliases - defined)
        assert missing == [], f"{block} leaves these in light mode: {missing}"


def test_dark_mode_survives_an_explicit_choice_of_light():
    """Somebody on a dark-mode phone who presses the toggle for light must get
    light. Without the `:not([data-theme="light"])` guard the media query wins
    and the button appears to do nothing."""
    tokens = (PUBLIC / "tokens.css").read_text(encoding="utf-8")
    start = tokens.index("@media (prefers-color-scheme: dark)")
    end = tokens.index("\n}\n", tokens.index("--status-pending", start))
    assert ':root:not([data-theme="light"])' in tokens[start:end], (
        "the dark media query must exclude an explicit light choice")


def test_the_theme_is_applied_before_the_first_paint():
    """A dark-mode phone must not see a white page first.

    The stylesheet cannot do this alone: the attribute the toggle writes lives
    in localStorage, and reading it from a deferred module means one painted
    frame in the wrong colours. The script has to be inline, in the head, after
    the stylesheets.
    """
    html = (PUBLIC / "index.html").read_text(encoding="utf-8")
    head = html[:html.index("</head>")]
    assert 'localStorage.getItem("theme")' in head, (
        "nothing in <head> reads the stored theme")
    assert head.index("app.css") < head.index("localStorage"), (
        "the theme script must come after the stylesheets it overrides")


def test_the_dark_palette_was_measured():
    """Every colour pairing dark mode introduces clears 4.5:1.

    The light palette records a measured ratio beside each token because the
    rule there is "measured, not guessed". Dark mode does not get a weaker rule
    just because it arrived later, and it is the easier half: gold and Columbia
    blue were always marked "on dark ONLY" precisely because they work here.
    """
    tokens = (PUBLIC / "tokens.css").read_text(encoding="utf-8")

    def value(name):
        found = re.search(rf"{re.escape(name)}:\s*(#[0-9A-Fa-f]{{6}})", tokens)
        assert found, f"{name} is not a hex literal in tokens.css"
        return found.group(1)

    def contrast(one, two):
        def channel(hex_pair):
            v = int(hex_pair, 16) / 255
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

        def luminance(colour):
            h = colour.lstrip("#")
            r, g, b = (channel(h[i:i + 2]) for i in (0, 2, 4))
            return 0.2126 * r + 0.7152 * g + 0.0722 * b

        first, second = luminance(one), luminance(two)
        hi, lo = max(first, second), min(first, second)
        return (hi + 0.05) / (lo + 0.05)

    night, panel = value("--night"), value("--night-panel")
    readable = {
        "--ivory": "body text",
        "--haze": "metadata",
        "--lavender": "links",
        "--rose": "destructive actions",
        "--gold": "accents and the focus ring",
    }
    for token, role in readable.items():
        colour = value(token)
        for ground, where in ((night, "--night"), (panel, "--night-panel")):
            measured = contrast(colour, ground)
            assert measured >= 4.5, (
                f"{token} ({role}) is {measured:.2f}:1 on {where}, under 4.5:1")


def test_fonts_are_self_hosted():
    """No Google Fonts CDN, no third-party request, no external point of
    failure. The site has to work from a school network that blocks half the
    internet."""
    css = (PUBLIC / "app.css").read_text(encoding="utf-8")
    assert "fonts.googleapis.com" not in css
    assert "fonts.gstatic.com" not in css
    assert css.count("@font-face") >= 7
    for name in ("literata-400", "literata-600", "literata-italic-400",
                 "plex-sans-400", "plex-sans-600", "plex-mono-400", "plex-mono-500"):
        assert (PUBLIC / "fonts" / f"{name}.woff2").exists(), f"{name}.woff2 missing"


def test_the_theme_macrons_render():
    """The single most likely way this site ships broken.

    The theme needs Latin Extended-A, which default subsetting silently drops,
    and the failure is tofu boxes on the one line the whole design is built
    around."""
    from fontTools.ttLib import TTFont

    for name in ("literata-400", "literata-italic-400", "plex-sans-400"):
        font = TTFont(PUBLIC / "fonts" / f"{name}.woff2")
        covered = set()
        for table in font["cmap"].tables:
            covered.update(table.cmap.keys())
        font.close()
        for character in "āēīōū":
            assert ord(character) in covered, \
                f"{name}.woff2 cannot render {character!r} (U+{ord(character):04X})"


def test_the_static_snapshot_is_populated():
    """A visitor arriving while Modal is cold must see a complete page."""
    html = (PUBLIC / "index.html").read_text(encoding="utf-8")
    for key in ("theme_latin", "dates", "schools_hs", "delegates"):
        match = re.search(
            rf'data-snapshot="{key}"[^>]*>(?P<value>[^<]*)', html)
        assert match, f"no snapshot slot for {key}"
        assert match.group("value").strip() not in ("", "—"), \
            f"snapshot for {key} is empty; run scripts/build_snapshot.py"
    assert "aequam mement" in html


def test_the_offline_announcement_file_is_valid():
    """The second layer: editable from the GitHub web UI with Modal down."""
    body = json.loads((PUBLIC / "announcement.json").read_text(encoding="utf-8"))
    assert set(body) >= {"active", "level", "body_md"}
    assert body["active"] is False, "an announcement is committed as live"


def test_semantic_html_essentials():
    html = (PUBLIC / "index.html").read_text(encoding="utf-8")
    assert html.count("<h1") == 1, "exactly one h1 per page"
    assert 'class="skip-link"' in html
    assert "<main" in html and "<header" in html and "<footer" in html
    assert 'lang="en"' in html


COMMENT_RE = re.compile(r"/\*.*?\*/|//.*?$|<!--.*?-->", re.DOTALL | re.MULTILINE)


def test_no_secret_leaks_into_the_frontend():
    """The frontend never holds a database credential and never talks to Turso.

    Comments are stripped before checking: several of them explain that very
    rule, and a test that fails on its own documentation teaches people to
    delete the documentation.
    """
    for path in JS_FILES + [PUBLIC / "config.js", PUBLIC / "index.html"]:
        source = COMMENT_RE.sub("", path.read_text(encoding="utf-8")).lower()
        for forbidden in ("turso", "auth_token", "authtoken", "libsql",
                          "code_pepper", "pepper", "modal_token"):
            # The CAJCL Privacy Policy, quoted word for word, names Turso as
            # one of its service providers. A name, not a credential.
            if forbidden == "turso" and path.name == "privacy.js":
                continue
            assert forbidden not in source, \
                f"{path.name} contains {forbidden!r} outside a comment"


# ---------------------------------------------------------------------------
# The DOM's own append() is banned
# ---------------------------------------------------------------------------

def test_nothing_calls_the_dom_append_directly():
    """`node.append(x)` stringifies x, so a conditional child renders as "null".

    Written the ordinary way --

        host.append(error ? errorSummary(error) : null, field({...}))

    -- the page gets a text node reading "null" whenever there is no error.
    It survives review because the markup is correct; only the rendered page
    is wrong. This shipped above roughly half the headings on the site.

    ui.js exports `add(node, ...children)`, which filters null, undefined and
    false exactly as `el()` always has. ui.js itself is exempt: it is where the
    one real call lives.
    """
    offenders = []
    for path in JS_FILES:
        if path.name == "ui.js":
            continue
        source = path.read_text(encoding="utf-8")
        for number, line in enumerate(source.splitlines(), start=1):
            if re.search(r"\.append\(", line):
                offenders.append(f"{path.relative_to(ROOT).as_posix()}:{number}")

    assert offenders == [], (
        "use add(node, ...) from ui.js instead of node.append(...) at "
        + ", ".join(offenders))


def test_the_add_helper_drops_empty_children():
    """The three values a conditional child actually takes."""
    source = (PUBLIC / "js" / "ui.js").read_text(encoding="utf-8")
    assert re.search(r"export function add\(node, \.\.\.children\)", source)
    # add() and el() must go through the same filter, or they drift apart.
    assert re.search(r"function append\(node, children\)[\s\S]{0,200}?"
                     r"child === null \|\| child === undefined \|\| child === false",
                     source)


# The layout scale. `.span-9` has no user today, but a column scale with a hole
# in it is worse than an unused step, and the next page that needs nine columns
# would otherwise silently get twelve.
CSS_KEPT_ON_PURPOSE = {"span-9"}


def test_every_css_rule_has_a_user():
    """A stylesheet is where dead code hides best.

    Nothing fails when a rule stops being used -- the page still renders, the
    tests still pass -- so a class outlives its markup indefinitely and the
    next person has to read it to find out it does nothing. Five had: an
    epigraph variant, a fourth banner severity, a pill colour, an imagery
    placeholder, and a flush panel.

    Set the class on an element, or delete the rule.
    """
    css = (ROOT / "frontend/public/app.css").read_text(encoding="utf-8")
    markup = "\n".join(
        p.read_text(encoding="utf-8")
        for pattern in ("frontend/public/**/*.js", "frontend/public/*.html",
                        "backend/**/*.py")
        for p in ROOT.glob(pattern))

    defined = set(re.findall(r"\.([a-zA-Z][\w-]+)", css)) - CSS_KEPT_ON_PURPOSE
    unused = sorted(c for c in defined
                    if not re.search(r"\b" + re.escape(c) + r"\b", markup))
    assert unused == [], "no markup uses these classes: " + ", ".join(unused)


def test_pages_do_not_use_the_browsers_own_dialogs():
    """`alert()` and `confirm()` are the browser's furniture, not this site's.

    Projected in a room they read as something having gone wrong, they cannot
    be styled, and `confirm()` focuses OK -- so the dangerous answer is the one
    you get by pressing Return. `ui.js` provides `check()` and `tell()`, which
    are `<dialog>`s that look like the rest of the site and default to the safe
    answer.

    `guardUnsaved` in ui.js is the single exception: it must answer inside a
    click handler, synchronously, or the navigation it is trying to cancel has
    already happened. It is allowed here and explains itself in place.
    """
    offenders = []
    for path in sorted(ROOT.glob("frontend/public/js/**/*.js")):
        if path.name == "ui.js":
            continue
        text = path.read_text(encoding="utf-8")
        for number, line in enumerate(text.splitlines(), 1):
            if line.lstrip().startswith(("*", "//", "/*")):
                continue
            if re.search(r"(?<![.\w])(alert|confirm|prompt)\s*\(", line):
                offenders.append(f"{path.name}:{number}: {line.strip()}")
    assert offenders == [], (
        "use check() or tell() from ui.js instead:\n  " + "\n  ".join(offenders))


# The raw palette. A component naming one of these has opted out of dark mode,
# because these are the colours dark mode does NOT redefine -- the aliases are.
RAW_PALETTE = ("--ink", "--purple", "--gold", "--blue", "--lavender", "--ivory",
               "--slate", "--mist", "--white", "--crimson",
               "--night", "--night-panel", "--haze", "--rose")


def test_components_never_name_a_raw_palette_colour():
    """app.css must reach for `--text`, never `--ink`.

    This is the rule that makes dark mode one block of overrides, and breaking
    it is silent: the page still renders, in light mode it looks right, and
    only a viewer in dark mode sees the damage. It went wrong in eighteen
    places at once -- a nav bar with navy text on a navy tint, and filled
    buttons with white text on lavender.

    The print block is exempt. Paper is white in both modes.
    """
    css = (PUBLIC / "app.css").read_text(encoding="utf-8")
    # Anything from @media print onwards is exempt: paper is white either way.
    last_line = css[:css.index("@media print")].count(chr(10)) + 1

    offenders = [
        f"{number}: {line.strip()}"
        for number, line in enumerate(css.splitlines(), 1)
        if number < last_line
        and any(f"var({token})" in line for token in RAW_PALETTE)
    ]

    assert offenders == [], (
        "these use a raw palette colour instead of a semantic alias, so they "
        "will not follow the theme:\n  " + "\n  ".join(offenders))


def test_the_router_cannot_be_overtaken_by_a_slower_page():
    """Two clicks in quick succession must not leave one tab's contents under
    another tab's highlight.

    Every page fetches, so `route()` sits at an await for as long as the
    network takes, and whichever call finishes LAST wins the screen. The
    highlight comes from `location.hash` and is always right, which is what
    makes the mismatch so confusing to look at.

    Two mechanisms, and the second is what actually saves it: a ticket that
    stops an overtaken navigation writing anything more, and a fresh container
    per navigation so a page still fetching when a newer one arrives paints
    into a detached node.
    """
    main = (PUBLIC / "js/main.js").read_text(encoding="utf-8")
    body = main[main.index("async function route()"):]
    body = body[:body.index("\nasync function ensureSession")]

    assert "const ticket = ++navigation" in body, "no per-navigation ticket"
    assert body.count("if (stale()) return;") >= 2, (
        "every await in route() must be followed by a staleness check")
    assert 'const host = el("div");' in body, (
        "the page must render into its own container, not into #app directly")
    assert "await page(host," in body, "the page is handed #app, not its own node"


def test_buttons_show_their_own_wait():
    """A button that fires a request must disable itself and say so.

    The two failure modes it replaces are both real. Doing nothing invites a
    second click, and "Record payment" pressed twice is two payments against
    one cheque. Replacing the screen with a loading bar is worse: the button
    you just pressed vanishes, so you cannot tell whether the press landed, and
    the page you were reading goes with it.

    `button()` in ui.js does this for every caller whose `onclick` returns a
    promise, which an `async` handler does by definition.
    """
    ui = (PUBLIC / "js/ui.js").read_text(encoding="utf-8")
    body = ui[ui.index("export function button("):]
    body = body[:body.index("\n/* ---")]

    assert "typeof result.then" in body, "the helper must detect a promise"
    assert "node.disabled = true" in body, "a busy button must not accept a second click"
    assert 'aria-busy' in body, "the wait has to be announced, not only drawn"
    assert "btn__spinner" in body, "there is no visible sign of the wait"
    assert "finally" in body, "a failed request must give the button back"


def test_the_sheets_do_not_blank_the_screen_to_save():
    """Saving is the moment a delegate most wants the page to stay put.

    `statusHost` hands the wait to the cold-start ladder, which CLEARS whatever
    host it is given before drawing itself -- so pressing Save wiped the form,
    showed a bar, and then flashed empty. The button carries the wait instead.
    """
    for name in ("activity.js", "adult.js"):
        page = (PUBLIC / "js/pages" / name).read_text(encoding="utf-8")
        save = page[page.index("async function save()"):]
        # The literal option, not the word: the code says in a comment why it
        # is absent, and that comment must not satisfy this test.
        assert "statusHost:" not in save, (
            f"{name}: saving must not hand the whole screen to a loading state")


def test_a_sponsor_is_assumed_to_know_latin():
    """A sponsor is the chapter's Latin teacher.

    Defaulting them to "None" meant every one of them had to correct the form,
    and the ones who did not were quietly shut out of the roles that need Latin
    -- Certamen reading above all. A chaperone is a parent, and None is right
    for them.
    """
    page = (PUBLIC / "js/pages/adult.js").read_text(encoding="utf-8")
    assert page.count('person.adult_type === "sponsor" ? "advanced" : "none"') == 2, (
        "both the initial value and the post-save reset must apply the default")


def test_the_check_in_dialog_does_not_discard_a_note_silently():
    """A note typed and dismissed is a chapter somebody believes they checked
    in.

    Refusing to close at all was worse -- the one modal on the site with no way
    out reads as a trap. The way out before anything is saved is "Cancel", in
    red so it cannot be mistaken for a save, and it asks first only when there
    is something to lose. Warning about an empty box teaches people to dismiss
    warnings.
    """
    page = (PUBLIC / "js/pages/checkin.js").read_text(encoding="utf-8")

    desk = page[page.index("function deskView()"):page.index("function settledView()")]
    assert '"Cancel"' in desk and "btn--danger" in desk, (
        "leaving without saving must be offered, and must not look like a save")
    assert '"Close"' not in desk, (
        '"Close" reads as "done"; before anything is saved the honest word is '
        '"Cancel"')

    settled = page[page.index("function settledView()"):page.index("function codeList()")]
    assert '"Close"' in settled, "there must be a plain way out once saved"

    assert "unsavedNote()" in page and "confirmDiscard()" in page, (
        "a typed note must not be discarded silently")
    assert 'addEventListener("cancel"' in page, (
        "Escape and the backdrop must go through the same question")


def test_opening_the_roster_from_check_in_closes_the_dialog_first():
    """A modal left open keeps its backdrop over whatever it navigated to, so
    the roster rendered perfectly and could not be clicked."""
    page = (PUBLIC / "js/pages/checkin.js").read_text(encoding="utf-8")
    handler = page[page.index('button("Open roster"'):]
    handler = handler[:handler.index("})")]
    assert handler.index("dialog.close()") < handler.index("location.hash"), (
        "close the dialog before navigating, not after")


def test_a_delegate_added_at_the_desk_needs_all_four_answers():
    """Grade and Latin level are questions only the person at the desk can
    answer, and chasing them afterwards means chasing somebody who has gone
    home."""
    page = (PUBLIC / "js/pages/checkin.js").read_text(encoding="utf-8")
    add_view = page[page.index("function addView()"):]
    for wanted in ("a first name", "a last name", "a grade", "a Latin level"):
        assert f'missing.push("{wanted}")' in add_view, f"{wanted} is not required"
    assert "waive-activity-sheet" in add_view, (
        "a delegate added at the desk must have their sheet waived")


def test_every_catalog_category_reaches_one_of_the_entries_tabs():
    """Splitting Entries in two must not be able to lose a category.

    Written as two named lists, a category added later -- and the catalog
    editor is meant to make that a five-minute job -- would have belonged to
    neither tab and vanished from the page, with no error and nothing visibly
    missing. One tab is therefore a catch-all.
    """
    page = (PUBLIC / "js/pages/academics.js").read_text(encoding="utf-8")
    assert "!ACADEMIC_CATEGORIES.includes" in page, (
        "one tab must take everything the other does not, or a new category "
        "falls off the page")


def test_a_slow_request_never_wipes_the_page():
    """Nothing on this site takes away what somebody is already looking at.

    The cold-start ladder used to `clear(host)` before showing its notice, so a
    slow request replaced whatever was on screen with a loading bar and then
    rebuilt the whole page when it came back. On a page already read that is a
    flash of nothing; on one with a half-finished form it looked as though the
    form had been thrown away.

    The notice goes ABOVE the page now. A button that started something shows
    its own spinner instead — see `button` in ui.js.
    """
    api_js = (PUBLIC / "js/api.js").read_text(encoding="utf-8")
    ladder = api_js[api_js.index("function startColdStartLadder"):]

    # The CALL, not the words: the comment above it explains why it is gone.
    code = chr(10).join(line for line in ladder.splitlines()
                     if not line.lstrip().startswith(("*", "//", "/*")))
    assert "clear(host)" not in code, (
        "the loading notice must not clear the page it is shown on")
    assert "insertBefore(node, host.firstChild)" in ladder, (
        "the notice belongs above the existing content, not instead of it")


def test_every_dialog_closes_when_the_page_behind_it_is_clicked():
    """Clicking the dark area is how people dismiss a modal, and a modal that
    ignores it feels stuck.

    `close()`, not a confirm: it is the same as Escape and the same as Cancel,
    so a dialog that guards unsaved work in its `cancel` handler guards it here
    too. The check-in panel relies on exactly that.
    """
    ui = (PUBLIC / "js/ui.js").read_text(encoding="utf-8")
    assert "export function closeOnBackdropClick" in ui

    hand_built = []
    for path in sorted(PUBLIC.glob("js/pages/*.js")):
        text = path.read_text(encoding="utf-8")
        if 'el("dialog"' not in text:
            continue
        if "closeOnBackdropClick" not in text:
            hand_built.append(path.name)
    assert hand_built == [], (
        "these build a <dialog> by hand and never let a backdrop click close "
        "it: " + ", ".join(hand_built))


# Names a browser supplies. Not exhaustive -- just what these pages touch.
BROWSER_GLOBALS = {
    "document", "window", "location", "localStorage", "sessionStorage",
    "console", "fetch", "setTimeout", "clearTimeout", "setInterval",
    "clearInterval", "Promise", "Object", "Array", "String", "Number",
    "Boolean", "Math", "Date", "JSON", "Set", "Map", "Error", "RegExp",
    "encodeURIComponent", "decodeURIComponent", "isNaN", "parseInt",
    "parseFloat", "alert", "confirm", "prompt", "navigator", "Event",
    "URL", "URLSearchParams", "AbortController", "Intl", "undefined", "NaN",
    "Infinity", "requestAnimationFrame", "matchMedia", "getComputedStyle",
}


def _walk(node, visit, parent=None):
    """Depth-first over an esprima AST, carrying each node's parent."""
    if isinstance(node, list):
        for item in node:
            _walk(item, visit, parent)
        return
    if not hasattr(node, "type"):
        return
    visit(node, parent)
    for key in dir(node):
        if key.startswith("_") or key in ("type", "range", "loc"):
            continue
        _walk(getattr(node, key), visit, node)


def _binds(node):
    """Every name bound anywhere in this subtree.

    NESTED FUNCTIONS COUNT. `render()` is full of `(row) => ...` callbacks, and
    `row` there is that arrow's own parameter, not a read of some sibling's
    variable of the same name. Missing those made the check unusable: eighty
    false positives, which is a check nobody would keep.
    """
    names = set()

    def take(target):
        if target is None:
            return
        kind = getattr(target, "type", None)
        if kind == "Identifier":
            names.add(target.name)
        elif kind == "ObjectPattern":
            for prop in getattr(target, "properties", None) or []:
                take(getattr(prop, "value", None) or getattr(prop, "argument", None))
        elif kind == "ArrayPattern":
            for element in getattr(target, "elements", None) or []:
                take(element)
        elif kind == "AssignmentPattern":
            take(getattr(target, "left", None))
        elif kind == "RestElement":
            take(getattr(target, "argument", None))

    def visit(node, _parent):
        if node.type == "VariableDeclarator":
            take(node.id)
        elif node.type in ("FunctionDeclaration", "ClassDeclaration")                 and getattr(node, "id", None):
            names.add(node.id.name)
        if node.type in ("FunctionDeclaration", "FunctionExpression",
                         "ArrowFunctionExpression"):
            for param in getattr(node, "params", None) or []:
                take(param)
        if node.type == "CatchClause":
            take(getattr(node, "param", None))

    _walk(node, visit)
    return names


def _declared_in(function):
    """Every name this function binds, including inside its own callbacks.

    Its OWN parameters go through the same unpacking as everything else:
    `loadMore(first = false)` and `textFor(row, key, { size } = {})` bind
    `first` and `size` just as surely as a plain name does, and treating only
    plain names as bindings reported all four as unresolvable reads.
    """
    names = _binds(getattr(function, "body", None))
    names |= _binds_params(function)
    return names


def _binds_params(function):
    """The names a function's own parameter list binds, patterns included."""
    holder = type("_Params", (), {"type": "Program", "body": []})()
    names = set()

    def visit(node, _parent):
        pass

    # Reuse the same unpacking by handing `_binds` a throwaway function whose
    # body is empty: what it returns for the params is what matters.
    class _Shim:
        type = "ArrowFunctionExpression"
        params = getattr(function, "params", None) or []
        body = holder

    names |= _binds(_Shim())
    return names


def _reads(function):
    """Identifiers this function READS, ignoring property names and its own
    declarations. Approximate on purpose: a false positive is a name to
    rename, and a false negative is the bug this exists to catch."""
    used = set()

    def visit(node, parent):
        if node.type != "Identifier":
            return
        if parent is not None:
            # `a.b` reads `a`, not `b`.
            if parent.type == "MemberExpression" and not getattr(parent, "computed", False) \
                    and getattr(parent, "property", None) is node:
                return
            # `{ b: value }` declares the key `b`, it does not read it.
            if parent.type == "Property" and getattr(parent, "key", None) is node \
                    and not getattr(parent, "computed", False):
                return
            if parent.type in ("VariableDeclarator", "FunctionDeclaration",
                               "ClassDeclaration") \
                    and getattr(parent, "id", None) is node:
                return
        used.add(node.name)

    _walk(getattr(function, "body", None), visit)
    return used


def test_no_page_helper_reads_a_variable_from_a_sibling_function():
    """The bug esprima parsing could not see, and the suite was blind to.

    `columns()` in roster.js read `school`, which is declared with `const`
    inside `render()` -- a SIBLING, not an enclosing scope. Valid JavaScript
    to parse and a ReferenceError to run, and it only threw for a chapter with
    people on its roster: an empty one renders an empty state, never calls
    `columns`, and looked perfectly fine. It reached a real sponsor.

    This walks each page module: for every top-level function inside the page
    function, it collects the names that function declares, then asserts no
    OTHER function at the same level reads one of them without declaring or
    receiving it.
    """
    esprima = pytest.importorskip("esprima")

    problems = []
    for path in sorted(PUBLIC.glob("js/pages/*.js")):
        # `range` so the page function can be told from its helpers by span.
        tree = esprima.parseModule(path.read_text(encoding="utf-8"),
                                   {"range": True})

        found = []

        def collect(node, _parent, into=found):
            if node.type == "FunctionDeclaration" and getattr(node, "id", None):
                into.append(node)

        _walk(tree, collect)
        if len(found) < 2:
            continue

        # The page function is the one that contains all the others: the widest
        # range. Everything declared DIRECTLY inside it is a sibling helper.
        page = max(found, key=lambda n: n.range[1] - n.range[0])
        inside = [n for n in found
                  if n is not page
                  and page.range[0] < n.range[0] < page.range[1]]
        # DIRECT children only. A function nested inside another helper closes
        # over that helper's variables perfectly legally -- `unsavedNote()`
        # lives inside `open_()` and reads its `noteBox`. Only functions that
        # are siblings of each other can fail to see one another.
        helpers = [n for n in inside
                   if not any(other is not n
                              and other.range[0] < n.range[0]
                              and n.range[1] <= other.range[1]
                              for other in inside)]
        if len(helpers) < 2:
            continue

        # Names the page binds OUTSIDE any helper: `data`, `sheet`, `errors`.
        # Shared closure state, and every helper may read it.
        #
        # Found by range rather than by subtracting the helpers' own bindings:
        # a page-level `levels` that a helper also declares locally would be
        # subtracted away, and every other helper reading the page-level one
        # would then look like the bug.
        spans = [(h.range[0], h.range[1]) for h in helpers]

        shared = set()

        def take_shared(node, _parent):
            if node.type != "VariableDeclarator":
                return
            start = node.range[0]
            if any(lo <= start < hi for lo, hi in spans):
                return
            if node.id.type == "Identifier":
                shared.add(node.id.name)

        _walk(page.body, take_shared)
        shared |= {h.id.name for h in helpers}
        for param in getattr(page, "params", None) or []:
            if getattr(param, "type", None) == "Identifier":
                shared.add(param.name)

        # Module scope: imports, and anything declared at the top of the file.
        module_names = set()

        def take_module(node, _parent):
            if node.type in ("ImportSpecifier", "ImportDefaultSpecifier",
                             "ImportNamespaceSpecifier"):
                module_names.add(node.local.name)
            elif node.type == "VariableDeclarator"                     and node.id.type == "Identifier"                     and not (page.range[0] <= node.range[0] < page.range[1]):
                module_names.add(node.id.name)
            elif node.type == "FunctionDeclaration" and getattr(node, "id", None):
                module_names.add(node.id.name)

        _walk(tree, take_module)

        owned = {h.id.name: _declared_in(h) for h in helpers}
        for helper in helpers:
            # Everything this helper can legitimately see.
            visible = (owned[helper.id.name] | {helper.id.name} | shared
                       | module_names | BROWSER_GLOBALS)
            for name in sorted(_reads(helper)):
                if name in visible:
                    continue
                # It resolves NOWHERE it can reach. If a sibling declares it,
                # say so -- that is the shape the real bug took.
                #
                # NOT "declared by exactly one sibling": three helpers took
                # `school` as a parameter, so the real bug had four owners and
                # an earlier version of this check let it straight through. A
                # test that passes without catching its own bug is worse than
                # no test.
                owners = sorted(other for other, names in owned.items()
                                if other != helper.id.name and name in names)
                where = (f", which {' and '.join(o + '()' for o in owners)} "
                         f"declare{'s' if len(owners) == 1 else ''}"
                         if owners else " and nothing in scope declares it")
                problems.append(
                    f"{path.name}: {helper.id.name}() reads '{name}'{where}")

    assert problems == [], (
        "these read a variable that lives in a sibling function, which is a "
        "ReferenceError the moment the line runs:\n  " + "\n  ".join(problems))


def test_the_csp_allows_the_inline_theme_script():
    """A stale hash blocks the script silently.

    The theme has to run before the first paint, so it cannot move into a file,
    so `script-src` names it by the hash of its contents rather than opening
    the page to every inline script. Edit that script by one character without
    recomputing and the browser refuses to run it -- with no error anybody
    reads, and one symptom: a white flash on a dark-mode phone.

    The hash is taken over the LF form. Git stores this file with LF and checks
    it out on Windows with CRLF, so hashing the working copy gives an answer
    the browser will never compute.
    """
    import importlib.util

    root = pathlib.Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location(
        "check_csp_hash", root / "scripts" / "check_csp_hash.py")
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)

    html = (PUBLIC / "index.html").read_text(encoding="utf-8")
    want, have = checker.wanted(html), checker.recorded(html)

    assert want, "no inline script found; the pattern or the page has changed"
    assert want == have, (
        "the policy does not allow the inline script on the page. Run "
        "`python scripts/check_csp_hash.py --write`.\n"
        f"  on the page: {want}\n  in the policy: {have}")


def test_the_csp_does_not_allow_every_inline_script():
    """`script-src 'unsafe-inline'` would allow anything injected onto the page,
    which is most of what a policy is for."""
    html = (PUBLIC / "index.html").read_text(encoding="utf-8")
    policy = re.search(r'http-equiv="Content-Security-Policy" content="(.*?)"',
                       html, re.S)
    assert policy, "index.html has no Content-Security-Policy"
    directives = policy.group(1)

    script_src = re.search(r"script-src([^;]*)", directives)
    assert script_src, "the policy sets no script-src"
    assert "unsafe-inline" not in script_src.group(1)
    assert "unsafe-eval" not in directives, "nothing here evaluates a string"
    assert "object-src 'none'" in directives


# ---------------------------------------------------------------------------
# Specificity, where it has already cost something
# ---------------------------------------------------------------------------

def _specificity(selector: str) -> tuple[int, int, int]:
    """(ids, classes, elements) for one selector, near enough for this check.

    Counts `#id`, then classes plus attribute selectors plus pseudo-classes,
    then type selectors plus pseudo-elements. Good enough to compare an
    everyday stylesheet selector against `input[type="text"]`; it does not
    implement `:is()`, `:where()` or `:not()`, none of which this stylesheet
    uses.
    """
    selector = re.sub(r"::[\w-]+", " PSEUDOELEMENT ", selector)
    ids = len(re.findall(r"#[\w-]+", selector))
    classes = (len(re.findall(r"\.[\w-]+", selector))
               + len(re.findall(r"\[[^\]]*\]", selector))
               + len(re.findall(r":[\w-]+", selector)))
    stripped = re.sub(r"[#.][\w-]+|\[[^\]]*\]|:[\w-]+", " ", selector)
    elements = (len(re.findall(r"\b[a-zA-Z][\w-]*\b", stripped))
                - stripped.count("PSEUDOELEMENT")
                + selector.count("PSEUDOELEMENT"))
    return (ids, classes, elements)


def test_every_rule_that_styles_an_input_actually_wins():
    """The bug that made the access code impossible to type on a phone.

    `app.css` styles text fields with

        input[type="text"], input[type="email"], … { padding: … }

    which is specificity (0,1,1). A rule written as a bare `.some-class` is
    (0,1,0) and LOSES to it no matter how far down the file it sits -- so a
    class meant to restyle an input silently does nothing, and the failure is
    invisible in the source: the rule is right there, it reads correctly, and
    the browser ignores the half of it that collides.

    Two rules had it. `.code-box` asked for no side padding and kept the base
    rule's 0.75rem, twice over, along with the small-screen rules written to
    fix that; on a 320px phone it left each of the thirteen boxes about 18px
    wide carrying 24px of padding and 2px of border, which is negative room for
    the character. People typed their code and watched nothing appear. And
    `.mono` lost its font-family, so the three inputs that ask for a monospaced
    face -- the access code, the four-digit test number, the code on the
    impersonate form -- were all rendering in the sans one.

    Naming the element is the fix: `input.code-box` is (0,1,1), ties, and wins
    on order.
    """
    css = (PUBLIC / "app.css").read_text(encoding="utf-8")
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)      # comments are not CSS

    # Classes the JS sets on an <input>. Only these can collide; a class on a
    # div has nothing to outrank.
    on_inputs: set[str] = set()
    for path in JS_FILES:
        source = path.read_text(encoding="utf-8")
        for match in re.finditer(r'el\(\s*"input"\s*,\s*\{(.*?)\}\s*[,)]',
                                 source, re.S):
            for names in re.findall(r'class:\s*"([^"]+)"', match.group(1)):
                on_inputs.update(names.split())

    # The rule to beat, and the properties it sets. Anything else a class sets
    # is uncontested and fine.
    base = re.search(r'input\[type="text"\][^{]*\{([^}]*)\}', css)
    assert base, "the base input rule has moved or changed shape"
    base_at = base.start()
    base_specificity = (0, 1, 1)
    contested = {line.split(":")[0].strip()
                 for line in base.group(1).split(";") if ":" in line}

    # For each class the JS puts on an input, and each property the base rule
    # also sets, ask the cascade's question rather than a per-rule one: is
    # there ANY rule for this class that beats the base rule for that property?
    # A rule that loses is harmless if a later, stronger one supplies the same
    # thing -- which is exactly how `.mono` and `input.mono` divide the work.
    wins_for: dict[tuple[str, str], bool] = {}

    for rule in re.finditer(r"([^{}]+)\{([^}]*)\}", css):
        selector, body = rule.group(1).strip(), rule.group(2)
        if selector.startswith("@") or not selector:
            continue
        declared = {line.split(":")[0].strip()
                    for line in body.split(";") if ":" in line} & contested
        if not declared:
            continue

        parts = [part.strip() for part in selector.split(",")]
        for name in on_inputs:
            matching = [part for part in parts
                        if re.search(r"\." + re.escape(name) + r"\b", part)]
            if not matching:
                continue
            # What decides the cascade for an input carrying this class is the
            # strongest part of the selector that matches it.
            best = max(_specificity(part) for part in matching)
            wins = best > base_specificity or (
                best == base_specificity and rule.start() > base_at)
            for prop in declared:
                wins_for[(name, prop)] = wins_for.get((name, prop), False) or wins

    problems = [f"`.{name}` sets {prop} on an input and never beats "
                f'`input[type="text"], …`'
                for (name, prop), wins in sorted(wins_for.items()) if not wins]

    assert problems == [], (
        'these lose to `input[type="text"], …` (0, 1, 1) and do nothing. Name '
        "the element, and put the rule BELOW that one -- a tie is settled by "
        "which comes last:\n  " + "\n  ".join(problems))


def test_the_code_boxes_have_no_side_padding():
    """The specific thing that broke, asserted in its own right.

    Thirteen boxes across a phone leave each one about 18px wide. Any side
    padding at all is most of that, and the character has nowhere to render.
    The character is centred, so there is nothing for the padding to do.
    """
    css = (PUBLIC / "app.css").read_text(encoding="utf-8")
    rule = re.search(r"input\.code-box\s*\{([^}]*)\}", css)
    assert rule, "input.code-box has been renamed or lost its `input`"

    padding = re.search(r"padding:\s*([^;]+);", rule.group(1))
    assert padding, "input.code-box no longer sets its own padding"
    parts = padding.group(1).split()
    sides = parts[1] if len(parts) > 1 else parts[0]
    assert sides == "0", f"the code boxes have {sides} of side padding"
