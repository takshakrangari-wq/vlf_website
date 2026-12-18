"""
ui/components.py - Small reusable pieces of HTML, built in Python with dominate.

Every function returns a dominate element (or adds one to the element you
are currently inside a `with` block of). Text is escaped automatically;
`raw()` is only used for our own SVG icons and for WTForms' input HTML.
"""
import os

from dominate.tags import (a, article, div, h3, img, input_, label, p, small,
                           span, strong)
from dominate.util import raw, text
from flask import current_app, url_for

from ui.icons import svg
from ui.stickmen import shrug


def icon(name, cls=""):
    """An inline SVG icon. Example: icon("map-pin")"""
    return raw(svg(name, cls))


def icon_tile(name, size="", round_=False):
    """An icon inside a glass tile. size: "", "sm" or "lg"."""
    classes = " ".join(c for c in ["icon-tile", size, "round" if round_ else ""] if c)
    return span(icon(name), cls=classes)


# ---------------------------------------------------------------------------
# Helpers for the scroll effects in ui/styles.py (EFFECTS). They only add
# classes, CSS variables and spans: the effects themselves are pure CSS.
# ---------------------------------------------------------------------------
def reveal_words(tag, words, **attrs):
    """A heading whose words slide up one by one as it scrolls into view.
    Each word is clipped by an outer span (Swiss "clip reveal"); --w is the
    word's position, used to stagger it. Screen readers read it normally.
    Example: reveal_words(h2, "Recently Found")"""
    attrs["cls"] = (attrs.get("cls", "") + " words").strip()
    heading = tag(**attrs)
    with heading:
        for number, word in enumerate(words.split()):
            if number:
                text(" ")
            with span(cls="w"):
                span(word, style=f"--w:{number}")
    return heading


def count_up(element, number, cls=""):
    """Wrap a number so CSS counts it up from 0 like an odometer: one column
    of digits 0-9 per digit, each sliding up to its digit (transform only,
    see .odo in ui/styles.py). The real number stays in the page for screen
    readers, tests and browsers without the effect."""
    wrapper = span(cls=("count " + cls).strip())
    wrapper.add(element)
    with wrapper:
        with span(cls="odo", aria_hidden="true"):
            for digit in str(int(number)):
                with span(cls="odo-col", style=f"--d:{digit}"):
                    for value in range(10):
                        span(str(value))
    return wrapper


def iso_block(icon_name):
    """A small 3D isometric block (CSS transforms only) with an icon on top."""
    block = span(cls="iso", aria_hidden="true")
    with block:
        with span(cls="iso-block"):
            span(icon(icon_name), cls="iso-top")
    return block


def vt_name(kind, record_id, part):
    """A unique view-transition-name, so the photo and title of a card morph
    into the same parts of the detail page. Example: vt_name("item", 7, "photo")"""
    return f"view-transition-name: {kind}-{int(record_id)}-{part}"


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
        with a(href=url, cls="item-photo", tabindex="-1", aria_hidden="true",
               style=vt_name("item", item.id, "photo")):
            item_photo(item)
            if item.is_returned:
                span("Returned ✓", cls="badge badge-returned")
            elif item.is_new:
                span("NEW", cls="badge badge-new")
        with div(cls="item-body"):
            with p(cls="item-category"):
                icon(item.category_info["icon"])
                span(item.category_info["name"])
            with div(cls="vt-title", style=vt_name("item", item.id, "title")):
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
        with a(href=url, cls="item-photo", tabindex="-1", aria_hidden="true",
               style=vt_name("lost", report.id, "photo")):
            item_photo(report)
            if report.is_recovered:
                span("Recovered ✓", cls="badge badge-returned")
            else:
                span("LOST", cls="badge badge-lost")
        with div(cls="item-body"):
            with p(cls="item-category"):
                icon(report.category_info["icon"])
                span(report.category_info["name"])
            with div(cls="vt-title", style=vt_name("lost", report.id, "title")):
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


QUIET_UNIVERSE = "Nothing here yet... the universe is quiet today."


def empty_state(message, *extra):
    """Glass box shown when a list is empty: a stickman shrugging on a tiny
    planet, the message, and a friendly space line."""
    box = div(cls="glass empty-state reveal")
    with box:
        with div(cls="sm-wrap sm-empty"):
            shrug(130)
        p(strong(message))
        p(QUIET_UNIVERSE, cls="small muted")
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
