"""
ui/styles.py - The whole look of VLF, written in Python.

app.py serves STYLESHEET at /styles.css (there are no .css files).

  * PALETTE / TOKENS  -> colours and sizes. Change a colour here only.
  * The CSS blocks below are plain strings, one per part of the site.
  * MOTION is CSS-only: hover effects plus scroll-driven animations
    (animation-timeline). Browsers that don't support those simply show
    everything without animating, and "reduce motion" turns them off.

Mobile-first: phones are styled first, then @media (min-width: ...) blocks
add changes for bigger screens.
"""
import hashlib

# ---------------------------------------------------------------------------
# 1. Colours & design tokens
# ---------------------------------------------------------------------------
PALETTE = {
    # Taken from the background photo (the airport sign)
    "yellow": "#FFD400",        # Signal Yellow: buttons, active tabs, icons, logo
    "yellow-deep": "#E6B800",   # Deep Yellow: button hover / pressed
    "charcoal": "#1A1A1A",      # text on yellow, dark glass tint
    "steel": "#8A8F98",         # muted text, borders, placeholders
    # Status accents (the original VLF colours)
    "powder": "#B0E0E6",        # "Available"
    "peach": "#FFB38A",         # "NEW"
    "lavender": "#F8F6FF",      # form inputs
    "green": "#7BD389",         # "Returned ✓"
    "error": "#FF8A80",
    "whatsapp": "#25D366",
}

TOKENS = {
    # Glass
    "glass-white": "rgba(255, 255, 255, 0.14)",
    "glass-border": "rgba(255, 255, 255, 0.28)",
    # A dark layer UNDER the white glass keeps white text readable even when
    # the bright yellow sign is behind a card (measured: body text > 4.5:1).
    "glass-tint": "rgba(20, 20, 22, 0.45)",
    "glass-fallback": "rgba(30, 30, 32, 0.85)",   # when blur isn't supported
    "blur": "16px",
    # Text on glass
    "text": "#FFFFFF",
    "text-body": "rgba(255, 255, 255, 0.78)",
    # Shapes & effects
    "radius": "20px",
    "radius-sm": "14px",
    "shadow": "0 8px 32px rgba(0, 0, 0, 0.35)",
    "glow": "0 0 24px rgba(255, 212, 0, 0.35)",
    "ease": "0.25s ease",
    "font": '"Poppins", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
}

BACKGROUND_URL = "/static/img/background.jpg"


def _root_block():
    variables = {**PALETTE, **TOKENS}
    lines = [f"  --{name}: {value};" for name, value in variables.items()]
    return ":root {\n" + "\n".join(lines) + "\n}\n"


# ---------------------------------------------------------------------------
# 2. Basics + the photo background
# ---------------------------------------------------------------------------
BASE = """
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; scroll-behavior: smooth; }
body {
  margin: 0; min-height: 100vh; display: flex; flex-direction: column;
  font-family: var(--font); font-size: 16px; line-height: 1.55;
  color: var(--text-body);
  background: var(--charcoal);   /* shows while the photo loads */
  position: relative;
}
/* The photo sits in a FIXED layer behind everything
   (background-attachment: fixed doesn't work on iPhones, this does). */
body::before, body::after {
  content: ""; position: fixed; inset: 0; pointer-events: none;
}
body::before {
  z-index: -2;
  background: url("__BACKGROUND__") center / cover no-repeat;
}
/* Dark gradient on top of the photo so text is always readable */
body::after { z-index: -1; background: linear-gradient(rgba(18, 18, 20, 0.55), rgba(18, 18, 20, 0.70)); }
/* Home page: lighter at the top so the yellow sign shows through */
body.home::after {
  background: linear-gradient(rgba(18, 18, 20, 0.35) 0%, rgba(18, 18, 20, 0.45) 55%, rgba(18, 18, 20, 0.70) 100%);
}

h1, h2, h3 { color: var(--text); line-height: 1.25; margin: 0 0 .5rem; font-weight: 700; }
h1 { font-size: 1.65rem; }
h2 { font-size: 1.25rem; }
p { margin: 0 0 .75rem; }
a { color: inherit; }
img { max-width: 100%; display: block; }
strong { color: var(--text); }

.container { width: 100%; max-width: 1140px; margin: 0 auto; padding: 0 16px; }
.main { flex: 1; padding-top: 22px; padding-bottom: 56px; }
.muted { color: var(--text-body); opacity: .85; }
.small { font-size: .875rem; }
.center { text-align: center; }
.mt { margin-top: 1.5rem; }
.mt-sm { margin-top: .75rem; }
.link { color: var(--yellow); font-weight: 600; text-decoration: none; }
.link:hover { text-decoration: underline; }
.visually-hidden {
  position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
  overflow: hidden; clip: rect(0 0 0 0); border: 0;
}
:focus-visible { outline: 3px solid var(--yellow); outline-offset: 2px; }
.skip-link { position: absolute; left: 12px; top: -60px; z-index: 100; }
.skip-link:focus { top: 12px; }

/* Inline SVG icons from ui/icons.py: same size as the text next to them */
.icon { width: 1.15em; height: 1.15em; vertical-align: -0.2em; flex-shrink: 0; }
.ico-yellow { color: var(--yellow); }
"""

