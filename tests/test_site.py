"""The Python-only rules: no .html/.css/.js files, no JavaScript, the
stylesheet comes from ui/styles.py, icons are inline SVG. Plus security
basics (CSRF, production settings)."""
import os
import re

import pytest

from conftest import ROOT, add_found, html, login, make_user

PUBLIC_PAGES = ["/", "/login", "/register", "/browse", "/browse?tab=lost",
                "/choose/lost", "/choose/found", "/does-not-exist"]


def test_no_html_css_or_js_files_in_the_project():
    found = []
    for folder, subfolders, files in os.walk(ROOT):
        subfolders[:] = [s for s in subfolders if s not in {"venv", ".git", "__pycache__", ".pytest_cache"}]
        found += [os.path.join(folder, f) for f in files if f.endswith((".html", ".css", ".js"))]
    assert found == []


def test_no_javascript_on_any_page(client, app):
    uid = make_user(app)
    item_id = add_found(app, uid)
    login(client)
    pages = PUBLIC_PAGES + ["/profile", "/profile/edit", "/upload", "/report-lost",
                            f"/item/{item_id}", f"/item/{item_id}/return"]
    for url in pages:
        page = html(client.get(url))
        assert "<script" not in page, url
        assert not re.search(r'\son[a-z]+="', page), url          # no onclick= etc.
        assert "javascript:" not in page, url
        assert "data-lucide" not in page, url


def test_stylesheet_is_served_from_python(client):
    response = client.get("/styles.css")
    assert response.status_code == 200 and response.mimetype == "text/css"
    css = response.get_data(as_text=True)
    assert "--violet: #7B6CF6" in css and "--space: #05060F" in css   # Lost in Space palette
    assert "/static/img/space.jpg" in css and "rgba(5, 6, 15, 0.55)" in css
    assert "animation-timeline: scroll(root)" in css        # scroll-driven motion
    assert "prefers-reduced-motion" in css
    page = html(client.get("/"))
    link = re.search(r'href="(/styles\.css\?v=[0-9a-f]+)"', page)
    assert link, "pages must link /styles.css"
    cached = client.get(link.group(1))
    assert cached.cache_control.max_age == 31536000


def test_icons_are_inline_svg(client):
    page = html(client.get("/"))
    assert page.count('<svg class="icon') > 5
    assert 'aria-hidden="true"' in page


def test_every_page_has_layout_and_viewport(client):
    for url in PUBLIC_PAGES:
        page = html(client.get(url))
        assert page.startswith("<!DOCTYPE html>"), url
        assert 'name="viewport"' in page and 'class="navbar"' in page and 'class="footer"' in page, url


def test_404_page(client):
    response = client.get("/no/such/page")
    assert response.status_code == 404
    page = html(response)
    assert '<div class="error-code">404</div>' in page and "Back to Earth (Home)" in page
    assert "This page got lost in space too." in page


def test_csrf_protects_forms(app):
    app.config["WTF_CSRF_ENABLED"] = True
    client = app.test_client()
    page = html(client.get("/login"))
    assert 'name="csrf_token"' in page
    response = client.post("/login", data={"email": "priya.12210001@vit.edu", "password": "x"})
    assert response.status_code == 302                   # rejected: "Your form expired"


def test_home_counts_start_at_zero(client):
    page = html(client.get("/"))
    assert '<strong class="stat-found">0</strong>' in page
    assert '<strong class="stat-returned">0</strong>' in page
    assert "No items found yet" in page


