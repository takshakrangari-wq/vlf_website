"""
app.py - VLF (Vishwakarma Lost & Found) main application.

Run it with:   python app.py
Then open:     http://127.0.0.1:5000

Page map
  /                          Home
  /register                  Sign up, step 1: college email
  /register/details          Sign up, step 2: name, mobile, branch, division
  /login, /logout            Accounts
  /set-password              Choose your own password (forced on first login)
  /choose/lost|found         Pick a category
  /browse?tab=found|lost     Search found items / lost reports
  /upload                    Upload a found item          (login)
  /upload/success/<id>       Thank-you page               (login, owner)
  /report-lost               Report a lost item           (login)
  /item/<id>                 Found item details
  /item/<id>/return          "Are you sure?" page + POST: mark returned  (login, owner)
  /lost/<id>                 Lost report details
  /lost/<id>/recover         "Are you sure?" page + POST: mark recovered (login, owner)
  /profile                   My profile + stats + my lists (login)
  /profile/edit              Edit profile                  (login)
  /styles.css                The stylesheet (built by ui/styles.py)

Every page is built in Python (see the ui/ folder): there are no .html,
.css or .js files and no JavaScript.
"""
import os
from datetime import datetime, timedelta
from urllib.parse import quote

from flask import (Flask, Response, abort, current_app, flash, redirect,
                   request, session, url_for)
from flask_login import (LoginManager, current_user, login_required,
                         login_user, logout_user)
from flask_wtf.csrf import CSRFError, CSRFProtect
from sqlalchemy import or_

from wtforms.validators import ValidationError

from config import (BRANCH_CODES, ITEMS_PER_PAGE, LOGIN_LOCK_MINUTES,
                    LOGIN_MAX_ATTEMPTS, OLD_BRANCH_MAP, Config, get_category)
from forms import (EMAIL_ERROR, ConfirmForm, EditProfileForm, FoundItemForm,
                   LoginForm, LostReportForm, RegisterDetailsForm,
                   RegisterEmailForm, SetPasswordForm, parse_college_email)
from images import BadImage, save_compressed_image
from models import FoundItem, LoginAttempt, LostReport, User, db
from ui.pages import account, general, items
from ui.styles import STYLESHEET

csrf = CSRFProtect()
login_manager = LoginManager()
login_manager.login_view = "login"  # where @login_required sends people
login_manager.login_message = "Please log in to continue."
login_manager.login_message_category = "info"


@login_manager.user_loader
def load_user(user_id):
    """Flask-Login calls this on every request to find the logged-in user."""
    return db.session.get(User, int(user_id))


# ---------------------------------------------------------------------------
# Small helper functions
# ---------------------------------------------------------------------------
def save_photo(form):
    """Compress + save the form's photo with Pillow (see images.py).
    Returns the filename, None if there's no photo, or False if it failed
    (the error is then shown on the form)."""
    try:
        return save_compressed_image(form.photo.data, current_app.config["UPLOAD_FOLDER"])
    except BadImage as problem:
        form.photo.errors.append(str(problem))
        return False


def parse_date(text):
    """Turn '2026-12-04' into a date. Returns None if empty or invalid."""
    if not text:
        return None
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None


def is_safe_url(target):
    """Only allow redirects to pages on OUR site (stops 'open redirect' tricks)."""
    return bool(target) and target.startswith("/") and not target.startswith("//") \
        and "\\" not in target


def whatsapp_link(phone, message):
    return f"https://wa.me/91{phone}?text={quote(message)}"


def check_owner(record):
    """Stop users from changing someone else's item: 403 Forbidden."""
    if record.user_id != current_user.id:
        abort(403)


def back_to(default_url):
    """After a POST button, go back to the page it came from (if safe)."""
    target = request.form.get("next")
    return redirect(target if is_safe_url(target) else default_url)


