// Theme toggle, tabs, copy buttons, "Copy setup", and two play-once animations (the hero
// terminal types itself; the sieve bars fill in). Everything here is an enhancement: without
// JavaScript the page shows all text, all panels and the final state of both animations.
// No network requests, no storage beyond the theme choice.
(function () {
  "use strict";
  var root = document.documentElement;
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // A polite live region for "Copied" and theme changes.
  var live = document.createElement("p");
  live.className = "sr";
  live.setAttribute("aria-live", "polite");
  document.body.appendChild(live);
  function say(msg) { live.textContent = ""; window.setTimeout(function () { live.textContent = msg; }, 50); }

  // Theme: explicit choice wins; otherwise the system setting.
  var media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: light)") : null;
  function current() {
    var t = root.getAttribute("data-theme");
    if (t) return t;
    return media && media.matches ? "light" : "dark";
  }
  var btn = document.querySelector(".theme");
  function label() {
    if (!btn) return;
    btn.setAttribute("aria-label", current() === "dark" ? "Switch to light theme" : "Switch to dark theme");
  }
  if (btn) {
    btn.hidden = false;
    label();
    btn.addEventListener("click", function () {
      var next = current() === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { window.localStorage.setItem("siftwise-theme", next); } catch (e) { /* not remembered */ }
      label();
      say(next === "dark" ? "Dark theme" : "Light theme");
    });
    if (media && media.addEventListener) media.addEventListener("change", label);
  }

  // Tabs (WAI-ARIA tabs pattern), for every tab list on the page.
  Array.prototype.forEach.call(document.querySelectorAll('[role="tablist"]'), function (tablist) {
    var tabs = Array.prototype.slice.call(tablist.querySelectorAll('[role="tab"]'));
    var select = function (tab, focus) {
      tabs.forEach(function (t) {
        var on = t === tab;
        t.setAttribute("aria-selected", on ? "true" : "false");
        t.tabIndex = on ? 0 : -1;
        document.getElementById(t.getAttribute("aria-controls")).hidden = !on;
      });
      if (focus) tab.focus();
    };
    tablist.hidden = false;
    tabs.forEach(function (t) {
      document.getElementById(t.getAttribute("aria-controls")).tabIndex = 0;
      t.addEventListener("click", function () { select(t, false); });
      t.addEventListener("keydown", function (e) {
        var i = tabs.indexOf(t), n = null;
        if (e.key === "ArrowRight") n = tabs[(i + 1) % tabs.length];
        else if (e.key === "ArrowLeft") n = tabs[(i - 1 + tabs.length) % tabs.length];
        else if (e.key === "Home") n = tabs[0];
        else if (e.key === "End") n = tabs[tabs.length - 1];
        if (n) { e.preventDefault(); select(n, true); }
      });
    });
    select(tabs[0], false);
  });

  // Copying text: the clipboard API on https, else a hidden textarea.
  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
    return new Promise(function (resolve, reject) {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.className = "sr";
      document.body.appendChild(ta);
      ta.select();
      var ok = false;
      try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
      document.body.removeChild(ta);
      if (ok) resolve(); else reject(new Error("copy failed"));
    });
  }
  function wire(b, getText, name) {
    var idle = b.textContent;
    b.addEventListener("click", function () {
      copyText(getText()).then(function () {
        b.textContent = "Copied";
        b.classList.add("done");
        say("Copied " + name);
        window.setTimeout(function () { b.textContent = idle; b.classList.remove("done"); }, 1600);
      }, function () { say("Copy failed: select the text instead"); });
    });
  }

  // Copy buttons on code blocks: the text of the block's <pre>, or the button's data-copy.
  Array.prototype.forEach.call(document.querySelectorAll(".copy"), function (b) {
    var block = b.closest(".code");
    var pre = block ? block.querySelector("pre") : null;
    var text = b.getAttribute("data-copy") || (pre ? pre.textContent : "");
    if (!text) return;
    var name = block ? block.querySelector(".code-h span").textContent : "command";
    b.setAttribute("aria-label", "Copy " + name);
    b.hidden = false;
    wire(b, function () { return text; }, name);
  });

  // "Copy setup": the quickstart's command blocks below it, in order, joined by blank lines.
  // The text is read from the page, so it is exactly what the steps show (the README's lines).
  var setup = document.querySelector(".setup");
  if (setup) {
    var steps = function () {
      return Array.prototype.map.call(document.querySelectorAll(".qs .code:not(.out) pre"), function (p) {
        return p.textContent;
      }).join("\n\n") + "\n";
    };
    Array.prototype.forEach.call(setup.querySelectorAll(".copy-setup"), function (b) {
      wire(b, steps, "the setup");
    });
    setup.hidden = false;
  }

  // The hero terminal types itself once: each command and comment is revealed a character at a
  // time (a clip that opens one character per step), each output line appears after it. The text is in the
  // HTML from the start; this only reveals it. Off under reduced motion.
  var term = document.querySelector("pre.typed");
  var replay = document.querySelector(".replay");
  var supportsAnimate = term && typeof term.animate === "function";
  // When a line's animation ends, remove it: the line is then shown exactly as written, with
  // no clip left over (some engines stop stepped timing one step short of the end).
  function done(anim) {
    anim.addEventListener("finish", function () { anim.cancel(); });
  }
  function play() {
    var lines = term.querySelectorAll(".ln");
    var lineHeight = parseFloat(getComputedStyle(term).lineHeight) || 25;
    var t = 250;
    Array.prototype.forEach.call(lines, function (ln) {
      ln.getAnimations().forEach(function (a) { a.cancel(); });
      var kind = ln.getAttribute("data-k");
      // On phones a long line wraps over several rows: reveal it a row at a time (a clip that
      // opens downwards), since a character clip would sweep across every row at once.
      var rows = Math.round(ln.getBoundingClientRect().height / lineHeight);
      if ((kind === "cmd" || kind === "c") && rows > 1) {
        var rdur = rows * 320;
        // one keyframe per row, held until the next (step-end): the last keyframe is exactly
        // "fully open" in every engine (WebKit can stop a steps() timing one row short)
        var frames = [];
        for (var k = 0; k <= rows; k++) {
          frames.push({ offset: k / rows, easing: "step-end", clipPath: "inset(0 0 " + (100 - (100 * k) / rows) + "% 0)" });
        }
        done(ln.animate(frames, { duration: rdur, delay: t, fill: "both" }));
        t += rdur + (kind === "cmd" ? 380 : 180);
      } else if (kind === "cmd" || kind === "c") {
        var n = ln.textContent.length;
        var dur = n * (kind === "c" ? 10 : 26);
        // clip-path reveals one character per step and never changes layout
        done(ln.animate([{ clipPath: "inset(0 100% 0 0)" }, { clipPath: "inset(0 0 0 0)" }],
          { duration: dur, delay: t, easing: "steps(" + n + ", end)", fill: "both" }));
        t += dur + (kind === "cmd" ? 380 : 180);
      } else {
        // appears in one step: never partly transparent (full contrast at every moment)
        done(ln.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 1, delay: t, easing: "steps(1, end)", fill: "both" }));
        t += 260;
      }
    });
  }
  if (term && supportsAnimate && !reduceMotion) {
    play();
    if (replay) {
      replay.hidden = false;
      replay.addEventListener("click", play);
    }
  }

  // The sieve bars fill in one after another when they scroll into view (CSS does the
  // transition, and skips it under reduced motion).
  var sieve = document.querySelector(".sieve");
  if (sieve) {
    if ("IntersectionObserver" in window && !reduceMotion) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) { if (e.isIntersecting) { sieve.classList.add("in"); io.disconnect(); } });
      }, { threshold: 0.4 });
      io.observe(sieve);
    } else {
      sieve.classList.add("in");
    }
  }
  // "How it works": a dot (a change) moves along the arrows; the box it reaches lights up. One
  // cycle is about 8 s with a pause. It runs only while the diagram is on screen and the tab is
  // visible, and not at all under reduced motion (the static diagram stays). The diagram is
  // hidden below 1000px, where it never intersects, so it never runs there.
  var loop = document.querySelector(".diagram svg.loop");
  if (loop && !reduceMotion && window.requestAnimationFrame && "IntersectionObserver" in window) {
    var fig = loop.parentNode;
    var dot = loop.querySelector(".d-dot");
    var note = loop.querySelector(".fb");
    var box = function (n) { return loop.querySelector('[data-node="' + n + '"]'); };
    var arrow = function (id) { return loop.querySelector("#" + id); };
    // the box dwells and the arrow trips, in order (ms)
    var steps = [
      { box: "change", ms: 600 }, { path: "dg-a1", ms: 450 }, { box: "select", ms: 750 },
      { path: "dg-a2", ms: 450, note: true }, { box: "run", ms: 750 }, { path: "dg-a3", ms: 450 },
      { box: "record", ms: 750 }, { path: "dg-a4", ms: 1300 }, { box: "server", ms: 750 },
      { path: "dg-a5", ms: 700 }, { box: "select", ms: 750 }, { pause: true, ms: 1400 }
    ];
    var total = 0, noteFrom = 0;
    steps.forEach(function (st) { if (st.note) noteFrom = total; st.at = total; total += st.ms; });
    var noteTo = noteFrom + 1100;
    var boxes = loop.querySelectorAll(".d-box");
    var lit = null;
    var render = function (t) {
      var st = steps[steps.length - 1];
      for (var i = 0; i < steps.length; i++) { if (t < steps[i].at + steps[i].ms) { st = steps[i]; break; } }
      var want = st.box ? box(st.box) : null;
      if (want !== lit) {
        Array.prototype.forEach.call(boxes, function (b) { b.classList.toggle("on", b === want); });
        lit = want;
      }
      note.classList.toggle("on", t >= noteFrom && t < noteTo);
      if (st.path) {
        var a = arrow(st.path), len = a.getTotalLength();
        var x = (t - st.at) / st.ms, eased = 0.5 - 0.5 * Math.cos(Math.PI * x);
        var pt = a.getPointAtLength(len * eased);
        dot.setAttribute("cx", pt.x.toFixed(2));
        dot.setAttribute("cy", pt.y.toFixed(2));
        dot.classList.add("show");
      } else {
        dot.classList.remove("show");
      }
    };
    var visible = false, elapsed = 0, last = null, ticking = false;
    var frame = function (now) {
      if (!visible || document.hidden) { ticking = false; last = null; return; }
      if (last !== null) elapsed = (elapsed + Math.min(now - last, 100)) % total;
      last = now;
      render(elapsed);
      window.requestAnimationFrame(frame);
    };
    var wake = function () {
      if (visible && !document.hidden && !ticking) { ticking = true; window.requestAnimationFrame(frame); }
    };
    fig.classList.add("anim");
    new IntersectionObserver(function (entries) {
      visible = entries[0].isIntersecting;
      wake();
    }, { threshold: 0.3 }).observe(fig);
    document.addEventListener("visibilitychange", wake);
  }
})();
