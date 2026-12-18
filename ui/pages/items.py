"""
ui/pages/items.py - Browse/search, found item + lost report details,
upload form, report-lost form and the thank-you page.
"""
from datetime import date

from dominate.tags import (a, article, button, dd, details, div, dl, dt, em,
                           form, h1, h2, input_, label, nav, option, p,
                           section, select, span, strong, summary)
from flask import url_for
from flask_login import current_user

from config import CATEGORIES, branch_label
from ui.components import (button_link, empty_state, field, hidden_tag, icon,
                           icon_tile, item_card, item_photo, lost_card,
                           nice_date, photo_picker, readonly_box,
                           reveal_words, switch, vt_name)
from ui.layout import page
from ui.stickmen import celebrate, handover


# ---------------------------------------------------------------------------
# Browse / search  (tab = "found" or "lost")
# ---------------------------------------------------------------------------
def browse_page(*, tab, pagination, category, filters, q, show_closed, date_from, date_to):
    lost = tab == "lost"
    closed_word = "recovered" if lost else "returned"
    tab_arg = "lost" if lost else None
    title = category["name"] if category else ("Lost reports" if lost else "Found items")

    doc, main = page(title)
    with main:
        with section(cls="page-head page-head-row"):
            with div():
                with a(href=url_for("choose_category", mode="lost"), cls="back-link"):
                    icon("chevron-left")
                    span("Categories")
                with div(cls="title-with-icon"):
                    icon_tile(category["icon"] if category else "search", "sm")
                    reveal_words(h1, category["name"] if category else "Find My Lost Item")
            button_link(url_for("report_lost", category=category["slug"] if category else None),
                        "Report Lost Item", "megaphone")

        # Tabs: Found items / Lost reports (the filters are kept)
        with nav(cls="glass tabs", aria_label="What to show"):
            with a(href=url_for("browse", **filters), cls="tab" + ("" if lost else " active")):
                icon("package")
                span("Found Items")
            with a(href=url_for("browse", tab="lost", **filters), cls="tab" + (" active" if lost else "")):
                icon("megaphone")
                span("Lost Reports")
        p("Found something? Check whether someone is already looking for it." if lost
          else "Newest first. Spot yours? Open it and contact the finder.", cls="tab-note")

        # Search & filters: a GET form, so the URL can be shared
        with form(method="get", action=url_for("browse"), cls="card filter-card"):
            if lost:
                input_(type="hidden", name="tab", value="lost")
            with div(cls="search-row"):
                with div(cls="search-box"):
                    icon("search")
                    input_(type="search", name="q", value=q, cls="form-control",
                           placeholder="Search name, description or place…", aria_label="Search")
                button("Search", type="submit", cls="btn btn-primary")

            panel = details(cls="filters")
            if filters.get("date_from") or filters.get("date_to") or filters.get("category"):
                panel["open"] = "open"
            with panel:
                with summary():
                    icon("sliders-horizontal")
                    span("More filters")
                with div(cls="filter-grid"):
                    with div(cls="form-group"):
                        label("Category", _for="category", cls="form-label")
                        with select(name="category", id="category", cls="form-control"):
                            option("All categories", value="")
                            for cat in CATEGORIES:
                                opt = option(cat["name"], value=cat["slug"])
                                if category and category["slug"] == cat["slug"]:
                                    opt["selected"] = "selected"
                    word = "Lost" if lost else "Found"
                    for name, text_, value in [("date_from", f"{word} from", date_from),
                                               ("date_to", f"{word} until", date_to)]:
                        with div(cls="form-group"):
                            label(text_, _for=name, cls="form-label")
                            input_(type="date", name=name, id=name, cls="form-control",
                                   value=value.isoformat() if value else "",
                                   max=date.today().isoformat())

            with div(cls="filter-footer"):
                switch("show_returned", f"Show {closed_word} items", show_closed)
                with div(cls="btn-row", style="margin:0"):
                    if filters:
                        a("Clear all", href=url_for("browse", tab=tab_arg), cls="link small",
                          style="align-self:center")
                    button("Apply filters", type="submit", cls="btn btn-glass btn-sm")

        with p(cls="result-count"):
            total = pagination.total
            span(f"{total} {'report' if lost else 'item'}{'' if total == 1 else 's'}")
            if q:
                span(" for “")
                strong(q)
                span("”")

        if pagination.items:
            with div(cls="item-grid"):
                for entry in pagination.items:
                    lost_card(entry) if lost else item_card(entry)
            if pagination.pages > 1:
                _pagination(pagination, tab_arg, filters)
        else:
            extra = []
            if filters:
                extra.append(p("Try a different search word or ",
                               a("clear the filters", href=url_for("browse", tab=tab_arg), cls="link"),
                               "."))
            extra.append(button_link(
                url_for("report_lost", category=category["slug"] if category else None),
                "Can't find it? Report your lost item", cls="btn btn-primary btn-lg mt-sm", arrow=True))
            empty_state("No lost reports here yet." if lost else "No items found yet, check back soon!",
                        *extra)
    return doc.render()


