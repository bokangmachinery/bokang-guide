/* ==========================================================================
   BKT · Zhucheng Bokang Machinery Co., Ltd.
   Lightweight progressive enhancement — zero dependencies
   ========================================================================== */
(function () {
  "use strict";

  var root = document.documentElement;
  var prefersReduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Theme toggle (light default, persists in localStorage)
  var themeBtn = document.querySelector(".theme-toggle");
  function syncThemeBtn(theme) {
    if (!themeBtn) return;
    var isDark = theme === "dark";
    themeBtn.setAttribute("aria-pressed", String(isDark));
    themeBtn.setAttribute("aria-label", isDark ? "Switch to light mode" : "Switch to dark mode");
    themeBtn.setAttribute("title", isDark ? "Switch to light mode" : "Switch to dark mode");
  }
  syncThemeBtn(root.getAttribute("data-theme") || "light");
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try {
        localStorage.setItem("bkt-theme", next);
      } catch (e) {}
      syncThemeBtn(next);
    });
  }

  // Header scroll state + reading progress bar
  var header = document.querySelector(".site-header");
  var progressBar = document.querySelector(".progress-bar");

  function onScroll() {
    var y = window.scrollY || window.pageYOffset || 0;
    if (header) {
      header.classList.toggle("is-scrolled", y > 18);
    }
    if (progressBar) {
      var docHeight = root.scrollHeight - window.innerHeight;
      var ratio = docHeight > 0 ? Math.min(1, Math.max(0, y / docHeight)) : 0;
      progressBar.style.transform = "scaleX(" + ratio.toFixed(4) + ")";
    }
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // Mobile navigation drawer
  var menuToggle = document.querySelector(".menu-toggle");
  var mobileNav = document.querySelector(".mobile-nav");
  if (menuToggle && mobileNav) {
    menuToggle.addEventListener("click", function () {
      var expanded = menuToggle.getAttribute("aria-expanded") === "true";
      menuToggle.setAttribute("aria-expanded", String(!expanded));
      mobileNav.classList.toggle("is-open", !expanded);
      document.body.style.overflow = expanded ? "" : "hidden";
    });
    mobileNav.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () {
        menuToggle.setAttribute("aria-expanded", "false");
        mobileNav.classList.remove("is-open");
        document.body.style.overflow = "";
      });
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && mobileNav.classList.contains("is-open")) {
        menuToggle.setAttribute("aria-expanded", "false");
        mobileNav.classList.remove("is-open");
        document.body.style.overflow = "";
      }
    });
  }

  // Scroll-triggered reveals (fallback visible if JS off or IO unavailable)
  var revealEls = document.querySelectorAll("[data-reveal]");
  if (!prefersReduced && "IntersectionObserver" in window && revealEls.length > 0) {
    root.classList.add("js-anim");
    var io = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: "0px 0px -40px 0px" }
    );
    revealEls.forEach(function (el) {
      var delay = el.getAttribute("data-delay");
      if (delay) {
        el.style.setProperty("--reveal-delay", delay + "ms");
      }
      io.observe(el);
    });
    // Safety net for tall elements already near top
    setTimeout(function () {
      revealEls.forEach(function (el) {
        var r = el.getBoundingClientRect();
        if (r.top < window.innerHeight * 0.98) {
          el.classList.add("is-visible");
        }
      });
    }, 180);
  }

  // Interactive 5-stage production line blueprint (home page)
  var stageData = {
    forming: {
      text: "CXJ100 / CXJ400 / CXJ600 form nuggets, burger patties, hash browns and seafood shapes with 100–600 mm belt widths and adjustable 6–40 mm thickness.",
      href: "/equipment/forming-machines/",
      label: "Explore CXJ Forming →"
    },
    predust: {
      text: "SFJ200 / SFJ300 / SFJ400 / SFJ600 apply a thin base flour layer (200–600 mm belt width, 1.4–4.4 kW) with air blow-off to anchor liquid batter evenly.",
      href: "/equipment/coating-machines/#preduster",
      label: "View SFJ Predusters →"
    },
    batter: {
      text: "NJJ200 / NJJ300 / NJJ400 / NJJ600 wet-coat products in tempura or standard liquid batter using dipping or curtain transfer (3–15 m/min VFD speed).",
      href: "/equipment/coating-machines/#batter",
      label: "View NJJ Battering →"
    },
    breading: {
      text: "SXJ300 / SXJ400 / SXJ600-I apply free-flowing crumbs or Panko evenly with integrated recycling to minimize crumb breakage and line waste.",
      href: "/equipment/coating-machines/#breading",
      label: "View SXJ Breading →"
    },
    frying: {
      text: "BKL Series continuous fryers use oil-water separation, automatic slag scraping and 15 s–15 min residence control with electric, gas or steam heating.",
      href: "/equipment/frying-cooking/",
      label: "Explore BKL Fryers →"
    }
  };

  var stageBtns = document.querySelectorAll(".stage-btn[data-stage]");
  var bpNodes = document.querySelectorAll(".bp-node[data-stage]");
  var detailText = document.querySelector("[data-stage-text]");
  var detailLink = document.querySelector("[data-stage-link]");

  function selectStage(key) {
    var info = stageData[key];
    if (!info) return;
    stageBtns.forEach(function (btn) {
      var active = btn.getAttribute("data-stage") === key;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", String(active));
    });
    bpNodes.forEach(function (node) {
      node.classList.toggle("is-active", node.getAttribute("data-stage") === key);
    });
    if (detailText) detailText.textContent = info.text;
    if (detailLink) {
      detailLink.setAttribute("href", info.href);
      detailLink.textContent = info.label;
    }
  }

  stageBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      selectStage(btn.getAttribute("data-stage"));
    });
  });

  bpNodes.forEach(function (node) {
    node.addEventListener("click", function () {
      selectStage(node.getAttribute("data-stage"));
    });
  });

  // Equipment spec table filter tabs
  var filterBtns = document.querySelectorAll(".filter-btn[data-filter]");
  var filterRows = document.querySelectorAll("tr[data-category]");
  if (filterBtns.length > 0 && filterRows.length > 0) {
    filterBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var cat = btn.getAttribute("data-filter");
        filterBtns.forEach(function (b) {
          var isAct = b === btn;
          b.classList.toggle("is-active", isAct);
          b.setAttribute("aria-pressed", String(isAct));
        });
        filterRows.forEach(function (row) {
          var rowCat = row.getAttribute("data-category");
          row.classList.toggle("is-hidden", cat !== "all" && rowCat !== cat);
        });
      });
    });
  }
})();