# ---------------------------------------------------------------------------
# 3. The glass recipe
# ---------------------------------------------------------------------------
GLASS = """
.glass, .card {
  background: linear-gradient(var(--glass-white), var(--glass-white)), var(--glass-tint);
  -webkit-backdrop-filter: blur(var(--blur)) saturate(160%);
  backdrop-filter: blur(var(--blur)) saturate(160%);
  border: 1px solid var(--glass-border);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
}
.card { padding: 20px; }
/* Older browsers without backdrop-filter: a solid dark panel instead */
@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
  .glass, .card, .navbar, .toast, .icon-tile, .tabs, .stat-pill { background: var(--glass-fallback) !important; }
}
"""

# ---------------------------------------------------------------------------
# 4. Navbar (dark glass, sticky)
# ---------------------------------------------------------------------------
NAVBAR = """
.navbar {
  position: sticky; top: 0; z-index: 20;
  background: rgba(20, 20, 20, 0.45);
  -webkit-backdrop-filter: blur(var(--blur)) saturate(160%);
  backdrop-filter: blur(var(--blur)) saturate(160%);
  border-bottom: 1px solid rgba(255, 255, 255, 0.12);
}
.nav-inner {
  display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap;
  gap: 6px 10px; min-height: 64px; padding-top: 8px; padding-bottom: 8px;
}
.brand { display: flex; align-items: center; gap: 10px; text-decoration: none; }
.brand-logo {
  display: inline-block; font-weight: 800; font-size: 1.35rem; letter-spacing: 2px; color: var(--yellow);
  text-shadow: 0 0 18px rgba(255, 212, 0, 0.35); transform-origin: 0 50%;
  transition: text-shadow var(--ease);
}
.brand:hover .brand-logo { text-shadow: 0 0 26px rgba(255, 212, 0, 0.7); }
.brand-text { font-size: .72rem; font-weight: 600; line-height: 1.2; color: var(--text); display: none; }
.nav-links { display: flex; gap: 2px; flex-wrap: nowrap; width: 100%; justify-content: space-between; }
.nav-links a {
  display: inline-flex; align-items: center; gap: 6px; white-space: nowrap;
  text-decoration: none; color: var(--text); font-weight: 500; font-size: .82rem;
  padding: 8px 9px; border-radius: 999px; transition: background var(--ease), color var(--ease);
}
.nav-links a:hover { background: rgba(255, 255, 255, 0.12); }
.nav-links a.active { color: var(--yellow); background: rgba(255, 212, 0, 0.12); }
.nav-links a.nav-cta { background: var(--yellow); color: var(--charcoal); font-weight: 700; }
.nav-links a.nav-cta:hover, .nav-links a.nav-cta.active { background: var(--yellow-deep); color: var(--charcoal); }
.nav-label, .nav-long { display: none; }   /* shorter labels on phones */
.mini-avatar {
  display: inline-flex; align-items: center; justify-content: center;
  width: 28px; height: 28px; border-radius: 50%;
  background: var(--charcoal); color: var(--yellow); font-size: .7rem; font-weight: 700;
  box-shadow: 0 0 0 2px var(--yellow);
}
"""

# ---------------------------------------------------------------------------
# 5. Buttons
# ---------------------------------------------------------------------------
BUTTONS = """
.btn {
  position: relative; overflow: hidden; isolation: isolate;
  display: inline-flex; align-items: center; justify-content: center; gap: 8px;
  min-height: 48px; padding: 10px 22px;
  font: inherit; font-weight: 700; font-size: 1rem; text-decoration: none; text-align: center;
  border: 1px solid transparent; border-radius: 999px; cursor: pointer;
  transition: transform var(--ease), box-shadow var(--ease), background var(--ease), border-color var(--ease), color var(--ease);
}
.btn:hover { transform: translateY(-2px); }
.btn:active { transform: translateY(0) scale(.98); }
/* Primary = the sign: yellow with black bold text */
.btn-primary { background: var(--yellow); color: var(--charcoal); }
.btn-primary:hover { background: var(--yellow-deep); box-shadow: var(--glow); }
/* A light sweeps across yellow buttons on hover (replaces the old JS "shine") */
.btn-primary::after {
  content: ""; position: absolute; inset: 0; z-index: -1; pointer-events: none;
  background: linear-gradient(110deg, transparent 30%, rgba(255, 255, 255, 0.45) 50%, transparent 70%);
  transform: translateX(-120%); transition: transform .6s ease;
}
.btn-primary:hover::after { transform: translateX(120%); }
/* Secondary = glass with a white border */
.btn-glass {
  background: rgba(255, 255, 255, 0.10); color: var(--text); border-color: rgba(255, 255, 255, 0.7);
  -webkit-backdrop-filter: blur(8px); backdrop-filter: blur(8px);
}
.btn-glass:hover { border-color: var(--yellow); color: var(--yellow); }
.btn-whatsapp { background: var(--whatsapp); color: var(--charcoal); }
.btn-whatsapp:hover { background: #1EBE5A; }
.btn-block { width: 100%; }
.btn-lg { min-height: 54px; font-size: 1.05rem; }
.btn-sm { min-height: 42px; padding: 8px 16px; font-size: .9rem; }
.btn-row { display: flex; flex-wrap: wrap; gap: 10px; margin: 1rem 0; }
.btn-row .btn { flex: 1 1 160px; }
.center-row { justify-content: center; }
.center-row .btn { flex: 0 1 auto; }
.inline-form { display: inline; margin: 0; }
.arrow { transition: transform var(--ease); color: currentColor; }
.btn:hover .arrow, a:hover > .arrow { transform: translateX(3px); }
"""

