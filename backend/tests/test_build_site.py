"""scripts/build_site.py: what GitHub Pages publishes in each mode."""

from __future__ import annotations

import pathlib

import pytest

import scripts.build_site as build

STATE = {"contact": "state@uhsjcl.org", "ordinal": "72nd", "year": "2027",
         "landing": {
             "coming_soon": {"title": "72nd CAJCL State Convention",
                             "body": "Irvine · March 12–13\n\n*aequam* <b>x</b>\n\n"
                                     "[Book](https://example.org/book) "
                                     "[Mail](mailto:a@b.org)"},
             "next_year": {"title": "See you", "body": "Thanks."}}}


def built(tmp_path, mode) -> pathlib.Path:
    out = tmp_path / "site"
    build.assemble(out, {**STATE, "mode": mode})
    return out


def test_coming_soon_puts_the_landing_at_the_root_and_the_site_at_admin(tmp_path):
    out = built(tmp_path, "coming_soon")
    landing = (out / "index.html").read_text(encoding="utf-8")
    assert "72nd CAJCL State Convention" in landing
    assert "Coming soon" in landing
    assert "<script" not in landing, "the landing page runs no script"
    assert (out / "_admin" / "index.html").exists()
    assert 'name="robots" content="noindex' in \
        (out / "_admin" / "index.html").read_text(encoding="utf-8")
    for asset in build.LANDING_ASSETS:
        assert (out / asset).exists(), asset
    assert (out / ".nojekyll").exists()
    assert (out / "404.html").read_text(encoding="utf-8") == landing


def test_open_puts_the_site_at_the_root(tmp_path):
    out = built(tmp_path, "open")
    assert 'id="main"' in (out / "index.html").read_text(encoding="utf-8")
    assert "#/admin" in (out / "_admin" / "index.html").read_text(encoding="utf-8")


def test_next_year_uses_its_own_text(tmp_path):
    out = built(tmp_path, "next_year")
    assert "See you" in (out / "index.html").read_text(encoding="utf-8")


def test_the_landing_text_is_escaped_and_links_become_buttons():
    body = build.render_body(STATE["landing"]["coming_soon"]["body"])
    assert "<b>" not in body and "&lt;b&gt;" in body
    assert "<em>aequam</em>" in body
    assert '<ul class="landing__buttons">' in body
    assert 'href="https://example.org/book" rel="noopener noreferrer"' in body
    assert 'href="mailto:a@b.org">' in body


def test_a_javascript_link_is_not_a_link():
    body = build.render_body("[click](javascript:alert(1))")
    assert "<a" not in body


def test_an_unknown_mode_fails_the_build(tmp_path):
    with pytest.raises(SystemExit):
        build.assemble(tmp_path / "site", {**STATE, "mode": "maintenance"})


def test_the_mode_comes_from_the_database(tmp_path):
    from backend.lib import migrate
    from backend.lib.db import connect

    path = str(tmp_path / "x.db")
    db = connect(path)
    migrate.run(db, verbose=False)
    db.close()
    state = build.read_state(path)
    assert state["mode"] == "coming_soon"
    assert state["landing"]["coming_soon"]["title"]
