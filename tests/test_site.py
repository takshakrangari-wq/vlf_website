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
    assert "--yellow: #FFD400" in css
    assert "/static/img/background.jpg" in css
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
    assert '<div class="error-code">404</div>' in page and "Go to Home" in page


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