def _pagination(pagination, tab_arg, filters):
    with nav(cls="pagination", aria_label="Pages"):
        if pagination.has_prev:
            with a(href=url_for("browse", tab=tab_arg, page=pagination.prev_num, **filters),
                   cls="glass page-btn"):
                icon("chevron-left")
                span("Prev")
        for number in pagination.iter_pages(left_edge=1, right_edge=1, left_current=1, right_current=2):
            if number is None:
                span("…", cls="page-gap")
            elif number == pagination.page:
                span(str(number), cls="page-btn current", aria_current="page")
            else:
                a(str(number), href=url_for("browse", tab=tab_arg, page=number, **filters),
                  cls="glass page-btn")
        if pagination.has_next:
            with a(href=url_for("browse", tab=tab_arg, page=pagination.next_num, **filters),
                   cls="glass page-btn"):
                span("Next")
                icon("chevron-right")


# ---------------------------------------------------------------------------
# Detail pages (found item + lost report share one layout)
# ---------------------------------------------------------------------------
def _fact(icon_name, label_text, value):
    with div():
        with dt():
            icon(icon_name)
            span(label_text)
        dd(value)


def _contact_panel(heading, person, *, show_buttons, whatsapp_url, tip, closed_text, login_text):
    with section(cls="glass contact-panel"):
        h2(heading)
        if current_user.is_authenticated:
            with div(cls="contact-person"):
                icon_tile("user", "sm", round_=True)
                with div():
                    p(person.full_name, cls="contact-name")
                    span(f"{branch_label(person.branch)} · Division {person.division}", cls="small")
            with p(cls="contact-phone"):
                icon("phone")
                span(f"+91 {person.phone[:5]} {person.phone[5:]}")
            if show_buttons:
                with div(cls="btn-row"):
                    button_link(f"tel:+91{person.phone}", "Call", "phone")
                    button_link(whatsapp_url, "WhatsApp", "message-circle", cls="btn btn-whatsapp",
                                target="_blank", rel="noopener")
                p(tip, cls="small")
            elif closed_text:
                # Item went home: one stickman hands it to the other
                with div(cls="sm-wrap sm-handover"):
                    handover(200)
                p(closed_text, cls="small mt-sm")
        else:
            with div(cls="locked-box"):
                icon_tile("lock", "sm", round_=True)
                p(login_text)
                button_link(url_for("login", next=_current_path()), "Log in to contact",
                            "log-in", cls="btn btn-primary btn-block")


def _current_path():
    from flask import request
    return request.path


