"""
ui/stickmen.py - Stick figures for the "Lost in Space" theme, drawn as
inline SVG from Python (no image files).

Every function takes a size (width in pixels) and returns an SVG that
dominate can place on a page, e.g.  with div(): floating(220)

The figures are decorative, so each SVG has aria-hidden="true" (screen
readers skip it; the text next to it says what's going on).

The animation is pure CSS (see STICKMEN in ui/styles.py). The groups here
only carry class names and a transform-origin:
  sm-float  zero-gravity bob        sm-orbit   objects circling around
  sm-wave   arm wave                sm-kick    small leg kick
  sm-scan   telescope sweep         sm-box     floating box
  sm-burst  star burst pulse        sm-shrug   shoulders up and down
  sm-swirl  black hole spinning     sm-fall    tumbling into the black hole
  sm-jump   jumping                 sm-twinkle twinkling sparkle
Everything stops when the visitor has "reduce motion" turned on.
"""
from dominate.util import raw

STARLIGHT = "#F2EEFF"   # the figures
LAVENDER = "#B9A7FF"    # helmets, objects, rings
VIOLET = "#7B6CF6"
COMET = "#FF9F68"       # small orange accents
SPACE = "#05060F"


# ---------------------------------------------------------------------------
# Drawing helpers (each returns a piece of SVG text)
# ---------------------------------------------------------------------------
def _pts(points):
    return " ".join(f"{x:g},{y:g}" for x, y in points)


def _line(points, **attrs):
    return f'<polyline points="{_pts(points)}"{_attrs(attrs)}/>'


def _attrs(attrs):
    return "".join(f' {key.replace("_", "-")}="{value}"' for key, value in attrs.items())


def _group(content, cls="", origin=None, transform=None):
    attrs = {}
    if cls:
        attrs["class"] = cls
    if origin:
        attrs["style"] = f"transform-origin: {origin[0]:g}px {origin[1]:g}px"
    if transform:
        attrs["transform"] = transform
    return f"<g{_attrs(attrs)}>{content}</g>"


def _spark(x, y, r, colour=COMET, cls="sm-twinkle"):
    """A small 4-point star (two crossing lines)."""
    star = (_line([(x - r, y), (x + r, y)], stroke=colour, stroke_width=2)
            + _line([(x, y - r), (x, y + r)], stroke=colour, stroke_width=2))
    return _group(star, cls, origin=(x, y))


def figure(hip, arms, legs, *, helmet=False, head_r=7, wave_arm=None, kick_leg=None):
    """One stick figure.
    hip:  (x, y) where the legs meet the body
    arms: two lists of points, each from the shoulder outwards (elbow, hand)
    legs: two lists of points, each from the hip outwards (knee, foot)
    wave_arm / kick_leg: 0 or 1 = which arm waves / which leg kicks."""
    hx, hy = hip
    neck = (hx, hy - 24)
    shoulder = (hx, hy - 20)
    head = (hx, hy - 24 - head_r - 1)
    parts = [f'<circle cx="{head[0]:g}" cy="{head[1]:g}" r="{head_r}"/>']
    if helmet:
        parts.append(f'<circle cx="{head[0]:g}" cy="{head[1]:g}" r="{head_r + 4}" '
                     f'stroke="{LAVENDER}" stroke-width="2"/>')
    parts.append(_line([neck, hip]))
    for number, arm in enumerate(arms):
        limb = _line([shoulder] + list(arm))
        parts.append(_group(limb, "sm-wave" if number == wave_arm else "", origin=shoulder))
    for number, leg in enumerate(legs):
        limb = _line([hip] + list(leg))
        parts.append(_group(limb, "sm-kick" if number == kick_leg else "", origin=hip))
    return "".join(parts)


def _svg(width, height, size, pose, content):
    """Wrap the drawing in an <svg> with the shared stroke style."""
    px_height = round(size * height / width)
    return raw(
        f'<svg xmlns="http://www.w3.org/2000/svg" class="stickman {pose}" '
        f'viewBox="0 0 {width} {height}" width="{size}" height="{px_height}" '
        f'aria-hidden="true" focusable="false">'
        f'<g fill="none" stroke="{STARLIGHT}" stroke-width="3" '
        f'stroke-linecap="round" stroke-linejoin="round">{content}</g></svg>'
    )


