/* Animated coated-food line on the home pages. Geometry and the still frame come from
   scripts/line_diagram.py; one clock drives every part so the machines stay in step. */
(function () {
  "use strict";

  var svg = document.querySelector(".blueprint-svg[data-line]");
  if (!svg || !window.requestAnimationFrame) return;

  var cfg = JSON.parse(svg.getAttribute("data-line"));
  var isZh = (document.documentElement.lang || "").indexOf("zh") === 0;
  var speed = cfg.pitch / cfg.cycle;

  // Mold-plate stroke, as fractions of one cycle
  var FILL_END = 0.3, OUT_FROM = 0.33, OUT_TO = 0.51, PUNCH_FROM = 0.53, RELEASE = 0.58,
      LAND = 0.64, PUNCH_UP = 0.68, BACK_FROM = 0.72, BACK_TO = 0.94;

  function each(sel, fn) { return Array.prototype.map.call(svg.querySelectorAll(sel), fn); }
  function nums(el, name) { return el.getAttribute(name).split(",").map(Number); }
  function frac(v) { return v - Math.floor(v); }
  function clamp(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
  function ramp(v, a, b) { return clamp((v - a) / (b - a)); }
  function ease(v) { return v * v * (3 - 2 * v); }

  function beltY(x) {
    var b = cfg.belt;
    for (var i = 1; i < b.length; i++) {
      if (x <= b[i][0]) {
        return b[i - 1][1] + (b[i][1] - b[i - 1][1]) * Math.max(0, (x - b[i - 1][0]) / (b[i][0] - b[i - 1][0]));
      }
    }
    return cfg.beltY;
  }

  var flows = each("[data-flow]", function (el) { var v = nums(el, "data-flow"); return { el: el, speed: v[0], period: v[1] }; });
  var spins = each("[data-spin]", function (el) { return { el: el, speed: +el.getAttribute("data-spin") }; });
  var slides = each("[data-slide]", function (el) { var v = nums(el, "data-slide"); return { el: el, dx: v[0], dy: v[1], dur: v[2] }; });
  var coats = each("[data-coat]", function (el) {
    var name = el.getAttribute("data-coat");
    return {
      zone: cfg.zones[name],
      items: Array.prototype.map.call(el.children, function (g) { return { el: g, fried: g.querySelector(".bp-fried") }; })
    };
  });
  var clouds = each("[data-particles]", function (el) {
    var v = el.getAttribute("data-particles").split(",");
    return { mode: v[0], x0: +v[1], x1: +v[2], y0: +v[3], y1: +v[4], dur: +v[5], dots: Array.prototype.slice.call(el.children) };
  });
  var plate = svg.querySelector("[data-plate]");
  var plateAt = nums(plate, "data-plate"); // fill x, knock-out x, y
  var cavity = svg.querySelector("[data-cavity]");
  var punch = svg.querySelector("[data-punch]");
  var travel = +punch.getAttribute("data-punch");
  var falling = svg.querySelector("[data-falling]");
  var underside = +falling.getAttribute("data-falling");
  var gauge = svg.querySelector("[data-gauge]");
  var gaugeAt = nums(gauge, "data-gauge").join(" ");

  function drawFormer(c) {
    var out = ease(ramp(c, OUT_FROM, OUT_TO)) - ease(ramp(c, BACK_FROM, BACK_TO));
    plate.setAttribute("transform", "translate(" + (plateAt[0] + (plateAt[1] - plateAt[0]) * out).toFixed(2) + " " + plateAt[2] + ")");
    var down = ease(ramp(c, PUNCH_FROM, RELEASE)) - ease(ramp(c, RELEASE + 0.02, PUNCH_UP));
    punch.setAttribute("transform", "translate(0 " + (travel * down).toFixed(2) + ")");
    // The cavity fills from above, then empties into the knock-out cup's path
    var fill = c < PUNCH_FROM ? ease(ramp(c, 0, FILL_END)) : 0;
    cavity.setAttribute("transform", "scale(1 " + fill.toFixed(3) + ")");
    var y = null;
    if (c >= PUNCH_FROM && c < RELEASE) y = underside + 8 * down;
    else if (c >= RELEASE && c < LAND) { var f = ramp(c, RELEASE, LAND); y = underside + 8 + (cfg.beltY - underside - 8) * f * f; }
    falling.setAttribute("opacity", y === null ? 0 : 1);
    if (y !== null) falling.setAttribute("transform", "translate(0 " + y.toFixed(2) + ")");
    var press = ease(ramp(c, 0, FILL_END)) - ease(ramp(c, FILL_END, OUT_TO));
    gauge.setAttribute("transform", "rotate(" + (-48 + 96 * press).toFixed(1) + " " + gaugeAt + ")");
  }

  function drawProducts(t) {
    var phase = frac(t / cfg.cycle - LAND);
    coats.forEach(function (coat) {
      var first = Math.max(0, Math.ceil((coat.zone[0] - 14 - cfg.dropX) / cfg.pitch - phase));
      coat.items.forEach(function (item, i) {
        var x = cfg.dropX + cfg.pitch * (first + i + phase);
        var a = beltY(x - 8), b = beltY(x + 8);
        var squash = x - cfg.dropX < 5 ? 1 - 0.2 * Math.sin(Math.PI * (x - cfg.dropX) / 5) : 1;
        item.el.setAttribute("transform", "translate(" + x.toFixed(2) + " " + ((a + b) / 2).toFixed(2) + ") rotate(" +
          (Math.atan2(b - a, 16) * 57.2958).toFixed(2) + ")" + (squash < 1 ? " scale(1 " + squash.toFixed(3) + ")" : ""));
        if (item.fried) {
          item.fried.setAttribute("opacity", ramp(x, cfg.fry[0], cfg.fry[1]).toFixed(3));
          item.el.setAttribute("opacity", (1 - ramp(x, cfg.endX - 24, cfg.endX - 6)).toFixed(3));
        }
      });
    });
  }

  function drawParticles(t) {
    clouds.forEach(function (c) {
      c.dots.forEach(function (dot, i) {
        var run = t / c.dur + i * 0.618, p = frac(run);
        var u = frac(Math.sin((i + 1) * 12.9898 + Math.floor(run) * 78.233) * 43758.5453);
        u = u < 0 ? u + 1 : u;
        var e = c.mode === "fall" ? 0.35 * p + 0.65 * p * p : p;
        var sway = c.mode === "rise" ? Math.sin(t * 5 + i * 2) * 0.9 : 0;
        dot.setAttribute("cx", (c.x0 + (c.x1 - c.x0) * u + sway).toFixed(2));
        dot.setAttribute("cy", (c.y0 + (c.y1 - c.y0) * e).toFixed(2));
        dot.setAttribute("opacity", clamp(Math.min(p, 1 - p) * 8).toFixed(2));
      });
    });
  }

  function draw(t) {
    flows.forEach(function (f) { f.el.setAttribute("stroke-dashoffset", (-(t * f.speed) % f.period).toFixed(2)); });
    spins.forEach(function (s) { s.el.setAttribute("transform", "rotate(" + ((t * s.speed) % 360).toFixed(1) + ")"); });
    slides.forEach(function (s) {
      var p = frac(t / s.dur);
      s.el.setAttribute("transform", "translate(" + (s.dx * p).toFixed(2) + " " + (s.dy * p).toFixed(2) + ")");
    });
    drawFormer(frac(t / cfg.cycle));
    drawProducts(t);
    drawParticles(t);
  }

  // Run only while the reader wants it, the tab is visible and the diagram is on screen
  var clock = 0, last = 0, frame = 0, onScreen = true;
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var wanted = !reduce;

  function tick(now) {
    clock += Math.min(0.05, (now - last) / 1000);
    last = now;
    draw(clock);
    frame = requestAnimationFrame(tick);
  }
  function sync() {
    var run = wanted && onScreen && !document.hidden;
    if (run && !frame) { last = performance.now(); frame = requestAnimationFrame(tick); }
    else if (!run && frame) { cancelAnimationFrame(frame); frame = 0; }
  }

  var top = document.querySelector(".blueprint-top");
  if (top) {
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "bp-toggle";
    var label = function () {
      btn.textContent = wanted ? (isZh ? "暂停动画" : "Pause") : (isZh ? "播放动画" : "Play");
    };
    btn.addEventListener("click", function () { wanted = !wanted; label(); sync(); });
    label();
    top.appendChild(btn);
  }
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(function (entries) {
      onScreen = entries[entries.length - 1].isIntersecting;
      sync();
    }).observe(svg);
  }
  document.addEventListener("visibilitychange", sync);

  // On narrow screens the diagram scrolls sideways: bring the chosen machine into view
  var wrap = svg.parentNode;
  Array.prototype.forEach.call(document.querySelectorAll(".stage-btn[data-stage]"), function (b, i) {
    b.addEventListener("click", function () {
      if (wrap.scrollWidth <= wrap.clientWidth) return;
      var card = svg.querySelectorAll(".bp-card")[i].getBoundingClientRect(), box = wrap.getBoundingClientRect();
      wrap.scrollTo({ left: wrap.scrollLeft + card.left - box.left - (box.width - card.width) / 2, behavior: reduce ? "auto" : "smooth" });
    });
  });

  sync();
})();
