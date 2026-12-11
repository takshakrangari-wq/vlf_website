"""
ui/components.py - Small reusable pieces of HTML, built in Python with dominate.

Every function returns a dominate element (or adds one to the element you
are currently inside a `with` block of). Text is escaped automatically;
`raw()` is only used for our own SVG icons and for WTForms' input HTML.
"""
import os

from dominate.tags import (a, article, div, h3, img, input_, label, p, small,
                           span, strong)
from dominate.util import raw
from flask import current_app, url_for

from ui.icons import svg


def icon(name, cls=""):
    """An inline SVG icon. Example: icon("map-pin")"""
    return raw(svg(name, cls))


def icon_tile(name, size="", round_=False):
    """An icon inside a glass tile. size: "", "sm" or "lg"."""
    classes = " ".join(c for c in ["icon-tile", size, "round" if round_ else ""] if c)
    return span(icon(name), cls=classes)


def nice_date(value):
    """04 Dec 2026"""
    return value.strftime("%d %b %Y") if value else ""


def hidden_tag(form):
    """The hidden CSRF token (and any hidden fields) of a Flask-WTF form."""
    return raw(str(form.hidden_tag()))


def field(f, hint=None, **attrs):
    """One form field: label + input + hint + error messages.
    `attrs` go on the input, e.g. field(form.phone, required=True)."""
    group = div(cls="form-group has-error" if f.errors else "form-group")
    with group:
        raw(str(f.label(class_="form-label")))
        raw(str(f(class_="form-control", **attrs)))
        if hint:
            small(hint, cls="hint")
        for error in f.errors:
            small(error, cls="error-text")
    return group


def photo_picker(f):
    """Photo upload box. The browser's own file button shows the chosen
    file's name, so this needs no JavaScript."""
    group = div(cls="form-group has-error" if f.errors else "form-group")
    with group:
        raw(str(f.label(class_="form-label")))
        with div(cls="photo-drop"):
            icon_tile("camera", "sm", round_=True)
            span("Take or choose a photo", cls="photo-prompt")
            raw(str(f(class_="photo-input",
                      accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp")))
            small("JPG, PNG or WEBP · max 5 MB · we shrink it for you", cls="hint")
        for error in f.errors:
            small(error, cls="error-text")
    return group


def photo_exists(filename):
    return bool(filename) and os.path.isfile(
        os.path.join(current_app.config["UPLOAD_FOLDER"], filename))


def item_photo(record, size=""):
    """The item's photo, or a yellow category icon if there is none
    (or the file has gone missing)."""
    if photo_exists(record.image_filename):
        return img(src=url_for("static", filename="uploads/" + record.image_filename),
                   alt="Photo of " + record.item_name, loading="lazy")
    return icon_tile(record.category_info["icon"], size)


def readonly_box(rows):
    """Grey box of read-only details: rows = [(label, value), ...]"""
    box = div(cls="readonly-box")
    with box:
        for label_text, value in rows:
            with div():
                span(label_text, cls="muted")
                strong(value)
    return box


def item_card(item):
    """One found-item glass card (home page + Found Items tab)."""
    url = url_for("item_detail", item_id=item.id)
    card = article(cls="glass item-card hover-lift reveal" + (" is-returned" if item.is_returned else ""))
    with card:
        with a(href=url, cls="item-photo", tabindex="-1", aria_hidden="true"):
            item_photo(item)
            if item.is_returned:
                span("Returned ✓", cls="badge badge-returned")
            elif item.is_new:
                span("NEW", cls="badge badge-new")
        with div(cls="item-body"):
            with p(cls="item-category"):
                icon(item.category_info["icon"])
                span(item.category_info["name"])
            h3(item.item_name, cls="item-name")
            with p(cls="item-meta"):
                icon("map-pin")
                span(item.location_found)
            with p(cls="item-meta"):
                icon("calendar")
                span(nice_date(item.date_found))
            with a(href=url, cls="btn btn-primary btn-block btn-sm"):
                span("View Details")
                icon("arrow-right", "arrow")
    return card


def lost_card(report):
    """One lost-report glass card (Lost Reports tab)."""
    url = url_for("lost_detail", report_id=report.id)
    card = article(cls="glass item-card lost-card hover-lift reveal"
                   + (" is-returned" if report.is_recovered else ""))
    with card:
        with a(href=url, cls="item-photo", tabindex="-1", aria_hidden="true"):
            item_photo(report)
            if report.is_recovered:
                span("Recovered ✓", cls="badge badge-returned")
            else:
                span("LOST", cls="badge badge-lost")
        with div(cls="item-body"):
            with p(cls="item-category"):
                icon(report.category_info["icon"])
                span(report.category_info["name"])
            h3(report.item_name, cls="item-name")
            with p(cls="item-meta"):
                icon("map-pin")
                span(report.location_lost)
            with p(cls="item-meta"):
                icon("calendar")
                span("Lost " + nice_date(report.date_lost))
            with a(href=url, cls="btn btn-primary btn-block btn-sm"):
                span("Contact Owner")
                icon("arrow-right", "arrow")
    return card


def button_link(href, text_, icon_name=None, cls="btn btn-primary", arrow=False, **attrs):
    """A link styled as a button."""
    link = a(href=href, cls=cls, **attrs)
    with link:
        if icon_name:
            icon(icon_name)
        span(text_)
        if arrow:
            icon("arrow-right", "arrow")
    return link


def empty_state(icon_name, message, *extra):
    """Glass box shown when a list is empty."""
    box = div(cls="glass empty-state reveal")
    with box:
        icon_tile(icon_name, round_=True)
        p(strong(message))
    # Added outside the `with` block on purpose: dominate then knows these
    # elements belong to the box and doesn't also add them to the page.
    for element in extra:
        box.add(element)
    return box


def switch(name, label_text, checked):
    """A toggle switch (a styled checkbox)."""
    lab = label(cls="switch")
    with lab:
        box = input_(type="checkbox", name=name, value="1")
        if checked:
            box["checked"] = "checked"
        with span(cls="switch-track"):
            span(cls="switch-thumb")
        span(label_text)
    return lab
