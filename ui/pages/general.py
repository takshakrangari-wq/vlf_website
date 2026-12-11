"""
ui/pages/general.py - Home, category picker, error pages and the
"Are you sure?" confirmation page.
"""
from dominate.tags import (a, button, div, form, h1, h2, input_, p, section,
                           span, strong)
from flask import url_for
from flask_login import current_user

from config import CATEGORIES
from ui.components import (button_link, empty_state, hidden_tag, icon,
                           icon_tile, item_card)
from ui.layout import page


# ---------------------------------------------------------------------------
# Home
# ---------------------------------------------------------------------------
def home_page(recent_items, stats):
    # Lighter overlay on the home page so the yellow sign shows through
    doc, main = page(body_class="home")
    with main:
        with section(cls="hero"):
            h1("VLF", cls="hero-logo")
            # A soft dark glass panel behind the white text keeps it readable
            with div(cls="hero-text"):
                p("Vishwakarma Lost & Found", cls="hero-subtitle")
                p("Lost something on campus? Found something that isn't yours? "
                  "You're in the right place.", cls="hero-tagline")
            with div(cls="stats"):
                with span(cls="glass stat-pill"):
                    icon("package")
                    span("Items found: ")
                    strong(str(stats["found"]), cls="stat-found")
                with span(cls="glass stat-pill"):
                    icon("circle-check")
                    span("Items returned: ")
                    strong(str(stats["returned"]), cls="stat-returned")

        with section(cls="option-grid"):
            for href, tile, title, sub in [
                (url_for("choose_category", mode="lost"), "search",
                 "Find My Lost Item", "Browse items other students have found"),
                (url_for("choose_category", mode="found"), "package-plus",
                 "Upload a Found Item", "Help a classmate get their things back"),
            ]:
                with a(href=href, cls="glass option-card hover-lift reveal"):
                    icon_tile(tile, "lg")
                    with span(cls="option-text"):
                        span(title, cls="option-title")
                        span(sub, cls="option-sub")
                    icon("arrow-right", "arrow")

        with section(cls="section"):
            with div(cls="section-head"):
                h2("Recently Found")
                button_link(url_for("browse"), "See all", cls="btn btn-glass btn-sm", arrow=True)
            if recent_items:
                with div(cls="recent-strip"):
                    for item in recent_items:
                        item_card(item)
            else:
                empty_state("sparkles", "No items found yet. Be the first to help someone! 💛",
                            button_link(url_for("choose_category", mode="found"),
                                        "Upload a Found Item", "package-plus",
                                        cls="btn btn-primary mt-sm"))
    return doc.render()


# ---------------------------------------------------------------------------
# Category picker (both flows)
# ---------------------------------------------------------------------------
def categories_page(mode):
    lost = mode == "lost"
    doc, main = page("Find My Lost Item" if lost else "Upload a Found Item")
    with main:
        with section(cls="page-head"):
            with a(href=url_for("index"), cls="back-link"):
                icon("chevron-left")
                span("Back")
            if lost:
                h1("What did you lose?")
                p("Pick a category to see items students have found.")
            else:
                h1("What did you find?")
                p("Pick a category, then fill in a few details. Takes under a minute!")

        with div(cls="category-grid"):
            for cat in CATEGORIES:
                href = (url_for("browse", category=cat["slug"]) if lost
                        else url_for("upload", category=cat["slug"]))
                with a(href=href, cls="glass category-card hover-lift reveal"):
                    icon("arrow-right", "corner-arrow")
                    icon_tile(cat["icon"])
                    span(cat["name"], cls="category-name")
                    span(cat["examples"], cls="category-examples")

        if lost:
            with div(cls="btn-row center-row mt"):
                button_link(url_for("browse"), "Search all items", "search", cls="btn btn-glass")
                button_link(url_for("report_lost"), "Report Lost Item", "megaphone")
        elif not current_user.is_authenticated:
            p("You'll be asked to log in before uploading, so the owner knows who to contact.",
              cls="center mt small")
    return doc.render()


# ---------------------------------------------------------------------------
# Error pages (403, 404, 500)
# ---------------------------------------------------------------------------
def error_page(code, title, message):
    doc, main = page(title)
    with main:
        with section(cls="card error-card"):
            div(str(code), cls="error-code")
            h1(title)
            p(message)
            with div(cls="btn-row"):
                button_link(url_for("index"), "Go to Home", "house", cls="btn btn-primary btn-lg")
                button_link(url_for("browse"), "Browse found items", "search", cls="btn btn-glass btn-lg")
    return doc.render()


# ---------------------------------------------------------------------------
# "Are you sure?" page - replaces the old JavaScript pop-up.
# The button is a real POST form with a CSRF token.
# ---------------------------------------------------------------------------
def confirm_page(*, title, question, detail, action_url, confirm_label, cancel_url,
                 confirm_form, next_url=None):
    doc, main = page(title)
    with main:
        with section(cls="card confirm-card"):
            icon_tile("circle-help", round_=True)
            h1("Are you sure?")
            p(strong(question))
            p(detail, cls="small")
            with form(method="post", action=action_url):
                hidden_tag(confirm_form)
                if next_url:
                    input_(type="hidden", name="next", value=next_url)
                with div(cls="btn-row"):
                    button_link(cancel_url, "Cancel", cls="btn btn-glass btn-lg")
                    with button(type="submit", cls="btn btn-primary btn-lg"):
                        icon("circle-check")
                        span(confirm_label)
    return doc.render()
