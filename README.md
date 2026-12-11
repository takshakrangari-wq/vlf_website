# VLF – Vishwakarma Lost & Found

A mobile-friendly website for our college where students can **upload items
they have found**, **search for and report items they have lost**, and track
their activity on a **personal profile page**.

**Everything is Python.** There are no `.html`, `.css` or `.js` files and no
JavaScript at all:

- pages are built in Python with [dominate](https://github.com/Knio/dominate) (`ui/` folder)
- the stylesheet lives in `ui/styles.py` and is served at `/styles.css`
- icons are inline SVG drawn from Python (`ui/icons.py`)
- photos are checked and compressed with Pillow (`images.py`)
- tests use pytest (`tests/` folder)

Also: Flask, SQLite (Flask-SQLAlchemy), Flask-Login and Flask-WTF (forms + CSRF
protection), with a glassmorphism design over a photo background.

---

## 1. Setup (first time only)

You need **Python 3.11 or newer**. Open a terminal in the `vlf` folder:

```bash
# 1. Create a virtual environment
python -m venv venv

# 2. Activate it
#    Windows:
venv\Scripts\activate
#    macOS / Linux:
source venv/bin/activate

# 3. Install the packages
pip install -r requirements.txt

# (optional) the test tools as well
pip install -r requirements-dev.txt
```

## 2. The site starts empty

A fresh install has **no users, no items and no lost reports**, so the home page
shows "Items found: 0 | Items returned: 0". Just run the app (step 3).

### Demo data (only for presentations)

`seed.py` does nothing unless you ask it to:

```bash
python seed.py --demo           # add demo users, items and lost reports (only if empty)
python seed.py --reset          # DELETE all users, items, lost reports and photos
python seed.py --reset --demo   # wipe, then add the demo data
```

`--reset` asks you to type `RESET` first. `--demo` adds 3 users, 10 found items
(3 returned) and 4 lost reports (1 recovered). Demo users already have their own
password. `seed.py` **prints it** when it adds the data: it is random each time,
or set `VLF_DEMO_PASSWORD` (8+ characters, in the environment or `.env`) to choose
one. No password is written in the code:

| Email | Name |
|-------|------|
| priya.12210001@vit.edu | Priya Sharma |
| rohan.12210002@vit.edu | Rohan Deshmukh |
| sneha.12210003@vu.edu | Sneha Patil |

To show the first-login flow in a demo, sign up a new account instead.

## 3. Run the website

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser.
The database file `vlf.db` is created automatically the first time.

> **Mac users:** macOS uses port 5000 for AirPlay Receiver. If the page doesn't load,
> run `PORT=5001 python app.py` and open http://127.0.0.1:5001 instead.

> **Upgrading from an older version?** The database layout changed (new
> `must_change_password` column and login-attempt table). Delete the old `vlf.db`
> and start the app again; it creates fresh, empty tables.

### Open it on your phone (same Wi-Fi)

```bash
# macOS / Linux
HOST=0.0.0.0 FLASK_DEBUG=0 python app.py
# Windows (PowerShell)
$env:HOST="0.0.0.0"; $env:FLASK_DEBUG="0"; python app.py
```

Then open `http://<your-laptop-IP>:5000` on the phone.
(Debug mode is turned off here on purpose: never expose the Flask debugger to other devices.)

### Settings you can change with environment variables

| Variable | What it does | Default |
|----------|--------------|---------|
| `SECRET_KEY` | Signs login sessions and CSRF tokens. **Required in production** (64+ random characters, kept in `.env`). | a dev-only key (laptop only) |
| `VLF_ENV` | `production` = debug always off, HTTPS-only cookies, refuses to start without a real `SECRET_KEY`. `wsgi.py` sets this for you. | not set (development) |
| `DATABASE_URL` | Database location | `vlf.db` in the project folder |
| `HOST` / `PORT` | Where the server listens | `127.0.0.1` / `5000` |
| `FLASK_DEBUG` | `1` = debug mode, `0` = off (ignored in production) | `1` |

**Putting it online:** see [DEPLOY.md](DEPLOY.md) for step-by-step PythonAnywhere instructions.

---

## 4. Accounts: college emails only

- Only emails in the form **`name.prn@vit.edu`** or **`name.prn@vu.edu`** can sign
  up or log in (for example `rahul.12345678@vit.edu`). The allowed domains are
  `ALLOWED_EMAIL_DOMAINS` in `config.py`; Python builds the regex from that list
  (`^([a-z]+)\.(\d+)@(vit\.edu|vu\.edu)$`, case-insensitive) and saves emails in
  lowercase. Anything else gets: *"Please use your college email
  (name.prn@vit.edu or name.prn@vu.edu)"*.
- A **PRN can only have one account**, across all domains: if
  `rahul.12345678@vit.edu` exists, `rahul.12345678@vu.edu` is refused with
  *"An account with this PRN already exists"*.
- How many digits a PRN may have is set in `config.py` (`PRN_MIN_LENGTH`,
  `PRN_MAX_LENGTH`, currently 6–12). Change them to match the real PRN format.
- **Sign up has two steps** (no JavaScript needed):
  1. `/register`: the student types only their college email. The server checks
     it, reads the **name** (`rahul` → `Rahul`) and the **PRN** from it, and
     checks that neither the email nor the PRN already has an account.
  2. `/register/details`: shows "Name: Rahul | PRN: 12345678" and asks for full
     name (pre-filled, editable), mobile number, branch and division. A
     "Change email" link goes back to step 1.
- **First password = PRN** (stored hashed). On the **first login** the student must
  choose their own password (8+ characters, not the PRN) before they can use
  anything else. After that the PRN no longer works as a password.
- **Lockout:** 5 wrong passwords for one email within 15 minutes →
  *"Too many attempts, try again later"* (settings in `config.py`).

### Branches

The branch list lives in **one place**: `BRANCHES` in `config.py`, as
`(code, label)` pairs. The database stores only the code (e.g. `CE`); pages show
the full label (e.g. *Computer Engineering (CE)*). The server rejects any other
value with *"Please select a valid branch"*.

| Code | Label |
|------|-------|
| CE | Computer Engineering (CE) |
| CSE-AI | CSE (AI) |
| CSE-AIML | CSE (AIML) |
| CSE-DS | CSE (DS) |
| CSE-IOT | CSE (IoT) |
| AIDS | AI & DS |
| MECH | Mechanical Engineering |
| ENTC | E&TC |
| CIVIL | Civil Engineering |
| ICE | Instrumentation & Control Engineering (ICE) |

**Old data:** at startup, `migrate_old_branches()` in `app.py` converts old branch
names (`Computer` → `CE`, plus the clear matches in `OLD_BRANCH_MAP`). Old values
with no match (IT, Chemical, Other) become empty, and those students see a message
on their next login asking them to choose a branch in Edit Profile. It's safe to run
again and again: users who already have a valid code are left alone.

## 5. How it works

| Page | URL | Login? |
|------|-----|--------|
| Home | `/` | no |
| Sign up (step 1 email, step 2 details) | `/register`, `/register/details` | no |
| Log in / Log out | `/login`, `/logout` | no |
| Set your own password | `/set-password` | yes (forced on first login) |
| Choose category | `/choose/lost`, `/choose/found` | no |
| Find (Found Items + Lost Reports tabs) | `/browse`, `/browse?tab=lost` | no |
| Found item details | `/item/<id>` | contact details need login |
| Lost report details | `/lost/<id>` | contact details need login |
| Upload found item | `/upload` | **yes** |
| Report lost item | `/report-lost` | **yes** |
| My profile | `/profile` | **yes** |
| Edit profile | `/profile/edit` | **yes** |
| "Are you sure?" + mark returned | `/item/<id>/return` | **yes**, owner only |
| "Are you sure?" + mark recovered | `/lost/<id>/recover` | **yes**, owner only |
| Stylesheet (from `ui/styles.py`) | `/styles.css` | no |

- If you open a page that needs login, you're sent to the login page and then
  **back to the page you wanted**.
- **Finder details** on an upload come from the logged-in user's profile.
- **Mark as Returned / Mark as Recovered** buttons are shown only to the
  student who posted the item. They open an **"Are you sure?" page** (instead
  of a JavaScript pop-up) with a real POST form. The **server checks the owner
  too**: anyone else gets a *403 Not allowed* page, for the page and the POST.
- **Profile stats** (found, returned, lost, recovered) are counted from the
  database with queries every time, so they are always correct.
- **Passwords** are stored hashed (`werkzeug.security`), never as plain text.
- **Photos** (`images.py`, Pillow): only JPG / JPEG / PNG / WEBP, max 5 MB.
  The server checks the file really is an image (first bytes + Pillow), refuses
  huge "decompression bomb" images, turns it the right way up, shrinks it to at
  most 1600 px, removes the EXIF data (which can hold the GPS location) and
  saves it as a compressed JPEG with a random name in `static/uploads/`.
  A 4 MB phone photo usually ends up around 150–300 KB.

---

## 6. Project structure

```
vlf/
├── app.py            # app factory + all routes (start here!); top-level `app`
├── wsgi.py           # entry point for PythonAnywhere
├── models.py         # database tables: User, FoundItem, LostReport, LoginAttempt
├── forms.py          # sign-up (2 steps), login, edit-profile, found & lost forms
├── images.py         # Pillow: check, rotate, shrink and compress photos
├── config.py         # categories, branches, divisions, upload + login settings
├── seed.py           # demo data: --demo / --reset (does nothing by default)
├── ui/               # every page, built in Python with dominate
│   ├── styles.py         # the whole stylesheet + colours (served at /styles.css)
│   ├── icons.py          # inline SVG icons
│   ├── layout.py         # <head>, navbar, toasts, footer
│   ├── components.py     # form fields, cards, buttons, photo picker ...
│   └── pages/
│       ├── general.py    # home, categories, error pages, "Are you sure?"
│       ├── items.py      # browse, details, upload, report lost, thank-you
│       └── account.py    # sign up, login, set password, profile, edit profile
├── tests/            # pytest tests (run: pytest)
├── requirements.txt      # what the website needs
├── requirements-dev.txt  # + pytest
└── static/
    ├── uploads/          # uploaded photos go here
    └── img/
        ├── background.jpg    # the Lost & Found sign photo
        └── placeholder.svg   # site icon
```

### Adding a new category

Open `config.py` and add a line to `CATEGORIES`, for example:

```python
{"slug": "sports", "name": "Sports Gear", "icon": "package",
 "examples": "Bats, balls, rackets, shoes"},
```

It appears on the category page, in both forms and in the filters. The `icon`
must be a name from `ICONS` in `ui/icons.py`. To add a new icon, copy its shapes
from [lucide.dev](https://lucide.dev/icons) into that dictionary.

## 7. Design

- **Background:** `static/img/background.jpg` is drawn in a fixed layer
  (`body::before`) with a dark gradient on top (`body::after`), so text stays
  readable. The home page uses a lighter overlay so the yellow sign shows through.
  (We don't use `background-attachment: fixed` because it breaks on iPhones.)
- **Glass:** cards use `backdrop-filter: blur(16px) saturate(160%)` (10px on phones).
  Browsers without blur support get a solid dark panel instead (`@supports`).
  A light dark tint under each glass card keeps white text readable even when
  the bright yellow sign is behind it.
- **Icons:** inline SVG from `ui/icons.py` (shapes from [Lucide](https://lucide.dev),
  ISC licence). In page code write `icon("key-round")`. Category icons are set
  in `config.py`.
- **No JavaScript.** Things that used to need it are done another way:
  - **Toasts:** fade out by themselves after 6 s (CSS animation). The ✕ is a `<label>`
    for a hidden checkbox.
  - **"Are you sure?"** is its own page.
  - **Photo picker:** uses the browser's own file button, which shows the chosen file name.
  - **Sign-up preview:** replaced by the two-step sign-up.
  - **Browse filters:** applied with an "Apply filters" button.

### Colours

All defined once in `PALETTE` at the top of `ui/styles.py` (they become CSS
variables such as `--yellow`):

| Variable | Colour | Used for |
|----------|--------|----------|
| `--yellow` | `#FFD400` Signal Yellow | main buttons, active tabs, icons, logo, focus rings |
| `--yellow-deep` | `#E6B800` | button hover |
| `--charcoal` | `#1A1A1A` | text on yellow, dark glass |
| `--steel` | `#8A8F98` | muted icons, placeholders |
| `--powder` | `#B0E0E6` | "Available" badge |
| `--peach` | `#FFB38A` | "NEW" badge |
| `--lavender` | `#F8F6FF` | form inputs |
| `--green` | `#7BD389` | "Returned ✓" badge |

## 8. Motion effects (CSS only, in `ui/styles.py`)

No JavaScript and no libraries. Hover effects replace the old cursor effects,
and **CSS scroll-driven animations** (`animation-timeline`) replace the old
scroll script. Everything animates only `transform`/`translate`/`opacity`, so it
stays smooth on phones.

| Effect | How |
|--------|-----|
| Cards lift with a yellow glow, photos zoom slightly | `:hover` |
| A light sweeps across yellow buttons | `:hover` + gradient |
| Icon tiles lift and tilt | `:hover` |
| Logo letters settle in on the home page | `@keyframes` on load |
| Scroll progress bar (thin yellow line at the top) | `animation-timeline: scroll(root)` |
| Background photo moves slower than the page (parallax) | `scroll(root)` |
| Navbar gets more solid + logo shrinks after scrolling | `scroll(root)` + `animation-range` |
| Back-to-top button fades in | `scroll(root)` (it's a plain `#top` link) |
| Cards fade + slide in as they scroll into view | `animation-timeline: view()` |

Browsers without scroll-driven animations (older Safari/Firefox) simply show
everything without those animations. With **"reduce motion"** turned on,
all animations and transitions are switched off.

## 9. Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests in `tests/` cover:
- two-step sign-up (@vit.edu and @vu.edu), gmail and other emails rejected, one account per PRN
- login with the PRN, forced password change, 5-try lockout and its 15-minute expiry
- uploads with Pillow compression, fake images rejected
- search and filters, newest first
- owner-only mark returned / recovered (403 for others)
- profile counts from 0, edit profile with the new branches, branch migration, 404
- CSRF, production settings
- that the project has no `.html`, `.css` or `.js` files and no page contains JavaScript

Every test uses its own temporary database, so your `vlf.db` is never touched.
