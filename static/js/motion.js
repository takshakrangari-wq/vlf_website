/* ==========================================================================
   motion.js - cursor + scroll effects for VLF (plain JavaScript, no libraries)

   How it works, in short:
   - Event listeners (mousemove, scroll) only SAVE numbers (where the mouse is,
     how far we scrolled).
   - ONE requestAnimationFrame loop ("tick") reads those numbers and moves
     things on screen, using only `transform` and `opacity` (smooth 60fps).
   - "lerp" = linear interpolation: each frame we move a little of the way
     towards the target, which makes motion feel smooth and springy.

   Who gets what:
   - Everyone:            scroll progress bar, back-to-top button
   - Unless reduce-motion: reveal on scroll, count-up numbers, navbar shrink,
                          background moving slower than the page on scroll
   - Desktop mouse only:  custom cursor, 3D tilt, glass shine, magnetic
                          buttons, background following the mouse
   If this file fails to load, the site still works with the normal cursor.
   ========================================================================== */
(function () {
  "use strict";

  var root = document.documentElement;
  var body = document.body;
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  // A real mouse/trackpad (not a phone or tablet finger)
  var finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  var desktopEffects = finePointer && !reduceMotion;

  // Small maths helpers
  function lerp(from, to, amount) { return from + (to - from) * amount; }
  function clamp(v, min, max) { return Math.max(min, Math.min(max, v)); }
  // Make the lerp speed the same on 60Hz and 120Hz screens
  function smoothing(base, dt) { return 1 - Math.pow(1 - base, dt / 16.67); }

  /* ------------------------------------------------------------------------
     1. Scroll progress bar + back-to-top button (for everyone)
     ------------------------------------------------------------------------ */
  var progress = document.createElement("div");
  progress.className = "scroll-progress";
  progress.setAttribute("aria-hidden", "true");
  body.appendChild(progress);

  var toTop = document.createElement("button");
  toTop.type = "button";
  toTop.className = "to-top";
  toTop.setAttribute("aria-label", "Back to top");
  toTop.innerHTML = "<span aria-hidden='true'>↑</span>";
  toTop.addEventListener("click", function () {
    window.scrollTo({ top: 0, behavior: reduceMotion ? "auto" : "smooth" });
  });
  body.appendChild(toTop);

  var navbar = document.querySelector(".navbar");
  var scrollY = window.scrollY;
  var scrollDirty = true;   // "something changed, redraw next frame"

  window.addEventListener("scroll", function () {
    scrollY = window.scrollY;
    scrollDirty = true;
  }, { passive: true });
  window.addEventListener("resize", function () { scrollDirty = true; });

  function updateScrollUI() {
    var max = document.documentElement.scrollHeight - window.innerHeight;
    var ratio = max > 0 ? clamp(scrollY / max, 0, 1) : 0;
    progress.style.transform = "scaleX(" + ratio + ")";
    toTop.classList.toggle("show", scrollY > 400);
    if (navbar && !reduceMotion) navbar.classList.toggle("scrolled", scrollY > 50);
  }

  /* ------------------------------------------------------------------------
     2. Reveal on scroll + count-up numbers (skipped with reduce-motion)
     ------------------------------------------------------------------------ */
  var REVEAL_SELECTOR = [
    ".hero", ".option-card", ".section-head", ".item-card", ".category-card",
    ".stat-card", ".page-head", ".tabs", ".tab-note", ".empty-state", ".my-row",
    ".filter-card", ".progress-line", ".profile-card", ".auth-card", ".form-card",
    ".success-card", ".error-card", ".detail-photo", ".detail-info",
    ".contact-panel", ".owner-card", ".result-count", ".pagination", ".center-row"
  ].join(",");

  if (!reduceMotion && "IntersectionObserver" in window) {
    root.classList.add("motion-on");

    var revealObserver = new IntersectionObserver(function (entries) {
      // Cards that appear at the same time in the same grid come in one after
      // another (80ms apart): count them per parent element.
      var perParent = new Map();
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        var el = entry.target;
        var n = perParent.get(el.parentNode) || 0;
        perParent.set(el.parentNode, n + 1);
        el.style.transitionDelay = Math.min(n, 8) * 80 + "ms";
        el.classList.add("in");
        revealObserver.unobserve(el);
        // When it has finished, remove the helper classes so hover/tilt
        // effects work normally again.
        setTimeout(function () {
          el.classList.remove("reveal", "in");
          el.style.transitionDelay = "";
        }, 700 + Math.min(n, 8) * 80);
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -6% 0px" });

    document.querySelectorAll(REVEAL_SELECTOR).forEach(function (el) {
      // Don't reveal something that sits inside another revealed thing
      if (el.parentElement && el.parentElement.closest(".reveal")) return;
      el.classList.add("reveal");
      revealObserver.observe(el);
    });

    // Count-up: numbers with data-count="12" animate 0 -> 12 when visible.
    // The real number stays in the HTML until the animation actually starts,
    // so the page never shows a wrong number (even if this code is slow).
    var countObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        countObserver.unobserve(entry.target);
        countUp(entry.target);
      });
    }, { threshold: 0 });

    document.querySelectorAll("[data-count]").forEach(function (el) {
      var target = parseInt(el.getAttribute("data-count"), 10);
      if (!target || target < 0) return;   // 0 (or bad value): just show it
      var r = el.getBoundingClientRect();
      if (r.top < window.innerHeight && r.bottom > 0) {
        countUp(el);                       // already on screen: start now
      } else {
        countObserver.observe(el);         // further down: start when it appears
      }
    });
  }

  function countUp(el) {
    var target = parseInt(el.getAttribute("data-count"), 10);
    var duration = Math.min(1400, 600 + target * 40);
    var start = null;   // the first frame shows 0, then it counts up
    function step(now) {
      if (start === null) start = now;
      var t = clamp((now - start) / duration, 0, 1);
      var eased = 1 - Math.pow(1 - t, 3);          // ease-out
      el.textContent = String(Math.round(eased * target));
      if (t < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  /* ------------------------------------------------------------------------
     3. Desktop-only effects (real mouse, no reduce-motion)
     ------------------------------------------------------------------------ */
  var mouse = { x: window.innerWidth / 2, y: window.innerHeight / 2, seen: false };
  var cursor = null;
  var bg = { x: 0, y: 0 };                 // background parallax (current)
  var tiltCards = new Set();               // cards currently tilting / settling
  var tiltState = new WeakMap();
  var magnets = [];
  var hoveringTarget = false;
  var overText = false;

  var HOVER_SELECTOR = "a, button, summary, label.switch, select, .category-card, .item-card, .option-card, .stat-card";
  var TILT_SELECTOR = ".category-card, .option-card, .item-card, .stat-card";
  var SHINE_SELECTOR = TILT_SELECTOR + ", .card";

  if (desktopEffects) {
    root.classList.add("motion-desktop");

    // ---- Custom cursor: a yellow dot + a glass ring that follows smoothly ----
    var dot = document.createElement("div");
    dot.className = "cursor-dot";
    var ring = document.createElement("div");
    ring.className = "cursor-ring";
    var ripple = document.createElement("span");
    ripple.className = "cursor-ripple";
    ring.appendChild(ripple);
    [dot, ring].forEach(function (el) { el.setAttribute("aria-hidden", "true"); body.appendChild(el); });
    cursor = { dot: dot, ring: ring, rx: mouse.x, ry: mouse.y, scale: 1, dotScale: 1 };
    root.classList.add("has-custom-cursor");   // CSS hides the normal cursor only now

    document.addEventListener("mousemove", function (e) {
      mouse.x = e.clientX;
      mouse.y = e.clientY;
      if (!mouse.seen) {
        mouse.seen = true;
        cursor.rx = mouse.x; cursor.ry = mouse.y;
        root.classList.add("cursor-visible");
      }
    }, { passive: true });

    document.addEventListener("mouseover", function (e) {
      var t = e.target;
      overText = !!(t.closest && t.closest("input, textarea"));
      hoveringTarget = !overText && !!(t.closest && t.closest(HOVER_SELECTOR));
      root.classList.toggle("cursor-hover", hoveringTarget);
      root.classList.toggle("cursor-text", overText);
    });
    document.addEventListener("mouseleave", function () { root.classList.remove("cursor-visible"); mouse.seen = false; });
    document.addEventListener("mousedown", function () {
      // Restart the ripple animation
      ripple.classList.remove("pulse");
      void ripple.offsetWidth;
      ripple.classList.add("pulse");
    });

    // ---- 3D tilt + glass shine on cards ----
    document.querySelectorAll(SHINE_SELECTOR).forEach(function (el) { el.classList.add("shine"); });
    document.querySelectorAll(TILT_SELECTOR).forEach(function (card) {
      card.classList.add("tilt");
      tiltState.set(card, { rx: 0, ry: 0, lift: 0, trx: 0, try_: 0, tlift: 0 });
      card.addEventListener("mousemove", function (e) {
        var r = card.getBoundingClientRect();
        var px = (e.clientX - r.left) / r.width;    // 0 (left) .. 1 (right)
        var py = (e.clientY - r.top) / r.height;    // 0 (top)  .. 1 (bottom)
        var s = tiltState.get(card);
        s.trx = (0.5 - py) * 2 * 6;                // max 6 degrees
        s.try_ = (px - 0.5) * 2 * 6;
        s.tlift = -3;
        tiltCards.add(card);
      });
      card.addEventListener("mouseleave", function () {
        var s = tiltState.get(card);
        s.trx = 0; s.try_ = 0; s.tlift = 0;        // smoothly go back to flat
      });
    });
    // The shine follows the cursor inside any glass card
    document.querySelectorAll(".shine").forEach(function (el) {
      el.addEventListener("mousemove", function (e) {
        var r = el.getBoundingClientRect();
        el.style.setProperty("--mx", ((e.clientX - r.left) / r.width * 100).toFixed(1) + "%");
        el.style.setProperty("--my", ((e.clientY - r.top) / r.height * 100).toFixed(1) + "%");
      });
    });

    // ---- Magnetic yellow buttons ----
    document.querySelectorAll(".btn-primary").forEach(function (btn) {
      magnets.push({ el: btn, x: 0, y: 0 });
    });
  }

  /* ------------------------------------------------------------------------
     4. The one animation loop
     ------------------------------------------------------------------------ */
  var lastTime = performance.now();

  function tick(now) {
    var dt = Math.min(now - lastTime, 64);   // cap after a hidden tab
    lastTime = now;

    if (scrollDirty) {
      updateScrollUI();
      scrollDirty = false;
    }

    if (desktopEffects) {
      // Cursor: dot exactly on the mouse, ring follows with a delay
      var k = smoothing(0.2, dt);
      cursor.rx = lerp(cursor.rx, mouse.x, k);
      cursor.ry = lerp(cursor.ry, mouse.y, k);
      var targetScale = hoveringTarget ? 60 / 36 : (overText ? 0.6 : 1);
      cursor.scale = lerp(cursor.scale, targetScale, smoothing(0.2, dt));
      var targetDot = hoveringTarget ? 0.5 : 1;
      cursor.dotScale = lerp(cursor.dotScale, targetDot, smoothing(0.25, dt));
      cursor.dot.style.transform = "translate3d(" + (mouse.x - 4) + "px," + (mouse.y - 4) + "px,0) scale(" + cursor.dotScale.toFixed(3) + ")";
      cursor.ring.style.transform = "translate3d(" + (cursor.rx - 18).toFixed(1) + "px," + (cursor.ry - 18).toFixed(1) + "px,0) scale(" + cursor.scale.toFixed(3) + ")";

      // Tilt: ease every active card towards its target angle
      var kt = smoothing(0.15, dt);
      tiltCards.forEach(function (card) {
        var s = tiltState.get(card);
        s.rx = lerp(s.rx, s.trx, kt);
        s.ry = lerp(s.ry, s.try_, kt);
        s.lift = lerp(s.lift, s.tlift, kt);
        var settled = Math.abs(s.rx) < 0.02 && Math.abs(s.ry) < 0.02 && Math.abs(s.lift) < 0.02 && s.tlift === 0;
        if (settled) {
          card.style.transform = "";          // back to normal CSS (keeps text crisp)
          tiltCards.delete(card);
        } else {
          card.style.transform = "perspective(800px) rotateX(" + s.rx.toFixed(2) + "deg) rotateY(" +
            s.ry.toFixed(2) + "deg) translateY(" + s.lift.toFixed(2) + "px)";
        }
      });

      // Magnetic buttons: pulled up to 8px towards a nearby cursor
      var km = smoothing(0.2, dt);
      magnets.forEach(function (m) {
        var r = m.el.getBoundingClientRect();
        var tx = 0, ty = 0;
        if (mouse.seen && r.bottom > 0 && r.top < window.innerHeight) {
          // Centre WITHOUT our own offset, so the button doesn't chase itself
          var cx = r.left + r.width / 2 - m.x;
          var cy = r.top + r.height / 2 - m.y;
          var dx = mouse.x - cx, dy = mouse.y - cy;
          var reach = Math.max(r.width, r.height) / 2 + 50;
          var dist = Math.sqrt(dx * dx + dy * dy);
          if (dist < reach) {
            var pull = 1 - dist / reach;
            tx = clamp(dx * 0.25 * pull, -8, 8);
            ty = clamp(dy * 0.25 * pull, -8, 8);
          }
        }
        m.x = lerp(m.x, tx, km);
        m.y = lerp(m.y, ty, km);
        if (Math.abs(m.x) < 0.05 && Math.abs(m.y) < 0.05 && tx === 0 && ty === 0) {
          if (m.el.style.transform) m.el.style.transform = "";
          m.x = 0; m.y = 0;
        } else {
          m.el.style.transform = "translate3d(" + m.x.toFixed(2) + "px," + m.y.toFixed(2) + "px,0)";
        }
      });

    }

    // Background parallax: the photo moves slower than the page when you
    // scroll (everyone), and opposite to the mouse, max 15px (desktop only).
    if (!reduceMotion) {
      var useMouse = desktopEffects && mouse.seen;
      var targetX = useMouse ? -((mouse.x / window.innerWidth) - 0.5) * 2 * 15 : 0;
      var targetY = (useMouse ? -((mouse.y / window.innerHeight) - 0.5) * 2 * 15 : 0)
                    - Math.min(scrollY * 0.04, 30);
      var kb = smoothing(0.08, dt);
      var nx = lerp(bg.x, targetX, kb), ny = lerp(bg.y, targetY, kb);
      if (Math.abs(nx - bg.x) > 0.05 || Math.abs(ny - bg.y) > 0.05) {
        bg.x = nx; bg.y = ny;
        body.style.setProperty("--bg-x", bg.x.toFixed(2) + "px");
        body.style.setProperty("--bg-y", bg.y.toFixed(2) + "px");
      }
    }

    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
})();
