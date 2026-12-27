/* ==========================================================================
   BKT · Zhucheng Bokang Machinery Co., Ltd.
   Lightweight progressive enhancement — zero dependencies
   ========================================================================== */
(function () {
  "use strict";

  var root = document.documentElement;
  var isZh = (root.getAttribute("lang") || "").indexOf("zh") === 0;
  var prefersReduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Theme toggle (light default, persists in localStorage)
  var themeBtn = document.querySelector(".theme-toggle");
  var themeColor = document.querySelector('meta[name="theme-color"]');
  function syncThemeBtn(theme) {
    if (themeColor) themeColor.setAttribute("content", theme === "dark" ? "#0d1219" : "#f7f9fc");
    if (!themeBtn) return;
    var isDark = theme === "dark";
    themeBtn.setAttribute("aria-pressed", String(isDark));
    var label = isZh
      ? (isDark ? "切换为明亮模式" : "切换为深色模式")
      : (isDark ? "Switch to light mode" : "Switch to dark mode");
    themeBtn.setAttribute("aria-label", label);
    themeBtn.setAttribute("title", label);
  }
  syncThemeBtn(root.getAttribute("data-theme") || "light");
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      var apply = function () {
        root.setAttribute("data-theme", next);
        syncThemeBtn(next);
      };
      try {
        localStorage.setItem("bkt-theme", next);
      } catch (e) {}
      if (document.startViewTransition && !prefersReduced) document.startViewTransition(apply);
      else apply();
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
    var setMenu = function (open) {
      menuToggle.setAttribute("aria-expanded", String(open));
      mobileNav.classList.toggle("is-open", open);
      document.body.style.overflow = open ? "hidden" : "";
    };
    menuToggle.addEventListener("click", function () {
      setMenu(menuToggle.getAttribute("aria-expanded") !== "true");
    });
    mobileNav.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () { setMenu(false); });
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && mobileNav.classList.contains("is-open")) {
        setMenu(false);
        menuToggle.focus();
      }
    });
    // Rotating or widening past the breakpoint hides the drawer, so release the scroll lock too
    window.matchMedia("(min-width: 861px)").addEventListener("change", function (e) {
      if (e.matches) setMenu(false);
    });
  }

  // Scroll-triggered reveals (fallback visible if JS off or IO unavailable)
  var revealEls = document.querySelectorAll("[data-reveal]");
  if (!prefersReduced && "IntersectionObserver" in window && revealEls.length > 0) {
    root.classList.add("js-anim");
    // Once an element has arrived, drop its entrance delay so hover feedback is immediate
    var show = function (el) {
      if (el.classList.contains("is-visible")) return;
      el.classList.add("is-visible");
      setTimeout(function () {
        el.classList.add("is-settled");
      }, 560 + (parseInt(el.getAttribute("data-delay"), 10) || 0));
    };
    var io = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            show(entry.target);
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
          show(el);
        }
      });
    }, 180);
  }

  // Interactive 5-stage production line blueprint (home page, EN + ZH)
  var stageDataEn = {
    forming: {
      text: "CXJ100 / CXJ400 / CXJ600 form nuggets, burger patties, hash browns and seafood shapes with 140–600 mm belt widths and product thickness up to 40 mm on CXJ600 and 25 mm on CXJ100 and CXJ400.",
      href: "/equipment/forming-machines/",
      label: "Explore CXJ Forming →"
    },
    predust: {
      text: "SFJ200 / SFJ300 / SFJ400 / SFJ600 apply a thin base flour layer (200–600 mm belt width, 1.4–4.4 kW) with air blow-off to anchor liquid batter evenly, and recirculate excess flour back to the hopper.",
      href: "/equipment/coating-machines/#preduster",
      label: "View SFJ Predusters →"
    },
    batter: {
      text: "NJJ200 / NJJ300 / NJJ400 / NJJ600 wet-coat products in tempura or standard liquid batter using dipping or curtain transfer (3–15 m/min VFD speed).",
      href: "/equipment/coating-machines/#batter",
      label: "View NJJ Battering →"
    },
    breading: {
      text: "SXJ300 / SXJ400 / SXJ600 apply fine and other free-flowing dry crumbs evenly and recycle the excess to reduce waste. For Panko, we recommend the XXJ belt type breader.",
      href: "/equipment/coating-machines/#breading",
      label: "View SXJ Breading →"
    },
    frying: {
      text: "BKL Series continuous fryers use oil-water separation, automatic slag scraping and 15 s–15 min residence control with electric or thermal-oil heating.",
      href: "/equipment/frying-cooking/",
      label: "Explore BKL Fryers →"
    }
  };

  var stageDataZh = {
    forming: {
      text: "CXJ100 / CXJ400 / CXJ600 可加工鸡块、汉堡肉饼、薯饼及海鲜造型，标准网带宽度 140–600 mm，CXJ600 成型厚度最大 40 mm，CXJ100 和 CXJ400 最大 25 mm。",
      href: "/zh/equipment/forming-machines/",
      label: "查看 CXJ 成型机 →"
    },
    predust: {
      text: "SFJ200 / SFJ300 / SFJ400 / SFJ600 均匀涂覆底层预粉（网带 200–600 mm，功率 1.4–4.4 kW），并配吹粉装置提升后续上浆附着力，余粉自动循环回料斗。",
      href: "/zh/equipment/coating-machines/#preduster",
      label: "查看 SFJ 预粉机 →"
    },
    batter: {
      text: "NJJ200 / NJJ300 / NJJ400 / NJJ600 适用于标准浆与天妇罗浆液涂覆，变频速度 3–15 m/min，支持浸泡与幕帘式上浆衔接。",
      href: "/zh/equipment/coating-machines/#batter",
      label: "查看 NJJ 上浆机 →"
    },
    breading: {
      text: "SXJ300 / SXJ400 / SXJ600 均匀裹涂细粉和其他流动性好的干面包糠，并回收余糠减少浪费。日式面包糠建议选 XXJ 皮带裹粉机。",
      href: "/zh/equipment/coating-machines/#breading",
      label: "查看 SXJ 裹粉/上糠机 →"
    },
    frying: {
      text: "BKL 系列连续油炸机采用油水分离除渣与自动刮渣结构，油炸时间 15 秒–15 分钟变频可调，支持电加热或导热油加热。",
      href: "/zh/equipment/frying-cooking/",
      label: "查看 BKL 连续油炸机 →"
    }
  };

  var stageData = isZh ? stageDataZh : stageDataEn;

  var stageBtns = document.querySelectorAll(".stage-btn[data-stage]");
  var bpNodes = document.querySelectorAll(".bp-node[data-stage]");
  var detailText = document.querySelector("[data-stage-text]");
  var detailLink = document.querySelector("[data-stage-link]");
  var detailBar = document.querySelector(".stage-detail-bar");

  function selectStage(key) {
    var info = stageData[key];
    if (!info) return;
    if (detailBar && detailText && detailText.textContent !== info.text) {
      detailBar.classList.remove("is-switching");
      void detailBar.offsetWidth; // restart the fade
      detailBar.classList.add("is-switching");
    }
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
        var tbody = filterRows[0].parentNode;
        tbody.classList.remove("is-filtering");
        void tbody.offsetWidth;
        tbody.classList.add("is-filtering");
        updateScrollers();
      });
    });
  }

  // Contents list: mark the section being read
  var tocLinks = [].slice.call(document.querySelectorAll('.toc-list a[href^="#"]'));
  var tocTargets = tocLinks.map(function (a) {
    return document.getElementById(a.getAttribute("href").slice(1));
  });
  if (tocLinks.length > 0 && tocTargets.every(Boolean)) {
    var currentToc = -1;
    var markToc = function () {
      var line = window.innerHeight * 0.32;
      var idx = 0;
      tocTargets.forEach(function (t, i) {
        if (t.getBoundingClientRect().top <= line) idx = i;
      });
      if (window.innerHeight + window.scrollY >= root.scrollHeight - 4) idx = tocTargets.length - 1;
      if (idx === currentToc) return;
      currentToc = idx;
      tocLinks.forEach(function (a, i) {
        a.classList.toggle("is-current", i === idx);
        if (i === idx) a.setAttribute("aria-current", "true");
        else a.removeAttribute("aria-current");
      });
    };
    window.addEventListener("scroll", markToc, { passive: true });
    markToc();
  }

  // Wide tables and the line diagram: fade the cut edge and allow keyboard scrolling while there is more to see
  var scrollers = [].slice.call(document.querySelectorAll(".table-wrap, .blueprint-svg-wrap"));
  function updateScrollers() {
    scrollers.forEach(function (el) {
      var more = el.scrollWidth - el.clientWidth;
      el.classList.toggle("is-scrollable", more > 2);
      el.classList.toggle("at-end", el.scrollLeft >= more - 2);
      if (!el.classList.contains("table-wrap")) return;
      if (more > 2) {
        el.setAttribute("tabindex", "0");
        el.setAttribute("role", "region");
        el.setAttribute("aria-label", isZh ? "可左右滑动的参数表" : "Scrollable specification table");
      } else {
        ["tabindex", "role", "aria-label"].forEach(function (a) { el.removeAttribute(a); });
      }
    });
  }
  scrollers.forEach(function (el) {
    el.addEventListener("scroll", updateScrollers, { passive: true });
  });
  window.addEventListener("resize", updateScrollers);
  window.addEventListener("load", updateScrollers);
  updateScrollers();

  // Copy buttons for the e-mail address and phone number (contact page)
  if (navigator.clipboard) {
    document.querySelectorAll("[data-copy]").forEach(function (el) {
      var foot = el.parentNode.querySelector(".card-foot");
      if (!foot) return;
      var value = el.textContent.trim();
      var idle = isZh ? "复制" : "Copy";
      var btn = document.createElement("button");
      var timer;
      btn.type = "button";
      btn.className = "copy-btn";
      btn.textContent = idle;
      btn.setAttribute("aria-label", idle + " " + value);
      btn.setAttribute("aria-live", "polite");
      btn.addEventListener("click", function () {
        navigator.clipboard.writeText(value).then(function () {
          btn.textContent = isZh ? "已复制" : "Copied";
          btn.setAttribute("aria-label", btn.textContent + " " + value);
          btn.classList.add("is-done");
          clearTimeout(timer);
          timer = setTimeout(function () {
            btn.textContent = idle;
            btn.setAttribute("aria-label", idle + " " + value);
            btn.classList.remove("is-done");
          }, 1800);
        }, function () {});
      });
      foot.appendChild(btn);
    });
  }
})();
