"""
ui/layout.py - The frame around every page: <head>, navbar, flash toasts,
footer and the back-to-top button. Built in Python with dominate.

Usage in a page function:

    doc, main = page("Title")
    with main:
        h1("Hello")
    return doc.render()
"""
import dominate
from dominate.tags import (a, br, div, footer, header, input_, label, link,
                           main as main_tag, meta, nav, p, span, strong)
from flask import get_flashed_messages, request, url_for
from flask_login import current_user

from ui.components import icon
from ui.styles import STYLESHEET_VERSION

SITE_NAME = "VLF – Vishwakarma Lost & Found"
TOAST_ICONS = {"success": "circle-check-big", "error": "triangle-alert"}

# Which navbar link is highlighted for each page (endpoint names from app.py)
FIND_PAGES = {"browse", "item_detail", "lost_detail", "report_lost",
              "confirm_recovered"}
UPLOAD_PAGES = {"upload", "upload_success"}
ACCOUNT_PAGES = {"login", "register", "register_details"}
PROFILE_PAGES = {"profile", "edit_profile", "confirm_returned"}


def page(title=None, body_class=""):
    """Create a full page. Returns (document, main) - add content to `main`."""
    doc = dominate.document(title=f"{title} – VLF" if title else SITE_NAME, lang="en")
    with doc.head:
        meta(charset="utf-8")
        meta(name="viewport", content="width=device-width, initial-scale=1")
        meta(name="theme-color", content="#1A1A1A")
        link(rel="icon", href=url_for("static", filename="img/placeholder.svg"))
        link(rel="preconnect", href="https://fonts.googleapis.com")
        link(rel="preconnect", href="https://fonts.gstatic.com", crossorigin="")
        link(rel="stylesheet",
             href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;600;700;800;900&family=Space+Grotesk:wght@500;600;700&display=swap")
        link(rel="stylesheet", href=url_for("stylesheet", v=STYLESHEET_VERSION))

    if body_class:
        doc.body["class"] = body_class
    doc.body["id"] = "top"

    with doc.body:
        a("Skip to content", href="#content", cls="btn btn-primary skip-link")
        _starfield()
        div(cls="scroll-progress", aria_hidden="true")   # filled by CSS as you scroll
        _navbar()
        _toasts()
        content = main_tag(cls="container main", id="content")
        _footer()
        with a(href="#top", cls="to-top", aria_label="Back to top"):
            icon("arrow-up")
        _edge_blur()
    return doc, content


def _navbar():
    endpoint = request.endpoint or ""
    mode = (request.view_args or {}).get("mode")

    def cls(*names):
        return " ".join(n for n in names if n)

    with header(cls="navbar"):
        with div(cls="container nav-inner"):
            with a(href=url_for("index"), cls="brand", aria_label="VLF home"):
                span("VLF", cls="brand-logo")
                with span(cls="brand-text"):
                    span("Vishwakarma")
                    br()
                    span("Lost & Found")

            with nav(cls="nav-links", aria_label="Main"):
                with a(href=url_for("index"), aria_label="Home",
                       cls=cls("active" if endpoint == "index" else "")):
                    icon("house")
                    span("Home", cls="nav-label")
                with a(href=url_for("choose_category", mode="lost"),
                       cls=cls("active" if endpoint in FIND_PAGES or mode == "lost" else "")):
                    span("Find")
                    span("Lost", cls="nav-long")
                with a(href=url_for("choose_category", mode="found"),
                       cls=cls("nav-cta", "active" if endpoint in UPLOAD_PAGES or mode == "found" else "")):
                    icon("upload")
                    span("Upload")
                    span("Found", cls="nav-long")
                if current_user.is_authenticated:
                    with a(href=url_for("profile"), title="My profile", aria_label="My profile",
                           cls=cls("active" if endpoint in PROFILE_PAGES else "")):
                        span(current_user.initials, cls="mini-avatar")
                        span("Profile", cls="nav-label")
                    with a(href=url_for("logout"), title="Log out", aria_label="Log out"):
                        icon("log-out")
                        span("Logout", cls="nav-long")
                else:
                    keep_page = endpoint not in ACCOUNT_PAGES | {"index", ""}
                    with a(href=url_for("login", next=request.full_path if keep_page else None),
                           cls=cls("active" if endpoint in ACCOUNT_PAGES else "")):
                        icon("log-in")
                        span("Login")


def _starfield():
    """Three fixed layers of tiny stars (small/many, medium, large/few).
    Each layer is one tiny element whose box-shadow list draws all its stars;
    the positions come from Python's random module with a fixed seed (see
    STARFIELD in ui/styles.py). The small layer is split in two so phones
    can hide half of it."""
    with div(cls="starfield", aria_hidden="true"):
        for name in ("sm-a", "sm-b", "md", "lg"):
            span(cls=f"stars stars-{name}")


def _edge_blur():
    """Fixed glass strips at the top and bottom of the screen. Each has three
    layers with more blur towards the edge, faded with mask-image, so content
    softly blurs as it scrolls under the navbar and off the bottom
    (the tilt-shift look). Pure CSS: see EFFECTS in ui/styles.py."""
    for side in ("top", "bottom"):
        with div(cls=f"edge-blur edge-{side}", aria_hidden="true"):
            for strength in ("1", "2", "3"):
                span(cls=f"eb eb-{strength}")


def _toasts():
    """Flash messages as glass toasts. No JavaScript: CSS fades them out after
    6 seconds, and the X is a <label> that ticks a hidden checkbox to hide one."""
    messages = get_flashed_messages(with_categories=True)
    if not messages:
        return
    with div(cls="toasts", aria_live="polite"):
        for number, (category, message) in enumerate(messages):
            toggle_id = f"toast-{number}"
            input_(type="checkbox", id=toggle_id, cls="toast-toggle", aria_label="Hide message")
            with div(cls=f"toast toast-{category}", role="status"):
                icon(TOAST_ICONS.get(category, "info"), "toast-icon")
                span(message, cls="toast-text")
                with label(_for=toggle_id, cls="toast-close", title="Close"):
                    icon("x")


def _footer():
    from datetime import date
    with footer(cls="footer"):
        with div(cls="container"):
            with p():
                strong("VLF")
                span(" · Vishwakarma Lost & Found")
            p(f"Made by students, for students · © {date.today().year}")
