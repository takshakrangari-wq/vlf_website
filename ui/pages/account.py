"""
ui/pages/account.py - Two-step sign up, login, set password, profile and
edit profile.
"""
from dominate.tags import (a, button, div, form, h1, h2, img, li, nav, ol, p,
                           section, span, strong, ul)
from flask import request, url_for
from flask_login import current_user

from config import COLLEGE_EMAIL_HINT, branch_label
from ui.components import (button_link, count_up, empty_state, field,
                           hidden_tag, icon, icon_tile, iso_block, nice_date,
                           photo_exists, readonly_box)
from ui.layout import page
from ui.stickmen import door


def _auth_card(wide=False):
    return div(cls="card auth-card wide" if wide else "card auth-card")


def _auth_head(title, *lines):
    with div(cls="auth-head"):
        # A stickman astronaut waving next to a space-station door
        with div(cls="sm-wrap sm-door"):
            door(150)
        h1(title)
        for line in lines:
            p(line)


def _steps(current):
    """Sign-up progress: 1 Email -> 2 Your details"""
    with ol(cls="steps", aria_label="Sign-up steps"):
        for number, name in [(1, "Email"), (2, "Your details")]:
            state = "current" if number == current else ("done" if number < current else "")
            item = li(cls=("step " + state).strip())
            if number == current:
                item["aria-current"] = "step"
            with item:
                span("✓" if state == "done" else str(number), cls="step-num")
                span(name)
            if number == 1:
                li(cls="step-line", aria_hidden="true")


# ---------------------------------------------------------------------------
# Sign up, step 1: college email
# ---------------------------------------------------------------------------
def register_email_page(form):
    doc, main = page("Sign up")
    with main:
        with section(cls="auth-wrap"):
            with _auth_card():
                _auth_head("Create your VLF account",
                           "Only college emails can join. We read your name and PRN from it.")
                _steps(1)
                with form_post():
                    hidden_tag(form)
                    field(form.email, required=True, autofocus=True,
                          hint=f"Use {COLLEGE_EMAIL_HINT} — e.g. rahul.12345678@vit.edu")
                    with button(type="submit", cls="btn btn-primary btn-block btn-lg"):
                        span("Continue")
                        icon("arrow-right", "arrow")
                p("Already have an account? ",
                  a("Log in", href=url_for("login", next=request.args.get("next")), cls="link"),
                  cls="center mt small")
    return doc.render()


# ---------------------------------------------------------------------------
# Sign up, step 2: name, mobile, branch, division
# ---------------------------------------------------------------------------
def register_details_page(form, email, name_from_email, prn):
    doc, main = page("Sign up – your details")
    with main:
        with section(cls="auth-wrap"):
            with _auth_card(wide=True):
                _auth_head("Almost there!",
                           "Your name, mobile, branch and division are shown to students "
                           "who need to contact you about an item.")
                _steps(2)
                # What the SERVER read from the email in step 1
                with div(cls="email-preview"):
                    icon("id-card")
                    span("Name: ", strong(name_from_email))
                    span("|", cls="sep")
                    span("PRN: ", strong(prn))
                    span("|", cls="sep")
                    span(email)
                    a("Change email", href=url_for("register", email=email,
                                                   next=request.args.get("next")), cls="link small")
                with form_post():
                    hidden_tag(form)
                    field(form.full_name, hint="Taken from your email. You can add your surname.")
                    field(form.phone, required=True)
                    with div(cls="form-row"):
                        field(form.branch)
                        field(form.division)
                    with div(cls="info-box"):
                        icon("key-round")
                        with div():
                            strong("Your first password is your PRN")
                            p("After you sign up, log in with your email and your PRN. "
                              "You'll then choose your own password.")
                    with button(type="submit", cls="btn btn-primary btn-block btn-lg"):
                        span("Create account")
                        icon("arrow-right", "arrow")
    return doc.render()