# ---------------------------------------------------------------------------
# 6. Glass icon tiles
# ---------------------------------------------------------------------------
ICON_TILES = """
.icon-tile {
  width: 76px; height: 76px; border-radius: 22px; flex-shrink: 0;
  display: inline-flex; align-items: center; justify-content: center;
  color: var(--yellow);
  background: linear-gradient(rgba(255,255,255,0.12), rgba(255,255,255,0.12)), rgba(20, 20, 22, 0.35);
  -webkit-backdrop-filter: blur(var(--blur)) saturate(160%);
  backdrop-filter: blur(var(--blur)) saturate(160%);
  border: 1px solid var(--glass-border);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.3);
  transition: transform var(--ease), border-color var(--ease), box-shadow var(--ease);
}
.icon-tile .icon { width: 34px; height: 34px; filter: drop-shadow(0 0 8px rgba(255, 212, 0, 0.35)); }
.icon-tile.round { border-radius: 50%; }
.icon-tile.sm { width: 56px; height: 56px; border-radius: 16px; }
.icon-tile.sm .icon { width: 26px; height: 26px; }
.icon-tile.lg { width: 88px; height: 88px; }
.icon-tile.lg .icon { width: 40px; height: 40px; }
/* Lift + yellow glow on hover (on the tile itself, or on a card that holds it) */
.icon-tile:hover, .hover-lift:hover .icon-tile {
  transform: translateY(-4px) rotate(-3deg); border-color: var(--yellow); box-shadow: var(--glow);
}
"""

# ---------------------------------------------------------------------------
# 7. Toasts (flash messages) - no JavaScript:
#    they slide in, fade out by themselves after 6 s, and the X is a <label>
#    for a hidden checkbox that hides the toast straight away.
# ---------------------------------------------------------------------------
TOASTS = """
.toasts {
  position: fixed; z-index: 50; top: 112px; right: 12px; left: 12px;  /* below the 2-row phone navbar */
  display: grid; gap: 10px; pointer-events: none;
}
.toast-toggle { position: absolute; opacity: 0; pointer-events: none; }
.toast {
  pointer-events: auto;
  display: flex; align-items: flex-start; gap: 10px;
  padding: 14px 14px 14px 16px; color: var(--text); font-weight: 500;
  background: rgba(20, 20, 22, 0.72);
  -webkit-backdrop-filter: blur(var(--blur)) saturate(160%);
  backdrop-filter: blur(var(--blur)) saturate(160%);
  border: 1px solid var(--glass-border); border-left: 5px solid var(--yellow);
  border-radius: var(--radius-sm); box-shadow: var(--shadow);
  animation: toast-in .35s ease, toast-out .4s ease 6s forwards;
}
.toast-toggle:checked + .toast { display: none; }
.toast-success { border-left-color: var(--green); }
.toast-success .toast-icon { color: var(--green); }
.toast-error { border-left-color: var(--error); }
.toast-error .toast-icon { color: var(--error); }
.toast-info .toast-icon { color: var(--yellow); }
.toast-text { flex: 1; }
.toast-close { color: var(--text); cursor: pointer; padding: 2px; opacity: .7; display: inline-flex; }
.toast-close:hover { opacity: 1; }
@keyframes toast-in { from { opacity: 0; transform: translateY(-10px); } }
@keyframes toast-out { to { opacity: 0; transform: translateY(-8px); visibility: hidden; } }
"""

# ---------------------------------------------------------------------------
# 8. Page headers, sections, confirmation page
# ---------------------------------------------------------------------------
SECTIONS = """
.page-head { margin-bottom: 20px; }
.page-head h1, .hero h1, .section-head h2 { text-shadow: 0 2px 12px rgba(0, 0, 0, 0.45); }
.page-head-row { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 12px; }
.title-with-icon { display: flex; align-items: center; gap: 12px; }
.back-link {
  display: inline-flex; align-items: center; gap: 4px; margin-bottom: 10px;
  color: var(--text-body); text-decoration: none; font-weight: 500; font-size: .95rem;
  transition: color var(--ease), gap var(--ease);
}
.back-link:hover { color: var(--yellow); gap: 8px; }
.section { margin-top: 40px; }
.section-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 14px; }
.section-head h2 { margin: 0; }

/* "Are you sure?" page (replaces the old JavaScript pop-up) */
.confirm-card { max-width: 480px; margin: 20px auto; text-align: center; }
.confirm-card .icon-tile { margin: 0 auto 12px; }
.confirm-card .btn-row { margin-bottom: 0; }
"""

