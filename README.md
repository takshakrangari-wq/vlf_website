# VLF – Vishwakarma Lost & Found

A mobile-friendly website for our college where students can **upload items
they have found**, **search for and report items they have lost**, and track
their activity on a **personal profile page**.

Built with Python 3 + Flask, SQLite (Flask-SQLAlchemy), Flask-Login,
Jinja2 templates, Flask-WTF (forms + CSRF protection), one plain CSS file
(glassmorphism over a photo background) and Lucide icons.

---

## 1. Setup (first time only)

You need **Python 3.9 or newer**. Open a terminal in the `vlf` folder:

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
- **Sign up:** the student types their email. Python takes the **name** from it
  (`rahul` → `Rahul`, editable) and the **PRN** (read-only, no separate field).
  They also enter mobile number, branch and division. A live preview
  ("Name: Rahul | PRN: 12345678") shows while typing, but the server check is
  the one that counts.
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
| Sign up / Log in / Log out | `/register`, `/login`, `/logout` | no |
| Set your own password | `/set-password` | yes (forced on first login) |
| Choose category | `/choose/lost`, `/choose/found` | no |
| Find (Found Items + Lost Reports tabs) | `/browse`, `/browse?tab=lost` | no |
| Found item details | `/item/<id>` | contact details need login |
| Lost report details | `/lost/<id>` | contact details need login |
| Upload found item | `/upload` | **yes** |
| Report lost item | `/report-lost` | **yes** |
| My profile | `/profile` | **yes** |
| Edit profile | `/profile/edit` | **yes** |

- If you open a page that needs login, you're sent to the login page and then
  **back to the page you wanted**.
- **Finder details** on an upload come from the logged-in user's profile.
- **Mark as Returned / Mark as Recovered** buttons are shown only to the
  student who posted the item, and the **server checks this too**: anyone else
  gets a *403 Not allowed* page.
- **Profile stats** (found, returned, lost, recovered) are counted from the
  database with queries every time, so they are always correct.
- **Passwords** are stored hashed (`werkzeug.security`), never as plain text.
- **Photos:** only JPG / JPEG / PNG / WEBP, max 5 MB. The server checks the
  file really is an image and saves it in `static/uploads/` with a random
  (UUID) name.

---

## 6. Project structure

```
vlf/
├── app.py            # app factory + all routes (start here!)
├── models.py         # database tables: User, FoundItem, LostReport
├── forms.py          # sign-up, login, edit-profile, found & lost forms
├── config.py         # categories, branches, divisions, upload settings
├── seed.py           # demo data: --demo / --reset (does nothing by default)
├── requirements.txt
├── static/
│   ├── css/style.css     # all styling, colours are CSS variables at the top
│   ├── js/app.js         # icons, toasts, confirm modal
│   ├── js/motion.js      # cursor, tilt, parallax, scroll effects
│   ├── js/photo-preview.js
│   ├── uploads/          # uploaded photos go here
│   └── img/
│       ├── background.jpg    # the Lost & Found sign photo
│       └── placeholder.svg
└── templates/
    ├── base.html         # navbar, flash messages, footer
    ├── _macros.html      # icon, form field, confirm button, photo picker
    ├── _item_card.html   # one found-item card
    ├── _lost_card.html   # one lost-report card
    ├── index.html, login.html, register.html, categories.html
    ├── upload.html, upload_success.html, report_lost.html
    ├── browse.html, item_detail.html, lost_detail.html
    ├── profile.html, edit_profile.html, set_password.html
    └── 404.html          # also used for 403 and 500 errors
```

### Adding a new category

Open `config.py` and add a line to `CATEGORIES`, for example:

```python
{"slug": "sports", "name": "Sports Gear", "icon": "🏏",
 "examples": "Bats, balls, rackets, shoes"},
```

It appears on the category page, in both forms and in the filters.

## 7. Design

- **Background:** `static/img/background.jpg` is drawn in a fixed layer
  (`body::before`) with a dark gradient on top (`body::after`), so text stays
  readable. The home page uses a lighter overlay so the yellow sign shows through.
  (We don't use `background-attachment: fixed` because it breaks on iPhones.)
- **Glass:** cards use `backdrop-filter: blur(16px) saturate(160%)` (10px on phones).
  Browsers without blur support get a solid dark panel instead (`@supports`).
  A light dark tint under each glass card keeps white text readable even when
  the bright yellow sign is behind it.
- **Icons:** [Lucide](https://lucide.dev/icons) via CDN. Write `<i data-lucide="key-round"></i>`
  (or `{{ icon("key-round") }}` in templates) and `static/js/app.js` turns it into an SVG.
  Category icons are set in `config.py`.
- **JavaScript** (`static/js/app.js`): draws icons, closes the toasts, and shows
  the glass "Are you sure?" modal. The site still works without JavaScript.

### Colours

All defined once at the top of `static/css/style.css`:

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

## 8. Motion effects (`static/js/motion.js`)

Plain JavaScript + CSS, no libraries. Event listeners only store the mouse and
scroll position; one `requestAnimationFrame` loop moves things, using only
`transform` and `opacity` so it stays smooth.

| Effect | Desktop | Phone / tablet | "Reduce motion" on |
|--------|:-------:|:--------------:|:------------------:|
| Custom cursor (yellow dot + glass ring, grows on links, click ripple) | ✓ | – | – |
| 3D tilt + glass shine on cards | ✓ | – | – |
| Magnetic yellow buttons | ✓ | – | – |
| Background follows the mouse (max 15px) | ✓ | – | – |
| Background moves slower than the page on scroll | ✓ | ✓ | – |
| Reveal on scroll (staggered 80ms) | ✓ | ✓ | – |
| Count-up numbers | ✓ | ✓ | – (shows the final number) |
| Navbar gets more solid + smaller after 50px | ✓ | ✓ | – |
| Scroll progress bar + back-to-top button | ✓ | ✓ | ✓ (no animation) |

If the JavaScript doesn't load, nothing breaks: the normal cursor stays and
all content is visible (the "hidden until revealed" classes are added by JS).