# ---------------------------------------------------------------------------
# The poses
# ---------------------------------------------------------------------------
def floating(size=220):
    """Astronaut floating in zero gravity, reaching out, with a phone, a key
    and a wallet drifting around it (home page hero)."""
    body = figure((60, 74), arms=[[(48, 46), (36, 40)], [(76, 44), (88, 34)]],
                  legs=[[(50, 86), (44, 98)], [(70, 88), (78, 98)]],
                  helmet=True, wave_arm=1, kick_leg=0)
    person = _group(_group(body, transform="rotate(-16 60 62)"), "sm-float", origin=(60, 62))
    phone = (f'<rect x="10" y="18" width="11" height="18" rx="2.5" stroke="{LAVENDER}" stroke-width="2.5"/>'
             f'<line x1="14" y1="32" x2="17" y2="32" stroke="{LAVENDER}" stroke-width="2"/>')
    key = (f'<circle cx="101" cy="24" r="5" stroke="{COMET}" stroke-width="2.5"/>'
           f'<polyline points="105,28 113,36 110,39" stroke="{COMET}" stroke-width="2.5"/>')
    wallet = (f'<rect x="88" y="92" width="20" height="13" rx="2.5" stroke="{LAVENDER}" stroke-width="2.5"/>'
              f'<line x1="98" y1="98" x2="108" y2="98" stroke="{LAVENDER}" stroke-width="2"/>')
    drifting = _group(phone + key + wallet, "sm-orbit", origin=(60, 62))
    sparks = _spark(20, 92, 3) + _spark(104, 62, 2.5, LAVENDER)
    return _svg(120, 120, size, "floating", drifting + person + sparks)


def searching(size=110):
    """Stickman looking through a telescope (Find My Lost Item)."""
    tripod = (_line([(74, 50), (62, 104)], stroke=LAVENDER, stroke_width=2.5)
              + _line([(74, 50), (86, 104)], stroke=LAVENDER, stroke_width=2.5)
              + _line([(74, 50), (74, 104)], stroke=LAVENDER, stroke_width=2.5))
    scope = (f'<line x1="48" y1="54" x2="96" y2="34" stroke="{LAVENDER}" stroke-width="7"/>'
             f'<circle cx="98" cy="33" r="5" stroke="{STARLIGHT}" stroke-width="2.5"/>')
    arms = (_line([(40, 62), (50, 60), (56, 52)]) + _line([(40, 62), (56, 66), (66, 48)]))
    moving = _group(scope + arms, "sm-scan", origin=(40, 62))
    person = figure((40, 82), arms=[], legs=[[(34, 94), (30, 106)], [(46, 94), (50, 106)]])
    return _svg(120, 120, size, "searching",
                tripod + person + moving + _spark(108, 14, 4) + _spark(86, 12, 2.5, LAVENDER))


def catching(size=110):
    """Stickman catching a floating box (Upload a Found Item)."""
    box = (f'<rect x="45" y="18" width="30" height="24" rx="3" stroke="{LAVENDER}" stroke-width="2.5"/>'
           f'<line x1="60" y1="18" x2="60" y2="42" stroke="{LAVENDER}" stroke-width="2"/>'
           f'<line x1="45" y1="28" x2="75" y2="28" stroke="{LAVENDER}" stroke-width="2"/>')
    motion = (_line([(38, 10), (42, 14)], stroke=COMET, stroke_width=2)
              + _line([(82, 10), (78, 14)], stroke=COMET, stroke_width=2))
    floating_box = _group(box + motion, "sm-box", origin=(60, 30))
    person = figure((60, 92), arms=[[(46, 64), (46, 48)], [(74, 64), (74, 48)]],
                    legs=[[(52, 104), (48, 114)], [(68, 104), (72, 114)]], kick_leg=1)
    return _svg(120, 120, size, "catching", floating_box + person)


def handover(size=220):
    """Two stickmen: one hands an object to the other, with a little orange
    star burst (an item going back to its owner)."""
    giver = figure((55, 90), arms=[[(42, 80), (36, 90)], [(76, 72), (94, 66)]],
                   legs=[[(48, 102), (44, 114)], [(62, 102), (66, 114)]])
    owner = figure((145, 90), arms=[[(124, 72), (106, 66)], [(158, 58), (164, 44)]],
                   legs=[[(138, 102), (134, 114)], [(152, 102), (156, 114)]],
                   helmet=True, wave_arm=1)
    wallet = (f'<rect x="91" y="58" width="18" height="13" rx="2.5" stroke="{LAVENDER}" '
              f'stroke-width="2.5" fill="{SPACE}"/>')
    rays = "".join(
        _line([(100 + dx * 9, 44 + dy * 9), (100 + dx * 15, 44 + dy * 15)], stroke=COMET, stroke_width=2.5)
        for dx, dy in [(0, -1), (0.7, -0.7), (1, 0), (-1, 0), (-0.7, -0.7), (0.7, 0.7), (-0.7, 0.7)])
    burst = _group(rays, "sm-burst", origin=(100, 44))
    return _svg(200, 120, size, "handover", giver + owner + burst + wallet)