# ---------------------------------------------------------------------------
# 9. Home
# ---------------------------------------------------------------------------
HOME = """
.hero { text-align: center; padding: 30px 0 8px; }
.hero-logo {
  font-size: 4.2rem; font-weight: 800; letter-spacing: 8px; margin: 0; line-height: 1;
  color: var(--yellow);
  text-shadow: 0 4px 24px rgba(0, 0, 0, 0.55), 0 0 40px rgba(255, 212, 0, 0.25);
  animation: logo-in .8s cubic-bezier(.2, .7, .2, 1);
}
@keyframes logo-in { from { opacity: 0; transform: translateY(16px) scale(.96); letter-spacing: 18px; } }
.hero-subtitle { font-size: 1.2rem; font-weight: 700; color: var(--text); margin: 10px 0 6px; text-shadow: 0 2px 10px rgba(0, 0, 0, 0.6); }
.hero-tagline { max-width: 460px; margin: 0 auto 18px; color: var(--text); text-shadow: 0 1px 8px rgba(0, 0, 0, 0.7); }
.hero-text {
  display: block; width: fit-content; max-width: 520px; margin: 12px auto 16px; padding: 12px 20px;
  border-radius: var(--radius); background: rgba(20, 20, 22, 0.55);
  -webkit-backdrop-filter: blur(var(--blur)); backdrop-filter: blur(var(--blur));
}
.hero-text .hero-subtitle { margin-top: 0; }
.hero-text .hero-tagline { margin-bottom: 0; }
.stats { display: inline-flex; flex-wrap: wrap; justify-content: center; gap: 8px; }
.stat-pill { display: inline-flex; align-items: center; gap: 8px; padding: 8px 16px; border-radius: 999px; color: var(--text); font-size: .92rem; }
.stat-pill .icon { color: var(--yellow); }
/* The pills sit over the bright yellow sign, so they get a darker tint
   (measured: white text went from 3.2:1 to over 5:1 contrast). */
.stat-pill.glass { background: linear-gradient(var(--glass-white), var(--glass-white)), rgba(20, 20, 22, 0.75); }

.option-grid { display: grid; gap: 14px; margin-top: 26px; }
.option-card {
  display: flex; align-items: center; gap: 16px; padding: 20px;
  text-decoration: none; color: var(--text);
  transition: transform var(--ease), border-color var(--ease), box-shadow var(--ease);
}
.option-card:hover { transform: translateY(-4px); border-color: rgba(255, 212, 0, 0.6); box-shadow: var(--shadow), var(--glow); }
.option-text { display: flex; flex-direction: column; gap: 2px; flex: 1; min-width: 0; }
.option-title { font-size: 1.2rem; font-weight: 700; }
.option-sub { color: var(--text-body); font-size: .92rem; }
.option-card .arrow { color: var(--yellow); width: 26px; height: 26px; }

/* Recently found: swipeable row on phones, grid on bigger screens */
.recent-strip {
  display: grid; grid-auto-flow: column; grid-auto-columns: 46%;
  gap: 12px; overflow-x: auto; scroll-snap-type: x mandatory;
  padding: 4px 2px 16px; -webkit-overflow-scrolling: touch;
}
.recent-strip > * { scroll-snap-align: start; }
"""

# ---------------------------------------------------------------------------
# 10. Categories & item cards
# ---------------------------------------------------------------------------
CARDS = """
.category-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.category-card {
  position: relative; display: flex; flex-direction: column; align-items: center; text-align: center; gap: 8px;
  padding: 20px 10px 18px; text-decoration: none; color: var(--text);
  transition: border-color var(--ease), transform var(--ease);
}
.category-card:hover, .category-card:focus-visible { border-color: rgba(255, 212, 0, 0.6); transform: translateY(-3px); }
.category-name { font-weight: 700; line-height: 1.25; }
.category-examples { font-size: .76rem; color: var(--text-body); line-height: 1.35; }
.category-card .corner-arrow { position: absolute; top: 12px; right: 12px; color: var(--yellow); opacity: .8; transition: transform var(--ease); }
.category-card:hover .corner-arrow { transform: translateX(3px); }

.item-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.item-card {
  display: flex; flex-direction: column; overflow: hidden;
  transition: transform var(--ease), border-color var(--ease), opacity var(--ease), box-shadow var(--ease);
}
.item-card:hover { transform: translateY(-4px); border-color: rgba(255, 212, 0, 0.55); box-shadow: var(--shadow), var(--glow); }
.item-photo {
  position: relative; display: flex; align-items: center; justify-content: center;
  aspect-ratio: 4 / 3; overflow: hidden; background: rgba(0, 0, 0, 0.25);
}
.item-photo img { width: 100%; height: 100%; object-fit: cover; transition: transform .5s ease; }
.item-card:hover .item-photo img { transform: scale(1.06); }
.item-body { padding: 12px; display: flex; flex-direction: column; gap: 3px; flex: 1; }
.item-body .btn { margin-top: auto; white-space: nowrap; padding-left: 10px; padding-right: 10px; font-size: .86rem; }
.item-category { display: flex; align-items: center; gap: 5px; font-size: .78rem; color: var(--yellow); margin: 0; font-weight: 600; }
.item-name { font-size: .98rem; margin: 2px 0 4px; overflow-wrap: anywhere; }
.item-meta { display: flex; gap: 5px; font-size: .8rem; color: var(--text-body); margin: 0; overflow-wrap: anywhere; }
.item-meta .icon { margin-top: 2px; color: var(--steel); }
.item-meta:last-of-type { margin-bottom: 12px; }
/* Returned / recovered items fade to 60% */
.is-returned { opacity: 0.6; }
.is-returned:hover { opacity: 0.85; }

.badge {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 4px 11px; border-radius: 999px; font-size: .74rem; font-weight: 700; letter-spacing: .3px;
  color: var(--charcoal); white-space: nowrap;
}
.item-photo .badge { position: absolute; top: 10px; left: 10px; box-shadow: 0 2px 8px rgba(0, 0, 0, .3); }
.badge-new { background: var(--peach); }
.badge-available { background: var(--powder); }
.badge-returned { background: var(--green); }
.badge-lost { background: var(--yellow); }
.badge-mine { background: rgba(255, 255, 255, 0.12); color: var(--text); border: 1px dashed var(--glass-border); }
.badge-row { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 10px; }
.badge.lg { padding: 6px 14px; font-size: .85rem; }
"""

