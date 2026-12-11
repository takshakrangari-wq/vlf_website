"""
forms.py - Web forms (Flask-WTF).

Every rule here is checked on the SERVER, so it works even if someone
bypasses the browser. Flask-WTF also adds a hidden CSRF token to every form.
"""
import re
from datetime import date

from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField, FileSize
from wtforms import (DateField, PasswordField, SelectField, StringField,
                     SubmitField, TextAreaField)
from wtforms.validators import (DataRequired, EqualTo, Length, Optional,
                                ValidationError)

from images import BadImage, check_image
from config import (ALLOWED_EMAIL_DOMAINS, ALLOWED_EXTENSIONS, BRANCH_CODES,
                    BRANCHES, CATEGORIES,
                    COLLEGE_EMAIL_HINT, COLLEGE_EMAIL_REGEX, DIVISIONS,
                    MAX_IMAGE_SIZE, MIN_PASSWORD_LENGTH, PRN_MAX_LENGTH,
                    PRN_MIN_LENGTH)

CATEGORY_CHOICES = [(c["slug"], c["name"]) for c in CATEGORIES]
# First option is an empty "please choose" prompt; the server rejects it.
BRANCH_CHOICES = [("", "Select your branch")] + BRANCHES  # (code, label) pairs
EMAIL_PLACEHOLDER = "name.prn@" + ALLOWED_EMAIL_DOMAINS[0]
DIVISION_CHOICES = [(d, d) for d in DIVISIONS]


# ---------------------------------------------------------------------------
# Small helper functions used by several forms
# ---------------------------------------------------------------------------
def looks_like_image(file_storage):
    """True if the uploaded file really is a JPG, PNG or WEBP.
    We read the first bytes ("magic bytes"), so a text file renamed to
    photo.jpg is rejected."""
    header = file_storage.stream.read(12)
    file_storage.stream.seek(0)  # rewind so the file can still be saved
    is_jpeg = header.startswith(b"\xff\xd8\xff")
    is_png = header.startswith(b"\x89PNG\r\n\x1a\n")
    is_webp = header[:4] == b"RIFF" and header[8:12] == b"WEBP"
    return is_jpeg or is_png or is_webp


def clean_phone(raw):
    """Turn '+91 98765-43210' into '9876543210' (just the 10 digits)."""
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits


def validate_indian_mobile(form, field):
    """Indian mobile numbers: 10 digits starting with 6, 7, 8 or 9."""
    digits = clean_phone(field.data)
    if not re.fullmatch(r"[6-9]\d{9}", digits):
        raise ValidationError("Enter a valid 10-digit Indian mobile number (starting with 6–9).")
    field.data = digits  # keep the cleaned version


def strip_text(form, field):
    """Remove spaces at the start/end and reject text that is only spaces."""
    field.data = (field.data or "").strip()
    if not field.data:
        raise ValidationError("This field is required.")


# ---------------------------------------------------------------------------
# College email rules (name.prn@vit.edu or name.prn@vu.edu)
# ---------------------------------------------------------------------------
EMAIL_ERROR = f"Please use your college email ({COLLEGE_EMAIL_HINT})"


def parse_college_email(email):
    """Check a college email and pull out the name and PRN.

    'Rahul.12345678@VIT.edu' -> ('rahul.12345678@vit.edu', 'Rahul', '12345678')
    'amit.87654321@vu.edu'   -> ('amit.87654321@vu.edu', 'Amit', '87654321')

    Returns (clean_email, display_name, prn), or raises ValidationError
    with a friendly message if the email isn't allowed.
    """
    clean = (email or "").strip().lower()
    match = re.fullmatch(COLLEGE_EMAIL_REGEX, clean, flags=re.IGNORECASE)
    if not match:
        raise ValidationError(EMAIL_ERROR)
    name_part, prn = match.group(1), match.group(2)
    if not (PRN_MIN_LENGTH <= len(prn) <= PRN_MAX_LENGTH):
        if PRN_MIN_LENGTH == PRN_MAX_LENGTH:
            rule = f"{PRN_MIN_LENGTH} digits"
        else:
            rule = f"{PRN_MIN_LENGTH}–{PRN_MAX_LENGTH} digits"
        raise ValidationError(f"{EMAIL_ERROR}. The PRN part should be {rule}.")
    return clean, name_part.capitalize(), prn