def shrug(size=120):
    """Stickman sitting on a tiny planet, shrugging (empty states)."""
    planet = (f'<circle cx="60" cy="100" r="22" stroke="{LAVENDER}" fill="rgba(123,108,246,0.25)"/>'
              f'<ellipse cx="60" cy="100" rx="36" ry="7" stroke="{COMET}" stroke-width="2" '
              f'transform="rotate(-14 60 100)"/>')
    person = figure((60, 77), arms=[], legs=[[(70, 78), (73, 90)], [(50, 78), (47, 90)]])
    arms = _line([(60, 57), (47, 61), (43, 50)]) + _line([(60, 57), (73, 61), (77, 50)])
    shrugging = _group(arms, "sm-shrug", origin=(60, 57))
    return _svg(120, 124, size, "shrug",
                planet + person + shrugging + _spark(22, 30, 3, LAVENDER) + _spark(100, 22, 3.5))


def falling(size=200):
    """Stickman tumbling into a swirling black hole (404 page)."""
    swirl = "".join(
        f'<ellipse cx="88" cy="92" rx="{rx}" ry="{ry}" stroke="{colour}" stroke-width="{width}" '
        f'transform="rotate({angle} 88 92)"/>'
        for rx, ry, colour, width, angle in [(28, 10, VIOLET, 2.5, -10), (20, 7, LAVENDER, 2.5, 6),
                                             (12, 4.5, COMET, 2, -4)])
    hole = (_group(swirl, "sm-swirl", origin=(88, 92))
            + f'<ellipse cx="88" cy="92" rx="6" ry="3" fill="{SPACE}" stroke="{LAVENDER}" stroke-width="1.5"/>')
    body = figure((30, 46), arms=[[(18, 24), (12, 14)], [(42, 24), (50, 16)]],
                  legs=[[(20, 56), (12, 62)], [(40, 58), (46, 68)]], helmet=True)
    tumbling = _group(body, "sm-fall", origin=(30, 36))
    return _svg(120, 120, size, "falling", hole + tumbling + _spark(104, 22, 3) + _spark(14, 96, 2.5, LAVENDER))


def door(size=150):
    """Stickman waving next to a space-station door (login / sign-up)."""
    station = (f'<rect x="82" y="16" width="46" height="92" rx="9" stroke="{LAVENDER}" stroke-width="2.5"/>'
               f'<line x1="105" y1="16" x2="105" y2="108" stroke="{LAVENDER}" stroke-width="1.5"/>'
               f'<circle cx="105" cy="42" r="9" stroke="{STARLIGHT}" stroke-width="2.5"/>'
               f'<circle cx="121" cy="66" r="2.5" fill="{COMET}" stroke="none"/>')
    person = figure((44, 86), arms=[[(34, 78), (30, 90)], [(58, 56), (64, 42)]],
                    legs=[[(38, 98), (34, 110)], [(50, 98), (54, 110)]], helmet=True, wave_arm=1)
    return _svg(140, 120, size, "door", station + person + _spark(20, 24, 3) + _spark(66, 14, 2.5, LAVENDER))


def celebrate(size=120):
    """Stickman jumping with both arms up ("Marked as returned")."""
    body = figure((60, 76), arms=[[(48, 46), (40, 34)], [(72, 46), (80, 34)]],
                  legs=[[(48, 88), (44, 100)], [(72, 88), (76, 100)]])
    jumping = _group(body, "sm-jump", origin=(60, 70))
    shadow = f'<ellipse cx="60" cy="112" rx="16" ry="3" stroke="{LAVENDER}" stroke-width="1.5"/>'
    sparks = _spark(26, 30, 4) + _spark(96, 26, 4) + _spark(18, 64, 2.5, LAVENDER) + _spark(102, 60, 3, LAVENDER)
    return _svg(120, 120, size, "celebrate", shadow + jumping + sparks)


ALL_POSES = [floating, searching, catching, handover, shrug, falling, door, celebrate]