# ---------------------------------------------------------------------------
# 11. Tabs, search, filters, pagination, empty states
# ---------------------------------------------------------------------------
BROWSE = """
.tabs { display: flex; gap: 4px; padding: 5px; margin-bottom: 14px; border-radius: 999px; }
.tab {
  flex: 1; display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  padding: 10px 10px; border-radius: 999px; text-decoration: none;
  font-weight: 600; font-size: .88rem; color: var(--text); white-space: nowrap;
  transition: background var(--ease), color var(--ease);
}
.tab:hover { background: rgba(255, 255, 255, 0.1); }
.tab.active { background: var(--yellow); color: var(--charcoal); }
.tab-note { margin: -4px 0 14px; font-size: .92rem; }

.filter-card { padding: 14px; margin-bottom: 16px; }
.search-row { display: flex; gap: 8px; }
.search-box { position: relative; flex: 1; min-width: 0; }
.search-box .icon { position: absolute; left: 14px; top: 50%; transform: translateY(-50%); color: var(--steel); pointer-events: none; }
.search-box .form-control { padding-left: 42px; }
.filters { margin-top: 10px; }
.filters summary {
  cursor: pointer; font-weight: 600; color: var(--text); padding: 6px 0;
  display: inline-flex; align-items: center; gap: 6px; list-style: none;
}
.filters summary::-webkit-details-marker { display: none; }
.filters summary:hover { color: var(--yellow); }
.filter-grid { display: grid; gap: 10px; margin-top: 8px; }
.filter-footer { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-top: 10px; flex-wrap: wrap; }
.result-count { margin: 0 0 12px; color: var(--text); text-shadow: 0 1px 6px rgba(0, 0, 0, 0.6); }

/* Toggle switch (a styled checkbox) */
.switch { display: inline-flex; align-items: center; gap: 10px; cursor: pointer; font-weight: 500; color: var(--text); user-select: none; }
.switch input { position: absolute; opacity: 0; width: 1px; height: 1px; }
.switch-track {
  width: 48px; height: 28px; border-radius: 999px; background: rgba(255, 255, 255, 0.25);
  border: 1px solid var(--glass-border); position: relative; transition: background var(--ease); flex-shrink: 0;
}
.switch-thumb {
  position: absolute; top: 2px; left: 2px; width: 22px; height: 22px; border-radius: 50%;
  background: var(--text); box-shadow: 0 1px 3px rgba(0, 0, 0, .35); transition: transform var(--ease);
}
.switch input:checked + .switch-track { background: var(--yellow); }
.switch input:checked + .switch-track .switch-thumb { transform: translateX(20px); background: var(--charcoal); }
.switch input:focus-visible + .switch-track { outline: 3px solid var(--yellow); outline-offset: 2px; }

.pagination { display: flex; justify-content: center; flex-wrap: wrap; gap: 6px; margin-top: 28px; }
.page-btn {
  min-width: 44px; min-height: 44px; padding: 8px 14px;
  display: inline-flex; align-items: center; justify-content: center; gap: 4px;
  color: var(--text); text-decoration: none; font-weight: 600; border-radius: 999px;
}
.page-btn:hover { border-color: var(--yellow); }
.page-btn.current { background: var(--yellow); color: var(--charcoal); }
.page-gap { padding: 8px 4px; color: var(--text); }

.empty-state { text-align: center; padding: 36px 20px; display: flex; flex-direction: column; align-items: center; gap: 8px; }
.empty-state p { margin: 0; }
"""