def college_email(form, field):
    """WTForms validator: only college emails (see config.py), saved in lowercase."""
    clean, _name, _prn = parse_college_email(field.data)
    field.data = clean


def valid_branch(form, field):
    """Only the branch codes from config.py are allowed (stops fake values
    sent straight to the server, and the empty "Select your branch" option)."""
    if field.data not in BRANCH_CODES:
        raise ValidationError("Please select a valid branch")


# ---------------------------------------------------------------------------
# Account forms
# ---------------------------------------------------------------------------
class RegisterEmailForm(FlaskForm):
    """Sign up, step 1: only the college email. The server reads the name
    and PRN from it (there is no PRN or password field: the first password
    IS the PRN, changed on first login)."""
    email = StringField(
        "College email",
        validators=[DataRequired("Please enter your college email."), college_email],
        render_kw={"placeholder": EMAIL_PLACEHOLDER, "type": "email", "autocomplete": "email",
                   "autocapitalize": "none", "spellcheck": "false"},
    )
    submit = SubmitField("Continue")


class RegisterDetailsForm(FlaskForm):
    """Sign up, step 2: the details other students see."""
    full_name = StringField(
        "Full name",
        validators=[Optional(), Length(min=2, max=100, message="Name should be 2–100 characters.")],
        render_kw={"placeholder": "Taken from your email — add your surname", "autocomplete": "name"},
    )
    phone = StringField(
        "Mobile number",
        validators=[DataRequired("Please enter your mobile number."), validate_indian_mobile],
        render_kw={"placeholder": "10-digit mobile number", "type": "tel", "autocomplete": "tel"},
    )
    # validate_choice=False: we check it ourselves with a friendlier message
    branch = SelectField("Branch", choices=BRANCH_CHOICES, validate_choice=False,
                         validators=[valid_branch])
    division = SelectField("Division", choices=DIVISION_CHOICES)
    submit = SubmitField("Create account")

    def validate_full_name(self, field):
        field.data = (field.data or "").strip()


class LoginForm(FlaskForm):
    email = StringField(
        "College email",
        validators=[DataRequired("Please enter your college email.")],
        render_kw={"placeholder": EMAIL_PLACEHOLDER, "type": "email", "autocomplete": "username",
                   "autocapitalize": "none", "spellcheck": "false"},
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired("Please enter your password.")],
        render_kw={"autocomplete": "current-password"},
    )
    submit = SubmitField("Log in")