# ---------------------------------------------------------------------------
# Login + set password
# ---------------------------------------------------------------------------
def login_page(form):
    doc, main = page("Log in")
    with main:
        with section(cls="auth-wrap"):
            with _auth_card():
                _auth_head("Welcome back",
                           "Log in with your college email to upload items, report lost ones "
                           "and contact finders.")
                with form_post():
                    hidden_tag(form)
                    field(form.email, required=True, hint=f"Use {COLLEGE_EMAIL_HINT}")
                    field(form.password, required=True, hint="First time? Your password is your PRN.")
                    with button(type="submit", cls="btn btn-primary btn-block btn-lg"):
                        span("Log in")
                        icon("arrow-right", "arrow")
                p("New to VLF? ",
                  a("Create an account", href=url_for("register", next=request.args.get("next")),
                    cls="link"),
                  cls="center mt small")
    return doc.render()


def set_password_page(form):
    doc, main = page("Set your own password")
    with main:
        with section(cls="auth-wrap"):
            with _auth_card():
                _auth_head("Set your own password",
                           f"Hi {current_user.first_name}! Your PRN was only a starter password. "
                           "Choose your own one to start using VLF.")
                with form_post():
                    hidden_tag(form)
                    field(form.new_password, required=True, hint="At least 8 characters, and not your PRN.")
                    field(form.confirm_password, required=True)
                    with button(type="submit", cls="btn btn-primary btn-block btn-lg"):
                        icon("check")
                        span("Save my password")
                p(a("Log out", href=url_for("logout"), cls="link"), cls="center mt small")
    return doc.render()


def form_post(card=False):
    """A POST form (novalidate: the server shows friendly error messages)."""
    attrs = {"method": "post", "novalidate": "novalidate"}
    if card:
        attrs["cls"] = "card form-card"
    return form(**attrs)


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------
def profile_page(tab, stats, found_items, lost_reports):
    user = current_user
    doc, main = page("My Profile")
    with main:
        with section(cls="card profile-card"):
            div(user.initials, cls="avatar", aria_hidden="true")
            with div(cls="profile-info"):
                h1(user.full_name)
                p(f"PRN {user.prn} · {branch_label(user.branch)} · Division {user.division}")
                with ul(cls="profile-facts"):
                    for icon_name, text_ in [("mail", user.email), ("phone", f"+91 {user.phone}"),
                                             ("calendar-days", f"Joined {nice_date(user.created_at)}")]:
                        with li():
                            icon(icon_name)
                            span(text_)
            button_link(url_for("edit_profile"), "Edit Profile", "pencil", cls="btn btn-glass")

        # Stats (counted from the database every time, so they start at 0)
        with section(cls="stat-grid"):
            for tile, number, label_text, sub in [
                ("package", stats["found"], "Items Found", None),
                ("circle-check-big", stats["returned"], "Items Returned", None),
                ("search", stats["lost"], "Items Lost", f"{stats['recovered']} recovered"),
            ]:
                with div(cls="glass stat-card hover-lift reveal"):
                    iso_block(tile)
                    count_up(span(str(number), cls="stat-number"), number, "count-lg")
                    span(label_text, cls="stat-label")
                    if sub:
                        span(sub, cls="stat-sub")

        with p(cls="glass progress-line"):
            if stats["returned"] == 1:
                icon("party-popper", "ico-lavender")
                span("You've helped return ", strong("1 item"), " to its owner 🎉")
            elif stats["returned"] > 1:
                icon("party-popper", "ico-lavender")
                span("You've helped return ", strong(f"{stats['returned']} items"), " to their owners 🎉")
            elif stats["found"] > 0:
                icon("heart", "ico-lavender")
                span("Your found items are waiting for their owners. Thanks for being awesome!")
            else:
                icon("sparkles", "ico-lavender")
                span("Found something on campus? ",
                     a("Upload it", href=url_for("choose_category", mode="found"), cls="link"),
                     " and help a classmate")

        if stats["found"] == 0 and stats["lost"] == 0:
            # Brand-new account: nothing found or lost yet
            box = empty_state("You haven't found or lost anything yet")
            with box:
                p("When you do, everything you post will show up here.", cls="small")
                with div(cls="btn-row center-row"):
                    button_link(url_for("choose_category", mode="found"), "Upload a Found Item", "package-plus")
                    button_link(url_for("report_lost"), "Report a Lost Item", "megaphone", cls="btn btn-glass")
        else:
            with nav(cls="glass tabs", aria_label="My items"):
                with a(href=url_for("profile"), cls="tab" + (" active" if tab == "found" else "")):
                    icon("package")
                    span("My Found ")
                    span("Items ", cls="nav-long")
                    span(f"({stats['found']})")
                with a(href=url_for("profile", tab="lost"), cls="tab" + (" active" if tab == "lost" else "")):
                    icon("search")
                    span("My Lost ")
                    span("Reports ", cls="nav-long")
                    span(f"({stats['lost']})")
            if tab == "found":
                _my_found(found_items)
            else:
                _my_lost(lost_reports)
    return doc.render()