def item_detail_page(item, whatsapp_url):
    is_owner = current_user.is_authenticated and current_user.id == item.user_id
    doc, main = page(item.item_name)
    with main:
        with a(href=url_for("browse", category=item.category), cls="back-link"):
            icon("chevron-left")
            span("Back to " + item.category_info["name"])

        with article(cls="detail" + (" is-returned" if item.is_returned else "")):
            with div(cls="glass detail-photo", style=vt_name("item", item.id, "photo")):
                item_photo(item, "lg")
                if not item.image_filename:
                    span("No photo was added", cls="small")
            with div():
                with div(cls="glass detail-info"):
                    with div(cls="badge-row"):
                        if item.is_returned:
                            span("Returned ✓", cls="badge badge-returned lg")
                        else:
                            span("Available", cls="badge badge-available lg")
                        if item.is_new and not item.is_returned:
                            span("NEW", cls="badge badge-new lg")
                        if is_owner:
                            span("You uploaded this", cls="badge badge-mine lg")
                    with div(cls="vt-title", style=vt_name("item", item.id, "title")):
                        h1(item.item_name, cls="detail-title")
                    with p(cls="item-category"):
                        icon(item.category_info["icon"])
                        span(item.category_info["name"])
                    p(item.description, cls="detail-description")
                    with dl(cls="facts"):
                        _fact("map-pin", "Found at", item.location_found)
                        _fact("calendar", "Date found", nice_date(item.date_found))
                        _fact("clock", "Listed on", nice_date(item.created_at))
                        if item.is_returned:
                            _fact("circle-check", "Returned on", nice_date(item.returned_at))

                _contact_panel(
                    "Found by", item.finder,
                    show_buttons=not item.is_returned and not is_owner,
                    whatsapp_url=whatsapp_url,
                    tip="Tip: describe something only the owner would know (a sticker, the "
                        "lock-screen, what's inside) so the finder knows it's really yours.",
                    closed_text="This item has already been returned to its owner. 🎉" if item.is_returned else None,
                    login_text="Log in to see the finder's name and phone number.")

        # Mark as returned: ONLY the uploader sees this (the server checks too)
        if is_owner:
            with section(cls="card owner-card", id="return"):
                if item.is_returned:
                    with div(cls="sm-wrap sm-celebrate"):
                        celebrate(110)
                    h2("Returned ✓")
                    p(f"You marked this as returned on {nice_date(item.returned_at)}. Thank you for helping!")
                else:
                    h2("Has the owner collected it?")
                    p("Once you've handed it back, mark it as returned so it disappears from the search results.")
                    button_link(url_for("mark_returned", item_id=item.id), "Mark as Returned", "circle-check")
    return doc.render()


def lost_detail_page(report, whatsapp_url):
    is_owner = current_user.is_authenticated and current_user.id == report.user_id
    doc, main = page("Lost: " + report.item_name)
    with main:
        with a(href=url_for("browse", tab="lost"), cls="back-link"):
            icon("chevron-left")
            span("Back to Lost Reports")

        with article(cls="detail" + (" is-returned" if report.is_recovered else "")):
            with div(cls="glass detail-photo", style=vt_name("lost", report.id, "photo")):
                item_photo(report, "lg")
                if not report.image_filename:
                    span("No photo was added", cls="small")
            with div():
                with div(cls="glass detail-info"):
                    with div(cls="badge-row"):
                        if report.is_recovered:
                            span("Recovered ✓", cls="badge badge-returned lg")
                        else:
                            span("Still searching", cls="badge badge-lost lg")
                        if is_owner:
                            span("Your report", cls="badge badge-mine lg")
                    with div(cls="vt-title", style=vt_name("lost", report.id, "title")):
                        h1(report.item_name, cls="detail-title")
                    with p(cls="item-category"):
                        icon(report.category_info["icon"])
                        span(report.category_info["name"])
                    p(report.description, cls="detail-description")
                    with dl(cls="facts"):
                        _fact("map-pin", "Probably lost at", report.location_lost)
                        _fact("calendar", "Date lost", nice_date(report.date_lost))
                        _fact("clock", "Reported on", nice_date(report.created_at))
                        if report.is_recovered:
                            _fact("circle-check", "Recovered on", nice_date(report.recovered_at))

                _contact_panel(
                    "Lost by", report.owner,
                    show_buttons=not report.is_recovered and not is_owner,
                    whatsapp_url=whatsapp_url,
                    tip="Found it? Contact the owner and ask them to describe it before you hand it over.",
                    closed_text="The owner already got this back. 🎉" if report.is_recovered else None,
                    login_text="Log in to see the owner's contact details.")

        if is_owner:
            with section(cls="card owner-card", id="recover"):
                if report.is_recovered:
                    with div(cls="sm-wrap sm-celebrate"):
                        celebrate(110)
                    h2("Recovered ✓")
                    p(f"You got this back on {nice_date(report.recovered_at)}. Glad it worked out!")
                else:
                    h2("Got it back?")
                    p("Mark your report as recovered so finders stop looking for it.")
                    button_link(url_for("mark_recovered", report_id=report.id),
                                "Mark as Recovered", "circle-check")
    return doc.render()


