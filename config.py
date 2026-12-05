"""
config.py - All settings for VLF (Vishwakarma Lost & Found) live here.

Want to add a new category, branch or division? Just edit the lists below.
Nothing else in the code needs to change.
"""
import os
import re
import secrets

from dotenv import load_dotenv

# Folder that contains this file (the project root). Every file path below
# (vlf.db, static/uploads) is built from this, so the app works no matter
# which folder it is started from - including on PythonAnywhere.
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Read settings such as SECRET_KEY from the .env file in the project folder
# (if there is one). .env is never committed to git - see .gitignore.
# Real environment variables always win over .env.
load_dotenv(os.path.join(BASE_DIR, ".env"))

# ---------------------------------------------------------------------------
# Categories
# Each category has:
#   slug     -> short id used in URLs and saved in the database (never change
#               a slug once items use it!)
#   name     -> label shown to students
#   icon     -> Lucide icon name (browse all at https://lucide.dev/icons)
#   examples -> small hint text shown under the name
# ---------------------------------------------------------------------------
CATEGORIES = [
    {"slug": "electronics", "name": "Electronics", "icon": "smartphone",
     "examples": "Phones, earphones, chargers, laptops, calculators"},
    {"slug": "jewellery", "name": "Jewellery & Accessories", "icon": "gem",
     "examples": "Rings, chains, watches, bracelets"},
    {"slug": "wallets-bags", "name": "Wallets & Bags", "icon": "wallet",
     "examples": "Wallets, purses, backpacks, pouches"},
    {"slug": "id-documents", "name": "ID Cards & Documents", "icon": "id-card",
     "examples": "College ID, Aadhaar, licence, certificates"},
    {"slug": "books-stationery", "name": "Books & Stationery", "icon": "book-open",
     "examples": "Books, notebooks, journals, pens, drawing kits"},
    {"slug": "keys", "name": "Keys", "icon": "key-round",
     "examples": "Bike keys, room keys, locker keys"},
    {"slug": "clothing-bottles", "name": "Clothing & Bottles", "icon": "shirt",
     "examples": "Jackets, caps, umbrellas, water bottles, tiffins"},
    {"slug": "others", "name": "Others", "icon": "package",
     "examples": "Anything that doesn't fit above"},
]

# ---------------------------------------------------------------------------
# Branches: (code stored in the database, label shown on the website).
# This is the ONLY place branches are defined; every form and page uses it.
# ---------------------------------------------------------------------------
BRANCHES = [
    ("CE", "Computer Engineering (CE)"),
    ("CSE-AI", "CSE (AI)"),
    ("CSE-AIML", "CSE (AIML)"),
    ("CSE-DS", "CSE (DS)"),
    ("CSE-IOT", "CSE (IoT)"),
    ("AIDS", "AI & DS"),
    ("MECH", "Mechanical Engineering"),
    ("ENTC", "E&TC"),
    ("CIVIL", "Civil Engineering"),
    ("ICE", "Instrumentation & Control Engineering (ICE)"),
]
BRANCH_CODES = [code for code, _label in BRANCHES]

# Old branch values (from earlier versions of VLF) -> new codes.
# Used once at startup by migrate_old_branches() in app.py.
# Any old value NOT listed here (IT, Chemical, Other, ...) becomes empty,
# and the student is asked to pick their branch in Edit Profile.
OLD_BRANCH_MAP = {
    "Computer": "CE",
    "AI&DS": "AIDS",
    "E&TC": "ENTC",
    "Mechanical": "MECH",
    "Civil": "CIVIL",
    "Instrumentation": "ICE",
}


def branch_label(code):
    """'CE' -> 'Computer Engineering (CE)'. Empty/unknown -> 'Not set'."""
    for branch_code, label in BRANCHES:
        if branch_code == code:
            return label
    return "Not set"


DIVISIONS = ["A", "B", "C", "D", "E", "F", "Other"]

# ---------------------------------------------------------------------------
# Upload settings
# ---------------------------------------------------------------------------
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXTENSIONS = ["jpg", "jpeg", "png", "webp"]
MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB for the photo itself

# ---------------------------------------------------------------------------
# App behaviour
# ---------------------------------------------------------------------------
ITEMS_PER_PAGE = 12        # cards per page on the browse page
NEW_BADGE_HOURS = 48       # items newer than this get a "NEW" badge
# ---------------------------------------------------------------------------
# Accounts & login
# ---------------------------------------------------------------------------
# Only college emails like  rahul.12345678@vit.edu  or  rahul.12345678@vu.edu
# can sign up. Add another domain here and everything else follows.
ALLOWED_EMAIL_DOMAINS = ["vit.edu", "vu.edu"]

# The regex is BUILT from the list above. re.escape turns "vit.edu" into
# "vit\.edu" so the dot means a real dot, not "any character".
#   -> ^([a-z]+)\.(\d+)@(vit\.edu|vu\.edu)$
# Group 1 = name, group 2 = PRN, group 3 = domain. Checked case-insensitively.
COLLEGE_EMAIL_REGEX = (r"^([a-z]+)\.(\d+)@("
                       + "|".join(re.escape(d) for d in ALLOWED_EMAIL_DOMAINS)
                       + r")$")
# "name.prn@vit.edu or name.prn@vu.edu" (for hints and error messages)
COLLEGE_EMAIL_HINT = " or ".join("name.prn@" + d for d in ALLOWED_EMAIL_DOMAINS)

# How many digits a PRN may have. Change these to match the college's real
# PRN format (e.g. both 8 if every PRN is exactly 8 digits).
PRN_MIN_LENGTH = 6
PRN_MAX_LENGTH = 12

MIN_PASSWORD_LENGTH = 8      # for the student's OWN password (set on first login)

# Login lockout: this many wrong passwords for one email ...
LOGIN_MAX_ATTEMPTS = 5
# ... within this many minutes blocks further tries for that email
LOGIN_LOCK_MINUTES = 15


class Config:
    """Settings that Flask and its extensions read."""

    # Production = running on a real server (wsgi.py sets VLF_ENV=production).
    # Debug mode is always off there, and SECRET_KEY MUST come from the
    # environment (the .env file on the server) - see DEPLOY.md.
    PRODUCTION = os.environ.get("VLF_ENV") == "production"
    DEBUG = False

    # SECRET_KEY always comes from the environment (or .env) - it is never
    # written in the code. In production there is no fallback:
    # create_app() refuses to start without it. On your own laptop, if none
    # is set, a random key is made each time the app starts (you just get
    # logged out after a restart; put SECRET_KEY in .env to avoid that).
    SECRET_KEY = os.environ.get("SECRET_KEY") or (
        None if PRODUCTION else secrets.token_hex(32)
    )

    # In production, only send the login cookie over HTTPS and hide it from JS
    SESSION_COOKIE_SECURE = PRODUCTION
    REMEMBER_COOKIE_SECURE = PRODUCTION
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "vlf.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Hard limit on the whole request (photo + form text). A little bigger
    # than MAX_IMAGE_SIZE so the form can show a friendly "photo too big"
    # message for files just over 5 MB.
    MAX_CONTENT_LENGTH = MAX_IMAGE_SIZE + 1024 * 1024

    UPLOAD_FOLDER = UPLOAD_FOLDER


def get_category(slug):
    """Return the category dict for a slug, or None if it doesn't exist."""
    for category in CATEGORIES:
        if category["slug"] == slug:
            return category
    return None