def migrate_old_branches():
    """One-time fix for users saved with the OLD branch names.
    'Computer' -> 'CE' (and other clear matches, see OLD_BRANCH_MAP in config.py).
    Anything else (IT, Chemical, Other, ...) becomes empty, so the student is
    asked to pick a branch on their next login.
    Safe to run again: users who already have a valid code are not touched."""
    changed = 0
    for user in User.query.filter(User.branch.notin_(BRANCH_CODES)).all():
        new_code = OLD_BRANCH_MAP.get(user.branch, "")
        if user.branch != new_code:
            user.branch = new_code
            changed += 1
    if changed:
        db.session.commit()
        print(f" * Branch migration: updated {changed} user(s)")
    return changed


# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------
def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    # Never start a production server without a real secret key
    if app.config.get("PRODUCTION"):
        key = app.config.get("SECRET_KEY") or ""
        if len(key) < 32:
            raise RuntimeError(
                "SECRET_KEY is missing or too short. Put a long random key in "
                "the .env file next to app.py (see DEPLOY.md, step 4)."
            )
        app.config["DEBUG"] = False

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)

    # Create the database tables (vlf.db) the first time the app runs
    with app.app_context():
        db.create_all()
        migrate_old_branches()   # old branch names -> new codes (safe to repeat)

    # ----- The stylesheet, built in Python by ui/styles.py -----
    @app.route("/styles.css")
    def stylesheet():
        response = Response(STYLESHEET, mimetype="text/css")
        # The link has ?v=<hash of the CSS>, so browsers may keep it for a year
        if request.args.get("v"):
            response.cache_control.public = True
            response.cache_control.max_age = 31536000
        return response

    # =======================================================================
    # HOME
    # =======================================================================
    @app.route("/")
    def index():
        recent_items = (FoundItem.query.filter_by(status="available")
                        .order_by(FoundItem.created_at.desc()).limit(6).all())
        stats = {
            "found": FoundItem.query.count(),
            "returned": FoundItem.query.filter_by(status="returned").count(),
        }
        return general.home_page(recent_items, stats)

    # =======================================================================
    # ACCOUNTS
    # =======================================================================
    @app.before_request
    def force_password_change():
        """A student who still has their PRN as password can't use the site
        until they choose their own password."""
        allowed = {"set_password", "logout", "static", "stylesheet"}
        if (current_user.is_authenticated and current_user.must_change_password
                and request.endpoint not in allowed):
            return redirect(url_for("set_password", next=request.full_path
                                    if request.method == "GET" else None))

    def email_or_prn_taken(email, prn):
        """Error message if the email or PRN already has an account, else None.
        The PRN is unique across ALL college domains (vit.edu, vu.edu, ...)."""
        if User.query.filter_by(email=email).first():
            return "An account with this email already exists. Try logging in."
        if User.query.filter_by(prn=prn).first():
            return "An account with this PRN already exists"
        return None

    @app.route("/register", methods=["GET", "POST"])
    def register():
        """Sign up, step 1: the college email. The server reads the name and
        PRN from it and remembers the email (signed session cookie) for step 2."""
        if current_user.is_authenticated:
            return redirect(url_for("profile"))
        form = RegisterEmailForm()
        if request.method == "GET" and request.args.get("email"):
            form.email.data = request.args.get("email")   # "Change email" link
        if form.validate_on_submit():
            email, _name, prn = parse_college_email(form.email.data)
            problem = email_or_prn_taken(email, prn)
            if problem:
                form.email.errors.append(problem)
            else:
                session["signup_email"] = email
                return redirect(url_for("register_details", next=request.args.get("next")))
        if request.method == "POST":
            flash("Please check your email address.", "error")
        return account.register_email_page(form)

    @app.route("/register/details", methods=["GET", "POST"])
    def register_details():
        """Sign up, step 2: name, mobile, branch and division."""
        if current_user.is_authenticated:
            return redirect(url_for("profile"))
        try:
            email, name_from_email, prn = parse_college_email(session.get("signup_email"))
        except ValidationError:
            flash("Please start with your college email.", "info")
            return redirect(url_for("register"))

        form = RegisterDetailsForm()
        if request.method == "GET" and not form.full_name.data:
            form.full_name.data = name_from_email
        if form.validate_on_submit():
            # Check again: someone may have signed up with it in the meantime
            problem = email_or_prn_taken(email, prn)
            if problem:
                session.pop("signup_email", None)
                flash(problem, "error")
                return redirect(url_for("register"))
            user = User(full_name=form.full_name.data or name_from_email,
                        email=email, prn=prn, phone=form.phone.data,
                        branch=form.branch.data, division=form.division.data,
                        must_change_password=True)
            user.set_password(prn)  # first password = PRN (stored hashed)
            db.session.add(user)
            db.session.commit()
            session.pop("signup_email", None)
            flash(f"Account created, {user.first_name}! Log in with your email "
                  f"and your PRN as the password. You'll then choose your own password.",
                  "success")
            return redirect(url_for("login", email=email, next=request.args.get("next")))
        if request.method == "POST":
            flash("Some details need fixing — please check the highlighted fields.", "error")
        return account.register_details_page(form, email, name_from_email, prn)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for("profile"))
        form = LoginForm()
        if request.method == "GET" and request.args.get("email"):
            form.email.data = request.args.get("email")  # pre-fill after sign up

        if form.validate_on_submit():
            email = form.email.data.strip().lower()

            # 1. Too many wrong passwords for this email lately? Stop here.
            window_start = datetime.now() - timedelta(minutes=LOGIN_LOCK_MINUTES)
            recent_fails = LoginAttempt.query.filter(LoginAttempt.email == email,
                                                     LoginAttempt.attempted_at >= window_start).count()
            if recent_fails >= LOGIN_MAX_ATTEMPTS:
                flash("Too many attempts, try again later.", "error")
                return account.login_page(form), 429

            # 2. Only college emails can log in
            try:
                parse_college_email(email)
                user = User.query.filter_by(email=email).first()
            except ValidationError:
                user = None
                form.email.errors.append(EMAIL_ERROR)

            # 3. Check the password. Same message for "no such account" and
            #    "wrong password", so nobody can find out who is registered.
            if user and user.check_password(form.password.data):
                LoginAttempt.query.filter_by(email=email).delete()  # reset the counter
                db.session.commit()
                login_user(user)
                if not user.branch:
                    # Their old branch no longer exists (see migrate_old_branches)
                    flash("Our branch list has changed. Please choose your branch in Edit Profile.", "info")
                next_url = request.args.get("next")
                next_url = next_url if is_safe_url(next_url) else None
                if user.must_change_password:
                    flash(f"Welcome, {user.first_name}! First, please choose your own password.", "info")
                    return redirect(url_for("set_password", next=next_url))
                flash(f"Welcome back, {user.first_name}! 👋", "success")
                return redirect(next_url or url_for("index"))

            db.session.add(LoginAttempt(email=email))
            db.session.commit()
            if recent_fails + 1 >= LOGIN_MAX_ATTEMPTS:
                flash("Too many attempts, try again later.", "error")
            elif not form.email.errors:
                flash("Wrong email or password. Please try again.", "error")
        elif request.method == "POST":
            flash("Please enter your email and password.", "error")
        return account.login_page(form)

    @app.route("/set-password", methods=["GET", "POST"])
    @login_required
    def set_password():
        """Forced on first login: swap the PRN password for the student's own."""
        if not current_user.must_change_password:
            return redirect(url_for("edit_profile"))
        form = SetPasswordForm()
        if form.validate_on_submit():
            if form.new_password.data == current_user.prn:
                form.new_password.errors.append("Your new password can't be the same as your PRN.")
            else:
                current_user.set_password(form.new_password.data)
                current_user.must_change_password = False
                db.session.commit()
                flash("Password saved! You're all set. 🎉", "success")
                next_url = request.args.get("next")
                return redirect(next_url if is_safe_url(next_url) else url_for("index"))
        if request.method == "POST":
            flash("Please fix the highlighted fields.", "error")
        return account.set_password_page(form)

    @app.route("/logout")
    def logout():
        logout_user()
        flash("You have been logged out. See you soon!", "info")
        return redirect(url_for("index"))

    # =======================================================================
    # CATEGORY PICKER (both flows)
    # =======================================================================
    @app.route("/choose/<mode>")
    def choose_category(mode):
        if mode not in ("lost", "found"):
            abort(404)
        return general.categories_page(mode)

    # =======================================================================
    # FOUND FLOW
    # =======================================================================
    @app.route("/upload", methods=["GET", "POST"])
    @login_required
    def upload():
        form = FoundItemForm()
        if request.method == "GET" and get_category(request.args.get("category")):
            form.category.data = request.args.get("category")  # pre-select

        photo = None
        if form.validate_on_submit() and (photo := save_photo(form)) is not False:
            item = FoundItem(
                item_name=form.item_name.data,
                category=form.category.data,
                description=form.description.data,
                location_found=form.location_found.data,
                date_found=form.date_found.data,
                image_filename=photo,      # compressed by Pillow, or None
                user_id=current_user.id,  # finder = the logged-in user
            )
            db.session.add(item)
            db.session.commit()
            flash("Item uploaded successfully. Thank you for helping! 💙", "success")
            return redirect(url_for("upload_success", item_id=item.id))

        if request.method == "POST":
            flash("Some details need fixing — please check the highlighted fields.", "error")
        return items.upload_page(form, get_category(form.category.data))

    @app.route("/upload/success/<int:item_id>")
    @login_required
    def upload_success(item_id):
        item = db.get_or_404(FoundItem, item_id)
        check_owner(item)
        return items.upload_success_page(item)

    # =======================================================================
    # LOST REPORTS
    # =======================================================================
    @app.route("/report-lost", methods=["GET", "POST"])
    @login_required
    def report_lost():
        form = LostReportForm()
        if request.method == "GET" and get_category(request.args.get("category")):
            form.category.data = request.args.get("category")

        photo = None
        if form.validate_on_submit() and (photo := save_photo(form)) is not False:
            report = LostReport(
                item_name=form.item_name.data,
                category=form.category.data,
                description=form.description.data,
                location_lost=form.location_lost.data,
                date_lost=form.date_lost.data,
                image_filename=photo,
                user_id=current_user.id,
            )
            db.session.add(report)
            db.session.commit()
            flash("Your lost item has been reported. Finders can now contact you. 🤞", "success")
            return redirect(url_for("lost_detail", report_id=report.id))

        if request.method == "POST":
            flash("Some details need fixing — please check the highlighted fields.", "error")
        return items.report_lost_page(form)

    # =======================================================================
    # BROWSE / SEARCH  (tab=found -> found items, tab=lost -> lost reports)
    # =======================================================================
    @app.route("/browse")
    def browse():
        tab = "lost" if request.args.get("tab") == "lost" else "found"
        q = request.args.get("q", "").strip()[:100]
        category = get_category(request.args.get("category", ""))
        date_from = parse_date(request.args.get("date_from"))
        date_to = parse_date(request.args.get("date_to"))
        show_closed = request.args.get("show_returned") == "1"
        page = max(request.args.get("page", 1, type=int), 1)

        if date_from and date_to and date_from > date_to:
            date_from, date_to = date_to, date_from  # wrong way round? swap

        # The two tables use slightly different column names, so pick them here
        if tab == "lost":
            Model, location_col, date_col = LostReport, LostReport.location_lost, LostReport.date_lost
            open_status = "searching"
        else:
            Model, location_col, date_col = FoundItem, FoundItem.location_found, FoundItem.date_found
            open_status = "available"

        query = Model.query
        if category:
            query = query.filter(Model.category == category["slug"])
        if not show_closed:
            query = query.filter(Model.status == open_status)
        if q:
            pattern = f"%{q}%"  # ilike = case-insensitive LIKE
            query = query.filter(or_(Model.item_name.ilike(pattern),
                                     Model.description.ilike(pattern),
                                     location_col.ilike(pattern)))
        if date_from:
            query = query.filter(date_col >= date_from)
        if date_to:
            query = query.filter(date_col <= date_to)

        # NEWEST FIRST, always
        pagination = (query.order_by(Model.created_at.desc())
                      .paginate(page=page, per_page=ITEMS_PER_PAGE, error_out=False))

        # Current filters, so pagination links and tabs keep them
        filters = {
            "q": q,
            "category": category["slug"] if category else "",
            "date_from": date_from.isoformat() if date_from else "",
            "date_to": date_to.isoformat() if date_to else "",
            "show_returned": "1" if show_closed else "",
        }
        filters = {k: v for k, v in filters.items() if v}

        return items.browse_page(tab=tab, pagination=pagination, category=category,
                                 filters=filters, q=q, show_closed=show_closed,
                                 date_from=date_from, date_to=date_to)

    # =======================================================================
    # DETAIL PAGES + STATUS CHANGES
    # =======================================================================
    @app.route("/item/<int:item_id>")
    def item_detail(item_id):
        item = db.get_or_404(FoundItem, item_id)
        message = f"Hi, I think the {item.item_name} you found on VLF is mine."
        return items.item_detail_page(item, whatsapp_link(item.finder.phone, message))

    def safe_next(default_url):
        target = request.values.get("next")
        return target if is_safe_url(target) else default_url

    @app.route("/item/<int:item_id>/return", methods=["GET", "POST"])
    @login_required
    def mark_returned(item_id):
        """GET shows the "Are you sure?" page, POST marks the item returned."""
        item = db.get_or_404(FoundItem, item_id)
        check_owner(item)  # only the finder who uploaded it (others get 403)
        detail_url = url_for("item_detail", item_id=item.id)
        if request.method == "GET":
            if item.is_returned:
                flash("This item is already marked as returned.", "info")
                return redirect(detail_url)
            return general.confirm_page(
                title="Mark as returned",
                question=f"Mark “{item.item_name}” as returned?",
                detail="It will disappear from the search results. This can't be undone.",
                action_url=url_for("mark_returned", item_id=item.id),
                confirm_label="Yes, mark as returned",
                cancel_url=safe_next(detail_url), confirm_form=ConfirmForm(),
                next_url=safe_next(None))
        if not ConfirmForm().validate_on_submit():
            flash("Your form expired. Please try again.", "error")
        elif item.is_returned:
            flash("This item is already marked as returned.", "info")
        else:
            item.status = "returned"
            item.returned_at = datetime.now()
            db.session.commit()
            flash(f"🎉 “{item.item_name}” marked as returned. Thank you for helping!", "success")
        return back_to(url_for("item_detail", item_id=item.id))

    @app.route("/lost/<int:report_id>")
    def lost_detail(report_id):
        report = db.get_or_404(LostReport, report_id)
        message = f"Hi, I think I found the {report.item_name} you reported lost on VLF."
        return items.lost_detail_page(report, whatsapp_link(report.owner.phone, message))

    @app.route("/lost/<int:report_id>/recover", methods=["GET", "POST"])
    @login_required
    def mark_recovered(report_id):
        """GET shows the "Are you sure?" page, POST marks the report recovered."""
        report = db.get_or_404(LostReport, report_id)
        check_owner(report)  # only the student who lost it (others get 403)
        detail_url = url_for("lost_detail", report_id=report.id)
        if request.method == "GET":
            if report.is_recovered:
                flash("This report is already marked as recovered.", "info")
                return redirect(detail_url)
            return general.confirm_page(
                title="Mark as recovered",
                question=f"Mark “{report.item_name}” as recovered?",
                detail="Finders will see that you got it back. This can't be undone.",
                action_url=url_for("mark_recovered", report_id=report.id),
                confirm_label="Yes, mark as recovered",
                cancel_url=safe_next(detail_url), confirm_form=ConfirmForm(),
                next_url=safe_next(None))
        if not ConfirmForm().validate_on_submit():
            flash("Your form expired. Please try again.", "error")
        elif report.is_recovered:
            flash("This report is already marked as recovered.", "info")
        else:
            report.status = "recovered"
            report.recovered_at = datetime.now()
            db.session.commit()
            flash(f"🎉 Great news! “{report.item_name}” marked as recovered.", "success")
        return back_to(url_for("lost_detail", report_id=report.id))

    # =======================================================================
    # PROFILE
    # =======================================================================
    @app.route("/profile")
    @login_required
    def profile():
        tab = "lost" if request.args.get("tab") == "lost" else "found"
        uid = current_user.id

        # All counts come straight from the database, so they're always correct
        stats = {
            "found": FoundItem.query.filter_by(user_id=uid).count(),
            "returned": FoundItem.query.filter_by(user_id=uid, status="returned").count(),
            "lost": LostReport.query.filter_by(user_id=uid).count(),
            "recovered": LostReport.query.filter_by(user_id=uid, status="recovered").count(),
        }
        found_items = (FoundItem.query.filter_by(user_id=uid)
                       .order_by(FoundItem.created_at.desc()).all())
        lost_reports = (LostReport.query.filter_by(user_id=uid)
                        .order_by(LostReport.created_at.desc()).all())
        return account.profile_page(tab, stats, found_items, lost_reports)

    @app.route("/profile/edit", methods=["GET", "POST"])
    @login_required
    def edit_profile():
        form = EditProfileForm(obj=current_user)  # pre-fill with current values
        if form.validate_on_submit():
            changing_password = bool(form.new_password.data)
            if changing_password and not current_user.check_password(form.current_password.data or ""):
                form.current_password.errors.append("Your current password is not correct.")
            elif changing_password and form.new_password.data == current_user.prn:
                form.new_password.errors.append("Your new password can't be the same as your PRN.")
            else:
                current_user.phone = form.phone.data
                current_user.branch = form.branch.data
                current_user.division = form.division.data
                if changing_password:
                    current_user.set_password(form.new_password.data)
                db.session.commit()
                flash("Profile updated." + (" Your password was changed." if changing_password else ""),
                      "success")
                return redirect(url_for("profile"))
        if request.method == "POST":
            flash("Some details need fixing — please check the highlighted fields.", "error")
        return account.edit_profile_page(form)

    # =======================================================================
    # ERROR PAGES
    # =======================================================================
    @app.errorhandler(403)
    def forbidden(error):
        return general.error_page(403, "Not allowed",
                                  "Only the student who posted this can change it."), 403

    @app.errorhandler(404)
    def page_not_found(error):
        return general.error_page(404, "Page not found",
                                  "We looked everywhere — even under the library desks — "
                                  "but this page isn't here."), 404

    @app.errorhandler(413)
    def file_too_large(error):
        flash("That photo is too large. Please choose an image of 5 MB or less.", "error")
        return redirect(request.path if is_safe_url(request.path) else url_for("index"))

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        flash("Your form expired. Please try again.", "error")
        referrer = request.referrer or ""
        # Only go back to a page on our own site
        if referrer.startswith(request.host_url):
            return redirect(referrer)
        return redirect(url_for("index"))

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return general.error_page(500, "Something went wrong",
                                  "Sorry, that's our fault. Please try again in a moment."), 500

    return app


# Allow `flask --app app run` as well as `python app.py`
app = create_app()

if __name__ == "__main__":
    # By default the site is only reachable from this laptop.
    # To open it on your phone (same Wi-Fi), run with HOST=0.0.0.0 and
    # FLASK_DEBUG=0 (never expose the debugger to other devices) — see README.
    app.run(host=os.environ.get("HOST", "127.0.0.1"),
            port=int(os.environ.get("PORT", 5000)),
            # debug is never allowed in production, whatever FLASK_DEBUG says
            debug=(os.environ.get("FLASK_DEBUG", "1") == "1"
                   and not app.config["PRODUCTION"]))