def test_production_needs_secret_key(monkeypatch):
    from app import create_app
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app({"PRODUCTION": True, "SECRET_KEY": "", "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    prod = create_app({"PRODUCTION": True, "SECRET_KEY": "x" * 64, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    assert prod.debug is False


def test_app_module_has_top_level_app_and_absolute_paths():
    import app as app_module
    import config
    assert app_module.app is not None
    assert os.path.isabs(config.UPLOAD_FOLDER)
    assert os.path.isabs(config.BASE_DIR)


# ---------------------------------------------------------------------------
# Swiss Motion + Tilt-Shift effects (all CSS from ui/styles.py)
# ---------------------------------------------------------------------------
def test_scroll_effects_are_behind_supports_and_reduced_motion(client):
    css = client.get("/styles.css").get_data(as_text=True)
    assert "@supports (animation-timeline: view())" in css
    # every view()/scroll() timeline sits after (= inside) the @supports blocks
    first_supports = css.index("@supports (animation-timeline:")
    for timeline in ["animation-timeline: view()", "animation-timeline: view(inline)",
                     "animation-timeline: scroll(root)", "animation-timeline: --how"]:
        assert timeline in css, timeline
        assert css.index(timeline) > first_supports, timeline
    assert "@media (prefers-reduced-motion: no-preference)" in css
    reduced = css[css.index("@media (prefers-reduced-motion: reduce)"):]
    assert "animation: none !important" in reduced and "transition: none !important" in reduced
    assert "navigation: none" in css            # no page transitions with reduced motion


def test_view_transition_rule_and_names(client, app):
    css = client.get("/styles.css").get_data(as_text=True)
    assert "@view-transition {\n  navigation: auto;\n}" in css
    uid = make_user(app)
    item_id = add_found(app, uid, "Blue umbrella")
    browse = html(client.get("/browse"))
    detail = html(client.get(f"/item/{item_id}"))
    for part in ["photo", "title"]:
        name = f"view-transition-name: item-{item_id}-{part}"
        assert name in browse and name in detail        # the card morphs into the page
    assert browse.count(f"item-{item_id}-photo") == 1   # names must be unique on a page


def test_3d_and_phone_rules(client):
    css = client.get("/styles.css").get_data(as_text=True)
    assert "perspective(900px) rotateX(var(--tilt)) translateZ(var(--depth))" in css
    assert "--tilt: 25deg" in css and "--depth: -80px" in css
    phone = css[css.index("@media (max-width: 600px)"):]
    assert "--tilt: 12deg" in phone and "--ts-blur: 8px" in phone
    assert "@media (min-width: 601px)" in css            # stacking cards only above phone size
    assert "position: sticky" in css[css.index("@media (min-width: 601px)"):]
    assert "mask-image: linear-gradient(to right, transparent 0" in css   # carousel soft edges
    assert "<script" not in css


def test_home_has_new_sections_and_real_numbers(client):
    page = html(client.get("/"))
    assert 'class="tilt-shift"' in page and 'class="how-steps"' in page
    assert page.count('class="how-step"') == 4
    assert 'class="edge-blur edge-top"' in page and 'class="edge-blur edge-bottom"' in page
    assert '<strong class="stat-found">0</strong>' in page      # the real number stays in the page
    assert "<script" not in page


# ---------------------------------------------------------------------------
# "Lost in Space" theme
# ---------------------------------------------------------------------------
def test_every_stickman_returns_valid_svg():
    import xml.etree.ElementTree as ET
    from ui import stickmen
    names = ["floating", "searching", "catching", "handover", "shrug", "falling", "door", "celebrate"]
    assert [f.__name__ for f in stickmen.ALL_POSES] == names
    for function in stickmen.ALL_POSES:
        svg = str(function(120))
        root = ET.fromstring(svg)                     # well-formed XML
        assert root.tag == "{http://www.w3.org/2000/svg}svg", function.__name__
        assert root.get("aria-hidden") == "true" and root.get("width") == "120"
        assert f"stickman {function.__name__}" in root.get("class")
        assert 'stroke-linecap="round"' in svg and "#F2EEFF" in svg


def test_404_page_has_falling_stickman(client):
    page = html(client.get("/no/such/page"))
    assert 'class="stickman falling"' in page and 'class="sm-fall"' in page


def test_empty_states_have_shrug_stickman(client, app):
    home = html(client.get("/"))
    browse = html(client.get("/browse?q=zzzz"))
    make_user(app)
    login(client)
    profile = html(client.get("/profile"))
    for page in (home, browse, profile):
        assert 'class="stickman shrug"' in page
        assert "Nothing here yet... the universe is quiet today." in page


def test_stickmen_on_home_and_login(client):
    home = html(client.get("/"))
    for pose in ("floating", "searching", "catching"):
        assert f'class="stickman {pose}"' in home, pose
    assert 'class="orbit-ring"' in home and 'class="hero-glow"' in home
    for url in ("/login", "/register"):
        assert 'class="stickman door"' in html(client.get(url)), url


def test_returned_item_shows_handover_and_celebrate(client, app):
    uid = make_user(app)
    item_id = add_found(app, uid)
    login(client)
    client.post(f"/item/{item_id}/return")
    page = html(client.get(f"/item/{item_id}"))
    assert "Returned ✓" in page and 'class="stickman celebrate"' in page


def test_starfield_is_seeded_and_reduced_motion_stops_it(client):
    from ui import styles
    css = client.get("/styles.css").get_data(as_text=True)
    page = html(client.get("/"))
    for layer in ("sm-a", "sm-b", "md", "lg"):
        assert f'class="stars stars-{layer}"' in page
    # Same seed -> exactly the same sky every time the stylesheet is built
    assert styles.build_stylesheet() == css
    assert css.count("vw ") >= 300
    # Animations only without "reduce motion", and a global off switch
    assert "@media (prefers-reduced-motion: no-preference)" in css
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert "animation: none !important" in css
    for name in ("sm-bob", "sm-fall", "twinkle", "warp", "orbit", "streak"):
        assert f"@keyframes {name}" in css, name
    # The scroll effects are inside @supports
    assert css.index("@supports (animation-timeline: view())") < css.index("@keyframes warp")
    # Phones: fewer stars
    assert re.search(r"@media \(max-width: 600px\) \{\s*\.stars-sm-b \{\s*display: none;", css)


def test_no_script_anywhere(client, app):
    uid = make_user(app)
    item_id = add_found(app, uid)
    login(client)
    for url in PUBLIC_PAGES + ["/profile", f"/item/{item_id}", "/browse?q=zzzz", "/styles.css"]:
        assert "<script" not in client.get(url).get_data(as_text=True).lower(), url