# ---------------------------------------------------------------------------
# 12. Forms, sign-up steps, photo picker
# ---------------------------------------------------------------------------
FORMS = """
.form-card { max-width: 720px; margin: 0 auto; }
.form-section {
  display: flex; align-items: center; gap: 8px;
  font-size: 1.05rem; margin: 1.6rem 0 .9rem; padding-bottom: 8px;
  border-bottom: 1px solid var(--glass-border);
}
.form-section .icon { color: var(--yellow); }
.form-section:first-of-type { margin-top: 0; }
.form-group { margin-bottom: 16px; display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.form-label { font-weight: 600; font-size: .92rem; color: var(--text); }
.form-control {
  width: 100%; min-height: 48px; padding: 10px 14px;
  font: inherit; font-size: 16px; /* 16px stops iPhones from zooming in */
  color: var(--charcoal); background: var(--lavender);
  border: 2px solid transparent; border-radius: var(--radius-sm);
  transition: border-color var(--ease), box-shadow var(--ease);
}
.form-control::placeholder { color: var(--steel); }
textarea.form-control { min-height: 110px; resize: vertical; }
select.form-control { cursor: pointer; }
.form-control:hover { border-color: rgba(255, 212, 0, 0.5); }
.form-control:focus { outline: none; border-color: var(--yellow); box-shadow: 0 0 0 4px rgba(255, 212, 0, 0.35); }
.has-error .form-control { border-color: var(--error); }
.hint { color: var(--text-body); font-size: .82rem; }
.error-text { display: inline-flex; align-items: center; gap: 5px; color: #FFD1CC; font-size: .85rem; font-weight: 600; }
.error-text::before { content: "⚠"; color: var(--error); }
.form-row { display: grid; grid-template-columns: 1fr; gap: 0 14px; }

/* Photo picker: the browser's own file button, styled. It shows the chosen
   file's name by itself, so no JavaScript is needed. */
.photo-drop {
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px;
  min-height: 170px; padding: 18px; text-align: center;
  border: 2px dashed rgba(255, 212, 0, 0.7); border-radius: var(--radius-sm);
  background: rgba(255, 212, 0, 0.06); transition: background var(--ease), border-color var(--ease);
}
.photo-drop:hover, .photo-drop:focus-within { background: rgba(255, 212, 0, 0.12); border-color: var(--yellow); }
.photo-prompt { font-weight: 600; color: var(--text); }
.photo-input { width: 100%; max-width: 360px; color: var(--text); font: inherit; font-size: .9rem; }
.photo-input::file-selector-button {
  margin-right: 12px; padding: 10px 18px; border: 0; border-radius: 999px; cursor: pointer;
  font: inherit; font-weight: 700; background: var(--yellow); color: var(--charcoal);
  transition: background var(--ease);
}
.photo-input::file-selector-button:hover { background: var(--yellow-deep); }
.has-error .photo-drop { border-color: var(--error); }

/* Read-only "from your profile" box */
.readonly-box {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 10px;
  background: rgba(0, 0, 0, 0.22); border: 1px solid var(--glass-border);
  border-radius: var(--radius-sm); padding: 14px; margin-bottom: 10px;
}
.readonly-box div { display: flex; flex-direction: column; font-size: .92rem; min-width: 0; overflow-wrap: anywhere; }
.readonly-box .muted { font-size: .76rem; }
.note-tag {
  display: inline-flex; align-items: center; gap: 4px; font-size: .75rem; font-weight: 600;
  color: var(--charcoal); background: var(--yellow); border-radius: 999px; padding: 2px 10px;
}

/* Login / sign up */
.auth-wrap { display: flex; justify-content: center; padding-top: 8px; }
.auth-card { width: 100%; max-width: 440px; }
.auth-card.wide { max-width: 640px; }
.auth-head { text-align: center; margin-bottom: 18px; display: flex; flex-direction: column; align-items: center; gap: 6px; }

/* Two-step sign-up: "1 Email -> 2 Details" */
.steps { display: flex; align-items: center; justify-content: center; gap: 8px; margin: 0 0 16px; padding: 0; list-style: none; font-size: .85rem; font-weight: 600; }
.step { display: inline-flex; align-items: center; gap: 6px; color: var(--text-body); }
.step-num {
  width: 26px; height: 26px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center;
  border: 1px solid var(--glass-border); background: rgba(255, 255, 255, 0.08); color: var(--text);
}
.step.current { color: var(--text); }
.step.current .step-num { background: var(--yellow); border-color: var(--yellow); color: var(--charcoal); }
.step.done .step-num { background: var(--green); border-color: var(--green); color: var(--charcoal); }
.step-line { width: 28px; height: 2px; background: var(--glass-border); border-radius: 2px; }
.email-preview {
  display: flex; flex-wrap: wrap; align-items: center; gap: 6px 10px;
  margin: 0 0 16px; padding: 10px 14px; border-radius: var(--radius-sm);
  background: rgba(255, 212, 0, 0.12); border: 1px solid rgba(255, 212, 0, 0.5);
  color: var(--text); font-size: .92rem;
}
.email-preview .icon { color: var(--yellow); }
.email-preview .sep { opacity: .5; }
"""

# ---------------------------------------------------------------------------
# 13. Success / info boxes, detail pages
# ---------------------------------------------------------------------------
DETAILS = """
.success-card { max-width: 620px; margin: 0 auto; text-align: center; }
.success-card .icon-tile { margin: 0 auto 12px; }
.info-box {
  display: flex; gap: 12px; text-align: left; align-items: flex-start;
  background: rgba(255, 212, 0, 0.10); border: 1px solid rgba(255, 212, 0, 0.5);
  border-radius: var(--radius-sm); padding: 14px 16px; margin: 1.2rem 0;
}
.info-box .icon { color: var(--yellow); width: 26px; height: 26px; }
.info-box p { margin: 4px 0 0; }
.success-card a:not(.btn) { overflow-wrap: anywhere; color: var(--yellow); }

.detail { display: grid; gap: 20px; }
.detail-photo {
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px;
  aspect-ratio: 4 / 3; overflow: hidden; padding: 0;
}
.detail-photo img { width: 100%; height: 100%; object-fit: contain; background: rgba(0, 0, 0, 0.3); }
.detail-info { padding: 20px; }
.detail-title { font-size: 1.7rem; overflow-wrap: anywhere; }
.detail-description { white-space: pre-line; margin-top: .8rem; overflow-wrap: anywhere; }
.facts { display: grid; gap: 8px; margin: 1rem 0 0; padding: 0; }
.facts div {
  display: flex; justify-content: space-between; align-items: flex-start; gap: 12px;
  padding: 10px 14px; background: rgba(0, 0, 0, 0.22); border-radius: 12px; border: 1px solid rgba(255, 255, 255, 0.12);
}
.facts dt { display: inline-flex; align-items: center; gap: 6px; color: var(--text-body); white-space: nowrap; }
.facts dt .icon { color: var(--yellow); }
.facts dd { margin: 0; font-weight: 600; text-align: right; color: var(--text); overflow-wrap: anywhere; }
.contact-panel { margin-top: 16px; padding: 18px; }
.contact-panel h2 { font-size: .78rem; text-transform: uppercase; letter-spacing: 1.5px; color: var(--yellow); }
.contact-person { display: flex; align-items: center; gap: 12px; }
.contact-name { font-size: 1.2rem; font-weight: 700; color: var(--text); margin: 0; }
.contact-phone { display: flex; align-items: center; gap: 6px; font-weight: 600; font-size: 1.05rem; color: var(--text); margin: .7rem 0 0; }
.contact-phone .icon { color: var(--yellow); }
.locked-box { text-align: center; display: flex; flex-direction: column; align-items: center; gap: 8px; }
.owner-card { margin-top: 24px; }
"""