def _thumb(record, url):
    if photo_exists(record.image_filename):
        with a(href=url, cls="my-thumb"):
            img(src=url_for("static", filename="uploads/" + record.image_filename), alt="")
    else:
        with a(href=url, cls="my-thumb icon-tile", aria_hidden="true", tabindex="-1"):
            icon(record.category_info["icon"])


def _my_found(items):
    if not items:
        empty_state("You haven't uploaded any found items yet.",
                    button_link(url_for("choose_category", mode="found"), "Upload a Found Item"))
        return
    with ul(cls="my-list"):
        for item in items:
            url = url_for("item_detail", item_id=item.id)
            with li(cls="glass my-row" + (" is-returned" if item.is_returned else "")):
                _thumb(item, url)
                with div(cls="my-text"):
                    a(item.item_name, href=url, cls="my-title")
                    span(f"{item.location_found} · {nice_date(item.date_found)}", cls="small")
                    if item.is_returned:
                        span("Returned ✓", cls="badge badge-returned")
                    else:
                        span("Available", cls="badge badge-available")
                if not item.is_returned:
                    button_link(url_for("mark_returned", item_id=item.id, next=url_for("profile")),
                                "Mark as Returned", "circle-check", cls="btn btn-primary btn-sm")


def _my_lost(reports):
    if not reports:
        empty_state("You haven't reported any lost items. Hope it stays that way!",
                    button_link(url_for("report_lost"), "Report a Lost Item", cls="btn btn-glass"))
        return
    with ul(cls="my-list"):
        for report in reports:
            url = url_for("lost_detail", report_id=report.id)
            with li(cls="glass my-row" + (" is-returned" if report.is_recovered else "")):
                _thumb(report, url)
                with div(cls="my-text"):
                    a(report.item_name, href=url, cls="my-title")
                    span(f"{report.location_lost} · {nice_date(report.date_lost)}", cls="small")
                    if report.is_recovered:
                        span("Recovered ✓", cls="badge badge-returned")
                    else:
                        span("Still searching", cls="badge badge-lost")
                if not report.is_recovered:
                    button_link(url_for("mark_recovered", report_id=report.id,
                                        next=url_for("profile", tab="lost")),
                                "Mark as Recovered", "circle-check", cls="btn btn-primary btn-sm")


# ---------------------------------------------------------------------------
# Edit profile
# ---------------------------------------------------------------------------
def edit_profile_page(form):
    doc, main = page("Edit Profile")
    with main:
        with section(cls="page-head"):
            with a(href=url_for("profile"), cls="back-link"):
                icon("chevron-left")
                span("Back to profile")
            with div(cls="title-with-icon"):
                icon_tile("pencil", "sm")
                h1("Edit Profile")

        with form_post(card=True):
            hidden_tag(form)
            with h2(cls="form-section"):
                icon("lock")
                span("Fixed details")
            readonly_box([("Name", current_user.full_name), ("Email", current_user.email),
                          ("PRN", current_user.prn)])
            p("Email and PRN can't be changed.", cls="small")

            with h2(cls="form-section"):
                icon("phone")
                span("Contact & class")
            field(form.phone, required=True)
            with div(cls="form-row"):
                field(form.branch)
                field(form.division)

            with h2(cls="form-section"):
                icon("key-round")
                span("Change password ")
                span("(optional)", cls="small")
            with div(cls="form-row"):
                field(form.new_password)
                field(form.confirm_new_password)
            field(form.current_password)

            with button(type="submit", cls="btn btn-primary btn-block btn-lg"):
                icon("check")
                span("Save changes")
    return doc.render()