def new_password_field(label):
    return PasswordField(
        label,
        validators=[Length(min=MIN_PASSWORD_LENGTH,
                           message=f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")],
        render_kw={"autocomplete": "new-password"},
    )


class SetPasswordForm(FlaskForm):
    """First login: replace the PRN password with the student's own one.
    (The 'not the same as your PRN' rule is checked in app.py, because the
    form doesn't know who is logged in.)"""
    new_password = new_password_field("New password")
    confirm_password = PasswordField(
        "Confirm new password",
        validators=[DataRequired("Please type your new password again."),
                    EqualTo("new_password", message="The two passwords don't match.")],
        render_kw={"autocomplete": "new-password"},
    )
    submit = SubmitField("Save my password")

    def validate_new_password(self, field):
        if not field.data:
            raise ValidationError("Please choose a new password.")


class EditProfileForm(FlaskForm):
    """Email and PRN can't be changed, so they're not in this form."""
    phone = StringField(
        "Mobile number",
        validators=[DataRequired("Please enter your mobile number."), validate_indian_mobile],
        render_kw={"type": "tel", "autocomplete": "tel"},
    )
    # validate_choice=False: we check it ourselves with a friendlier message
    branch = SelectField("Branch", choices=BRANCH_CHOICES, validate_choice=False,
                         validators=[valid_branch])
    division = SelectField("Division", choices=DIVISION_CHOICES)

    # Changing the password is optional: leave these empty to keep the old one
    new_password = PasswordField(
        "New password",
        validators=[Optional(),
                    Length(min=MIN_PASSWORD_LENGTH,
                           message=f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")],
        render_kw={"autocomplete": "new-password", "placeholder": "Leave empty to keep current"},
    )
    confirm_new_password = PasswordField(
        "Confirm new password",
        validators=[EqualTo("new_password", message="The two passwords don't match.")],
        render_kw={"autocomplete": "new-password"},
    )
    current_password = PasswordField(
        "Current password (needed only to change your password)",
        render_kw={"autocomplete": "current-password"},
    )
    submit = SubmitField("Save changes")


# ---------------------------------------------------------------------------
# Item forms (found + lost share most fields)
# ---------------------------------------------------------------------------
class BaseItemForm(FlaskForm):
    item_name = StringField(
        "Item name",
        validators=[DataRequired("Please enter the item name."), strip_text,
                    Length(max=100, message="Keep the name under 100 characters.")],
        render_kw={"placeholder": "e.g. Black boAt earphones"},
    )
    category = SelectField("Category", choices=CATEGORY_CHOICES,
                           validators=[DataRequired("Please choose a category.")])
    description = TextAreaField(
        "Description",
        validators=[DataRequired("Please describe the item."), strip_text,
                    Length(min=5, max=500, message="Description should be 5–500 characters.")],
        render_kw={"placeholder": "Colour, brand, stickers, scratches, anything that helps recognise it",
                   "rows": 4},
    )
    photo = FileField(
        "Photo (optional, but really helps!)",
        validators=[
            FileAllowed(ALLOWED_EXTENSIONS, "Only JPG, JPEG, PNG or WEBP images are allowed."),
            FileSize(max_size=MAX_IMAGE_SIZE, message="The photo must be 5 MB or smaller."),
        ],
    )

    def validate_photo(self, field):
        """Two checks: the first bytes ("magic bytes") must be JPG/PNG/WEBP,
        and Pillow must be able to open it as a real, not-too-big image."""
        file = field.data
        if not (file and getattr(file, "filename", "")):
            return
        if not looks_like_image(file):
            raise ValidationError("That file doesn't look like a real image. Please choose a photo.")
        try:
            check_image(file)
        except BadImage as problem:
            raise ValidationError(str(problem))


def not_in_future(form, field):
    if field.data and field.data > date.today():
        raise ValidationError("The date can't be in the future.")


class FoundItemForm(BaseItemForm):
    """Finder details are NOT in this form: they come from the logged-in user."""
    location_found = StringField(
        "Where was it found?",
        validators=[DataRequired("Please tell us where you found it."), strip_text,
                    Length(max=150, message="Keep the location under 150 characters.")],
        render_kw={"placeholder": "e.g. Library 2nd floor"},
    )
    date_found = DateField("Date found", default=date.today,
                           validators=[DataRequired("Please enter a valid date."), not_in_future])
    submit = SubmitField("Upload Found Item")


class LostReportForm(BaseItemForm):
    location_lost = StringField(
        "Where did you probably lose it?",
        validators=[DataRequired("Please tell us where you might have lost it."), strip_text,
                    Length(max=150, message="Keep the location under 150 characters.")],
        render_kw={"placeholder": "e.g. Between the canteen and B-block"},
    )
    date_lost = DateField("Date lost", default=date.today,
                          validators=[DataRequired("Please enter a valid date."), not_in_future])
    submit = SubmitField("Report Lost Item")


class ConfirmForm(FlaskForm):
    """An empty form: used for 'Mark as Returned / Recovered' buttons so they
    still get CSRF protection."""
    submit = SubmitField("Confirm")