# ---------------------------------------------------------------------------
# 14. Profile, error page, footer, back-to-top
# ---------------------------------------------------------------------------
PROFILE = """
.profile-card { display: grid; gap: 14px; justify-items: center; text-align: center; }
.avatar {
  width: 92px; height: 92px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 2rem; font-weight: 800; color: var(--text); background: rgba(20, 20, 22, 0.55);
  box-shadow: 0 0 0 4px var(--yellow), 0 0 28px rgba(255, 212, 0, 0.35);
  transition: box-shadow var(--ease), transform var(--ease);
}
.avatar:hover { transform: scale(1.04); box-shadow: 0 0 0 4px var(--yellow), 0 0 40px rgba(255, 212, 0, 0.6); }
.profile-info h1 { margin-bottom: 2px; overflow-wrap: anywhere; }
.profile-facts { list-style: none; padding: 0; margin: 8px 0 0; display: flex; flex-wrap: wrap; justify-content: center; gap: 6px 16px; font-size: .92rem; }
.profile-facts li { display: inline-flex; align-items: center; gap: 6px; overflow-wrap: anywhere; }
.profile-facts .icon { color: var(--yellow); }

.stat-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; margin: 18px 0 12px; }
.stat-card { display: flex; flex-direction: column; align-items: center; text-align: center; padding: 16px 6px; gap: 2px; transition: transform var(--ease), border-color var(--ease); }
.stat-card:hover { transform: translateY(-3px); border-color: rgba(255, 212, 0, 0.55); }
.stat-card .icon-tile { margin-bottom: 6px; }
.stat-number { font-size: 2rem; font-weight: 800; line-height: 1.1; color: var(--text); }
.stat-label { font-size: .78rem; font-weight: 600; color: var(--text); }
.stat-sub { font-size: .72rem; color: var(--text-body); }
.progress-line {
  display: flex; align-items: center; justify-content: center; gap: 8px; flex-wrap: wrap;
  text-align: center; padding: 12px 18px; margin: 0 0 22px; border-radius: 999px; color: var(--text);
}

.my-list { list-style: none; padding: 0; margin: 0; display: grid; gap: 10px; }
.my-row { display: grid; grid-template-columns: 56px 1fr; gap: 12px; align-items: center; padding: 10px; border-radius: 18px; transition: border-color var(--ease); }
.my-row:hover { border-color: rgba(255, 212, 0, 0.5); }
.my-row > .btn { grid-column: 1 / -1; width: 100%; }
.my-thumb { width: 56px; height: 56px; border-radius: 14px; overflow: hidden; text-decoration: none; }
.my-thumb img { width: 100%; height: 100%; object-fit: cover; }
.my-thumb.icon-tile { width: 56px; height: 56px; }
.my-thumb.icon-tile .icon { width: 24px; height: 24px; }
.my-text { display: flex; flex-direction: column; gap: 4px; min-width: 0; align-items: flex-start; }
.my-title { font-weight: 700; color: var(--text); text-decoration: none; overflow-wrap: anywhere; }
.my-title:hover { color: var(--yellow); }

.error-card { max-width: 560px; margin: 20px auto; text-align: center; }
.error-code { font-size: 4.5rem; font-weight: 800; line-height: 1; color: var(--yellow); text-shadow: var(--glow); }

.footer {
  padding: 20px 0; text-align: center; font-size: .9rem; color: var(--text-body);
  background: rgba(20, 20, 20, 0.55);
  -webkit-backdrop-filter: blur(var(--blur)); backdrop-filter: blur(var(--blur));
  border-top: 1px solid rgba(255, 255, 255, 0.12);
}
.footer p { margin: 2px 0; }
.footer strong { color: var(--yellow); }

/* Back to top: a plain link to #top (glass button, bottom right) */
.to-top {
  position: fixed; right: 16px; bottom: 18px; z-index: 35;
  width: 48px; height: 48px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  color: var(--yellow); text-decoration: none;
  background: linear-gradient(var(--glass-white), var(--glass-white)), rgba(20, 20, 22, 0.55);
  -webkit-backdrop-filter: blur(var(--blur)); backdrop-filter: blur(var(--blur));
  border: 1px solid var(--glass-border); box-shadow: var(--shadow);
  transition: border-color var(--ease), transform var(--ease);
}
.to-top:hover { border-color: var(--yellow); transform: translateY(-3px); }
.to-top .icon { width: 22px; height: 22px; }

/* Text that sits straight on the photo (not inside a glass card) */
.page-head p, .tab-note, .back-link, .main > .center, .result-count {
  color: var(--text); text-shadow: 0 1px 8px rgba(0, 0, 0, 0.75);
}
"""