# ---------------------------------------------------------------------------
# Upload a found item / report a lost item
# ---------------------------------------------------------------------------
def upload_page(form, category):
    doc, main = page("Upload a Found Item")
    today = date.today().isoformat()
    with main:
        with section(cls="page-head"):
            with a(href=url_for("choose_category", mode="found"), cls="back-link"):
                icon("chevron-left")
                span("Change category")
            with div(cls="title-with-icon"):
                icon_tile(category["icon"] if category else "package-plus", "sm")
                h1("Upload a Found Item")
            p("Thank you for being honest! Fill in the details so the owner can find it.")

        with form_tag(multipart=True):
            hidden_tag(form)
            with h2(cls="form-section"):
                icon("package")
                span("About the item")
            field(form.item_name, required=True)
            field(form.category)
            field(form.description, required=True,
                  hint="Colour, brand, stickers, marks — anything that helps the owner recognise it.")
            with div(cls="form-row"):
                field(form.location_found, required=True)
                field(form.date_found, max=today, required=True)
            photo_picker(form.photo)

            # Finder details come from the logged-in user's profile (read-only)
            with h2(cls="form-section"):
                icon("user")
                span("Finder details ")
                span("from your profile", cls="note-tag")
            readonly_box([("Name", current_user.full_name),
                          ("Mobile", current_user.phone),
                          ("Branch", branch_label(current_user.branch)),
                          ("Division", current_user.division)])
            p("Wrong details? ", a("Edit your profile", href=url_for("edit_profile"), cls="link"),
              " first.", cls="small")
            with button(type="submit", cls="btn btn-primary btn-block btn-lg"):
                icon("upload")
                span("Upload Found Item")
    return doc.render()


def report_lost_page(form):
    doc, main = page("Report a Lost Item")
    today = date.today().isoformat()
    with main:
        with section(cls="page-head"):
            with a(href=url_for("browse", tab="lost"), cls="back-link"):
                icon("chevron-left")
                span("Lost reports")
            with div(cls="title-with-icon"):
                icon_tile("megaphone", "sm")
                h1("Report a Lost Item")
            p("Describe what you lost. Students who find it can see your report and contact you.")

        with form_tag(multipart=True):
            hidden_tag(form)
            with h2(cls="form-section"):
                icon("search")
                span("About the item")
            field(form.item_name, required=True)
            field(form.category)
            field(form.description, required=True,
                  hint="Colour, brand, stickers, what's inside — details only the owner would know help most.")
            with div(cls="form-row"):
                field(form.location_lost, required=True)
                field(form.date_lost, max=today, required=True)
            photo_picker(form.photo)

            with h2(cls="form-section"):
                icon("user")
                span("Finders will contact ")
                span("from your profile", cls="note-tag")
            readonly_box([("Name", current_user.full_name), ("Mobile", current_user.phone)])
            with button(type="submit", cls="btn btn-primary btn-block btn-lg"):
                icon("megaphone")
                span("Report Lost Item")
    return doc.render()


def form_tag(multipart=False):
    """A POST form in a glass card (novalidate: the server shows friendly errors)."""
    attrs = {"method": "post", "cls": "card form-card", "novalidate": "novalidate"}
    if multipart:
        attrs["enctype"] = "multipart/form-data"
    return form(**attrs)


def upload_success_page(item):
    doc, main = page("Thank you!")
    item_url = url_for("item_detail", item_id=item.id, _external=True)
    with main:
        with section(cls="card success-card"):
            icon_tile("circle-check-big", "lg", round_=True)
            h1(f"Thank you, {current_user.first_name}!")
            p("Your found item ", strong(f"“{item.item_name}”"),
              " is now listed on VLF. The owner can find it and contact you.")
            with div(cls="info-box"):
                icon("lightbulb")
                with div():
                    strong("When the owner collects it")
                    p("Open the item page (or your profile) and tap ", em("Mark as Returned"),
                      ". Only you can do this, because you uploaded it.")
            with div(cls="btn-row"):
                button_link(url_for("item_detail", item_id=item.id), "View your item",
                            cls="btn btn-primary btn-lg", arrow=True)
                button_link(url_for("choose_category", mode="found"), "Upload another",
                            cls="btn btn-glass btn-lg")
            p("Item link: ", a(item_url, href=item_url), cls="small mt")
    return doc.render()
