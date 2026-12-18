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

**Style: Swiss Motion Graphics** (main look) with a **Tilt-Shift Miniature**
hero. The design follows the ideas in two style guides from
[Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar) by Lemomo
(LemoLab), adapted for a website.

- **Swiss rules we use:**
  - **One signal colour:** Signal Yellow (`#FFD400`) is the only colour. Everything else is ink, paper and greys, so the yellow thing is always what to look at.
  - **One typeface:** Archivo (OFL), flush-left, with tight letter-spacing.
  - **Layout:** a giant "VLF" numeral-style logo. Section heads have a small yellow index (`01`, `02`) and a 1px rule above.
  - **Shapes:** near-square corners, no glows.
  - **Motion:** one easing curve, `cubic-bezier(.7, 0, .2, 1)`, with no bounce. Headings rise out of a clip box word by word, and yellow buttons get an ink "wipe" on hover.
- **Tilt-shift rules we use:** the home page's top section is sharp in a
  middle band and blurred, slightly more saturated, at the top and bottom
  edges. That makes the photo look like a miniature model.
- **What we changed on purpose:** Swiss design is flat paper with no
  gradients, shadows or blur. We **kept the photo background and the glass
  cards** because the tilt-shift blur needs the photo, and the glass is part of
  VLF's look. The cleaner choice was to make the glass flatter instead: darker
  tint, hairline borders and no glow. The yellow logo keeps a soft dark shadow
  so it stays readable over the yellow sign.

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
| `--yellow` | `#FFD400` Signal Yellow | **the one signal colour:** main buttons, active tabs, icons, logo, "NEW" badge |
| `--yellow-deep` | `#E6B800` | button hover |
| `--charcoal` | `#1A1A1A` | text on yellow, dark glass |
| `--ink` | `#111111` | the hover "wipe" bar, text on paper |
| `--paper` | `#F2F0EA` | form inputs, "Available" badge |
| `--grey` | `#C9C8C3` | "Returned ✓" badge, finished sign-up step |
| `--steel` | `#8A8F98` | muted icons, placeholders |

## 8. Motion and 3D effects (CSS only, in `ui/styles.py`)

No JavaScript and no libraries. The new effects are written as **Python dicts**
(`SWISS`, `EFFECTS_STATIC`, `EFFECTS_MOTION`, `PHONE`, `REDUCED_MOTION`) and
turned into CSS by `css()`. They use **CSS scroll-driven animations**
(`animation-timeline: view()` / `scroll()`) and only animate `transform`,
`opacity` and `filter`.

| Effect | Where | How |
|--------|-------|-----|
| **3D card entrance:** cards start tilted back (`perspective(900px) rotateX(25deg) translateZ(-80px)`, invisible) and flatten | item cards, category tiles, stat cards, home options | `view()`, flat once the card is fully on screen |
| **Depth exit:** cards move back, blur slightly and fade as they leave the top | same | `view()` exit range |
| **Hero zoom:** the giant VLF goes from 1.15 to 1; the photo moves slower than the page | home | `scroll(root)` |
| **Stacking cards:** the 4 "How VLF works" steps stick and stack in 3D | home (tablet and up) | `position: sticky` + a named `view-timeline` |
| **Isometric stats:** the counters sit on small 3D blocks | profile | CSS 3D transforms |
| **Progressive edge blur:** glass strips at the top (under the navbar) and bottom of the screen | every page | `backdrop-filter` + `mask-image`, only while scrolling |
| **Tilt-shift hero:** sharp middle band, blurred top and bottom edges | home | layered `backdrop-filter` + masks |
| **Carousel with soft edges:** "Recently Found" scroll-snaps; left and right edges fade; cards swing in | home | `scroll-snap` + `mask-image` + `view(inline)` |
| **Page transitions:** the card's photo and title morph into the item page | browse → item | `@view-transition` + `view-transition-name` |
| **Text reveal:** headings slide up word by word | section and page headings | `view()` per word |
| **Count-up:** numbers roll up like an odometer | home stats, profile | digit columns moved with `transform` |
| **Scroll progress bar** | every page | `scroll(root)` |

**Rules:**
- **Browser support:** every scroll effect is inside `@supports (animation-timeline: view())`. Browsers without it show the normal page, with nothing hidden. The real numbers stay in the page under the count-up.
- **Reduce motion:** with "reduce motion" turned on, all animations, transitions, page transitions and edge blur are switched off.
- **Phones (≤ 600px):** smaller 3D angles, blur no stronger than 8px, and the "How VLF works" steps are a normal list.
- **Readability:** text is never blurred at rest. The edge blur only appears while scrolling, and the bottom strip fades out at the end of the page.
- **Page transitions** need Chrome/Edge 126+ or Safari 18.2+. Other browsers just change page normally.

### Credits

Design inspired by Lemo-Opuscar by Lemomo (LemoLab),
<https://github.com/lemomo-ai/lemo-opuscar>. We used the ideas in its
"Swiss Motion Graphics" and "Tilt-Shift Miniature" style guides (licensed
[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)). We adapted
them from video to a website and changed them as described in section 7. No
text, code or images from Lemo-Opuscar are included in VLF.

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
- that the effects are inside `@supports` and turned off by "reduce motion", the view-transition rule and names, the 3D and phone rules, and the new home page sections

Every test uses its own temporary database, so your `vlf.db` is never touched.