# ---------------------------------------------------------------------------
# 15. Screen sizes
# ---------------------------------------------------------------------------
RESPONSIVE = """
@media (max-width: 640px) {
  :root { --blur: 10px; }   /* less blur on phones = smoother scrolling */
}
@media (min-width: 480px) {
  .nav-links { width: auto; gap: 4px; }
  .nav-links a { font-size: .9rem; padding: 8px 12px; }
  .brand-text { display: block; }
  .item-body { padding: 14px; }
  .recent-strip { grid-auto-columns: 42%; }
  .nav-long { display: inline; }
  .toasts { top: 80px; }   /* navbar is one row from here */
}
@media (min-width: 640px) {
  h1 { font-size: 2rem; }
  .card { padding: 28px; }
  .hero { padding-top: 56px; }
  .hero-logo { font-size: 5.4rem; }
  .option-grid { grid-template-columns: 1fr 1fr; max-width: 860px; margin-left: auto; margin-right: auto; }
  .option-card { flex-direction: column; text-align: center; padding: 32px 24px; }
  .option-text { align-items: center; }
  .category-grid { grid-template-columns: repeat(3, 1fr); }
  .form-row { grid-template-columns: 1fr 1fr; }
  .filter-grid { grid-template-columns: repeat(3, 1fr); }
  .toasts { left: auto; width: 380px; }
  .profile-card { grid-template-columns: auto 1fr auto; justify-items: start; text-align: left; align-items: center; }
  .profile-facts { justify-content: flex-start; }
  .stat-card { padding: 22px 10px; }
  .stat-number { font-size: 2.5rem; }
  .stat-label { font-size: .95rem; }
  .my-row { grid-template-columns: 64px 1fr auto; }
  .my-thumb, .my-thumb.icon-tile { width: 64px; height: 64px; }
  .my-row > .btn { grid-column: auto; width: auto; }
  .tabs { max-width: 560px; }
}
@media (min-width: 900px) {
  .nav-label { display: inline; }
  .category-grid { grid-template-columns: repeat(4, 1fr); }
  .item-grid { grid-template-columns: repeat(3, 1fr); }
  .recent-strip { grid-auto-flow: row; grid-template-columns: repeat(3, 1fr); overflow: visible; grid-auto-columns: auto; }
  .detail { grid-template-columns: 1.1fr 1fr; align-items: start; }
  .detail-photo { position: sticky; top: 90px; }
}
@media (min-width: 1100px) {
  .item-grid { grid-template-columns: repeat(4, 1fr); }
}
"""

# ---------------------------------------------------------------------------
# 16. MOTION - CSS scroll-driven animations (no JavaScript)
#     Only for browsers that support animation-timeline and only when the
#     visitor hasn't asked for reduced motion. Everything animates only
#     transform + opacity, so it stays smooth on phones.
# ---------------------------------------------------------------------------
MOTION = """
.scroll-progress { display: none; }
.to-top { opacity: 1; }

@supports (animation-timeline: scroll()) {
  @media (prefers-reduced-motion: no-preference) {
    /* Thin yellow progress bar at the very top, filled as you scroll */
    .scroll-progress {
      display: block; position: fixed; top: 0; left: 0; right: 0; height: 3px; z-index: 40;
      background: var(--yellow); box-shadow: 0 0 10px rgba(255, 212, 0, 0.6);
      transform-origin: 0 50%; pointer-events: none;
      animation: grow-x linear both; animation-timeline: scroll(root);
    }
    @keyframes grow-x { from { transform: scaleX(0); } to { transform: scaleX(1); } }

    /* Background photo moves slower than the page (parallax) */
    body::before { animation: parallax linear both; animation-timeline: scroll(root); }
    @keyframes parallax { from { transform: scale(1.12) translateY(0); } to { transform: scale(1.12) translateY(-4%); } }

    /* Navbar gets darker and the logo shrinks in the first 80px of scrolling */
    .navbar { animation: nav-solid linear both; animation-timeline: scroll(root); animation-range: 0 80px; }
    @keyframes nav-solid { to { background: rgba(14, 14, 16, 0.85); box-shadow: 0 6px 20px rgba(0, 0, 0, 0.35); } }
    .brand-logo { animation: logo-shrink linear both; animation-timeline: scroll(root); animation-range: 0 80px; }
    @keyframes logo-shrink { to { scale: .88; } }

    /* Back-to-top button appears after scrolling down a bit */
    .to-top { animation: show-late linear both; animation-timeline: scroll(root); animation-range: 0 400px; }
    @keyframes show-late { 0%, 60% { opacity: 0; translate: 0 16px; visibility: hidden; } 100% { opacity: 1; translate: 0 0; visibility: visible; } }

    /* Cards and sections fade + slide in as they scroll into view.
       (Uses translate/scale, not transform, so the hover lift still works.) */
    .reveal { animation: reveal-in linear both; animation-timeline: view(); animation-range: entry 0% entry 60%; }
    @keyframes reveal-in { from { opacity: 0; translate: 0 30px; scale: .98; } }
  }
}

/* "Reduce motion": no animations or transitions at all */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { transition: none !important; animation: none !important; scroll-behavior: auto !important; }
}
"""


def build_stylesheet():
    parts = [_root_block(), BASE, GLASS, NAVBAR, BUTTONS, ICON_TILES, TOASTS,
             SECTIONS, HOME, CARDS, BROWSE, FORMS, DETAILS, PROFILE, RESPONSIVE, MOTION]
    css = "\n".join(parts).replace("__BACKGROUND__", BACKGROUND_URL)
    header = "/* VLF – Vishwakarma Lost & Found. Generated by ui/styles.py */\n"
    return header + css


STYLESHEET = build_stylesheet()
# Changes whenever the CSS changes, so browsers fetch the new version
STYLESHEET_VERSION = hashlib.sha256(STYLESHEET.encode()).hexdigest()[:10]
