// Deck chrome for the `waveparticle` theme, configured by `window.WAVEPARTICLE`
// (written by waveparticle.lua):
//
//   modeLine        Emacs-style status line replacing the footer:
//                     ■ Talk title ┊ §2 Section        ◀ prev ┊ ↩ Contents ┊ next ▶   12/40
//   sectionNav      add the ◀ prev | ↩ Contents | next ▶ links
//   sectionNumbers  §2 on section slides, §2.3 above slide titles
//   shortTitle      label for the mode-line (else footer text, else title)
//   modeLineCat     the logo rides along the mode-line as progress (default true)
//   logo            image for the title slide and `{.closing}` slides
//
// Sections are level-1 heading slides (`# Title`) and `{.section-slide}` slides.
(function () {
  "use strict";

  var cfg = window.WAVEPARTICLE || {};
  var isPrint = /print-pdf/.test(window.location.search);

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text != null) node.textContent = text;
    return node;
  }

  function init() {
    var Reveal = window.Reveal;
    var reveal = document.querySelector(".reveal");
    if (!Reveal || !reveal) return;

    var slides = Reveal.getSlides();
    var isTitle = function (s) { return s.matches("#title-slide, .quarto-title-block"); };
    var isQuiet = function (s) { return isTitle(s) || s.matches(".closing"); };
    var isToc = function (s) { return s.matches("#TOC"); };
    var sections = slides.filter(function (s) {
      return s.matches(".slide.level1, .slide.section-slide") && !isToc(s);
    });

    function heading(slide) {
      return slide.querySelector(":scope > h1, :scope > h2");
    }

    function title(slide) {
      var h = heading(slide);
      return (h && h.textContent.trim()) || slide.id || "Section";
    }

    // Index (into `sections`) of the section containing `slide`, or -1.
    function sectionOf(slide) {
      var pos = slides.indexOf(slide);
      var k = -1;
      sections.forEach(function (s, j) {
        if (slides.indexOf(s) <= pos) k = j;
      });
      return k;
    }

    // ---- Logo ----------------------------------------------------------------
    if (cfg.logo) {
      var addLogo = function (slide, cls, before) {
        if (!slide || slide.querySelector(".wp-logo")) return;
        var img = el("img", "wp-logo " + cls);
        img.src = cfg.logo;
        img.alt = "";
        slide.insertBefore(img, before || null);
      };
      var titleBlock = document.querySelector(".quarto-title-block, #title-slide");
      addLogo(titleBlock, "wp-logo-title");
      if (titleBlock) titleBlock.classList.add("has-wp-logo");
      slides.forEach(function (s) {
        if (s.matches(".closing")) addLogo(s, "wp-logo-closing", s.firstElementChild);
      });
    }

    // ---- Title wave ------------------------------------------------------------
    // Drawn as inline SVG (not a CSS mask) so it renders the same in every
    // browser and in print: 2.5 smooth waves, starting and ending on the axis.
    var deckTitle = document.querySelector(".quarto-title-block .title, #title-slide .title");
    if (cfg.titleMotif !== "bar" && deckTitle && !document.querySelector(".wp-title-wave")) {
      var NS = "http://www.w3.org/2000/svg";
      var wave = document.createElementNS(NS, "svg");
      wave.setAttribute("class", "wp-title-wave");
      wave.setAttribute("viewBox", "0 0 140 18");
      wave.setAttribute("aria-hidden", "true");
      var path = document.createElementNS(NS, "path");
      path.setAttribute("d", "M3 9 Q 16.4 -1.5 29.8 9 T 56.6 9 T 83.4 9 T 110.2 9 T 137 9");
      path.setAttribute("fill", "none");
      path.setAttribute("stroke", "currentColor");
      path.setAttribute("stroke-width", "3.6");
      path.setAttribute("stroke-linecap", "round");
      path.setAttribute("stroke-linejoin", "round");
      wave.appendChild(path);
      deckTitle.parentNode.insertBefore(wave, deckTitle);
    }

    // ---- Contents slide (`toc: true`) ------------------------------------------
    // Rebuild Quarto's list from the theme's own sections, so it matches the
    // section numerals and mode-line, includes `{.section-slide}` sections, and
    // shows each section's one-line description (the text under its heading).
    var tocNav = reveal.querySelector(".slides section#TOC nav[role='doc-toc']");
    if (tocNav && sections.length && !tocNav.querySelector(".wp-toc")) {
      var list = el("ol", "wp-toc" + (sections.length > 8 ? " is-long" : "") +
                          (cfg.sectionNumbers ? "" : " no-numbers"));
      sections.forEach(function (section, k) {
        var item = el("li", "wp-toc-item");
        var a = el("a", "wp-toc-link");
        // Reveal handles in-slide links itself, and a bare "#" means "go to the
        // first slide", so give id-less sections an id to link to.
        if (!section.id) section.id = "wp-section-" + (k + 1);
        a.href = "#/" + section.id;
        a.addEventListener("click", function (event) {
          event.preventDefault();
          var idx = Reveal.getIndices(section);
          Reveal.slide(idx.h, idx.v);
        });
        if (cfg.sectionNumbers) {
          a.appendChild(el("span", "wp-toc-num", (k + 1 < 10 ? "0" : "") + (k + 1)));
        }
        var text = el("span", "wp-toc-text");
        text.appendChild(el("span", "wp-toc-title", title(section)));
        var blurb = section.querySelector(":scope > p");
        if (blurb && blurb.textContent.trim()) {
          text.appendChild(el("span", "wp-toc-desc", blurb.textContent.trim()));
        }
        a.appendChild(text);
        item.appendChild(a);
        list.appendChild(item);
      });
      var quartoList = tocNav.querySelector(":scope > ul");
      if (quartoList) quartoList.replaceWith(list);
      else tocNav.appendChild(list);
    }

    // ---- Code-block language labels ----------------------------------------------
    var notLang = ["sourceCode", "code-with-copy", "number-lines", "code-annotation-code", "numberSource"];
    reveal.querySelectorAll("pre.sourceCode").forEach(function (pre) {
      if (pre.dataset.wpLang) return;
      var lang = Array.prototype.find.call(pre.classList, function (c) { return notLang.indexOf(c) < 0; });
      if (lang) pre.dataset.wpLang = lang;
    });

    // ---- Author background colours -------------------------------------------
    // `## Title {background-color="#e3eefb"}` keeps its colour in light mode and
    // becomes a dark tint of it in dark mode (see waveparticle.scss).
    slides.forEach(function (slide) {
      var color = slide.getAttribute("data-background-color");
      if (!color || slide.hasAttribute("data-background-image") ||
          slide.hasAttribute("data-background-video") || slide.hasAttribute("data-background-iframe")) return;
      var bg = Reveal.getSlideBackground(slide);
      if (!bg) return;
      bg.setAttribute("data-wp-tint", "");
      bg.style.setProperty("--wp-tint", color);
    });

    // ---- Section numbers ---------------------------------------------------
    if (cfg.sectionNumbers) {
      var counters = sections.map(function () { return 0; });
      slides.forEach(function (slide) {
        if (isQuiet(slide) || isToc(slide) || slide.querySelector(".wp-number")) return;
        var k = sectionOf(slide);
        if (k < 0) return;
        var h = heading(slide);
        if (!h || !h.textContent.trim()) return;
        var label;
        if (slide === sections[k]) {
          // Chapter-opener numeral, set large and faded beside the title.
          label = el("div", "wp-number wp-number-section", (k + 1 < 10 ? "0" : "") + (k + 1));
          slide.classList.add("has-wp-numeral");
        } else {
          counters[k] += 1;
          label = el("div", "wp-number wp-number-slide", "§" + (k + 1) + "." + counters[k]);
        }
        slide.insertBefore(label, h);
      });
    }

    var footer = reveal.querySelector(":scope > .footer");
    var titleEl = document.querySelector(".quarto-title-block .title, #title-slide .title");
    var label =
      cfg.shortTitle ||
      (footer && footer.textContent.trim()) ||
      (titleEl && titleEl.textContent.trim()) ||
      document.title;

    // ---- Printed footer (PDF export via ?print-pdf) ------------------------------
    // The live mode-line is a single fixed bar, which can't repeat on each PDF
    // page. Stamp every slide with its footer text now (print clones made for
    // fragments inherit it), then add a static footer to each page once
    // reveal.js has built the print layout.
    if (isPrint) {
      if (!cfg.modeLine) return;
      slides.forEach(function (slide, i) {
        slide.setAttribute("data-wp-page", (i + 1) + " / " + slides.length);
        if (isQuiet(slide)) return;
        var k = sectionOf(slide);
        var text = label;
        if (k >= 0) {
          text += "  \u250A  " + (cfg.sectionNumbers ? "\u00A7" + (k + 1) + " " : "") + title(sections[k]);
        }
        slide.setAttribute("data-wp-footer", text);
      });
      reveal.classList.add("has-print-footer");

      var addPrintFooters = function () {
        document.querySelectorAll(".reveal .pdf-page").forEach(function (page) {
          if (page.querySelector(".wp-print-footer")) return;
          var slide = page.querySelector("section[data-wp-page]");
          if (!slide) return;
          var foot = el("div", "wp-print-footer");
          var text = slide.getAttribute("data-wp-footer");
          var left = el("span", "pf-left");
          if (text) {
            left.appendChild(el("span", "ml-block", "\u25A0"));
            left.appendChild(el("span", "ml-label", text));
          }
          foot.appendChild(left);
          foot.appendChild(el("span", "pf-page", slide.getAttribute("data-wp-page")));
          page.appendChild(foot);
        });
      };
      Reveal.on("pdf-ready", addPrintFooters);
      addPrintFooters(); // in case the layout was already built
      return;
    }

    if (!(cfg.modeLine || cfg.sectionNav)) return;

    // ---- Mode-line -----------------------------------------------------------

    var bar = el("nav", "wp-modeline" + (cfg.modeLine ? "" : " nav-only"));
    bar.setAttribute("aria-label", "Slide status and section navigation");
    var left = el("div", "ml-left");
    var right = el("div", "ml-right");
    bar.appendChild(left);
    bar.appendChild(right);
    reveal.appendChild(bar);
    reveal.classList.add("has-modeline");

    var cat = null;
    if (cfg.modeLine && cfg.modeLineCat !== false && cfg.logo) {
      cat = el("img", "wp-logo wp-modeline-cat");
      cat.src = cfg.logo;
      cat.alt = "";
      bar.appendChild(cat);
      reveal.classList.add("has-modeline-cat");
    }

    function link(slide, text, cls) {
      var a = el("a", cls, text);
      a.href = slide.id ? "#/" + slide.id : "#";
      a.addEventListener("click", function (event) {
        event.preventDefault();
        var idx = Reveal.getIndices(slide);
        Reveal.slide(idx.h, idx.v);
      });
      return a;
    }

    function sep() {
      return el("span", "ml-sep", "┊"); // ┊
    }

    function build() {
      var current = Reveal.getCurrentSlide();
      bar.classList.toggle("is-hidden", isQuiet(current));
      var k = sectionOf(current);

      left.replaceChildren();
      if (cfg.modeLine) {
        left.appendChild(el("span", "ml-block", "■")); // ■
        left.appendChild(el("span", "ml-label", label));
        if (k >= 0) {
          left.appendChild(sep());
          var prefix = cfg.sectionNumbers ? "§" + (k + 1) + " " : "";
          left.appendChild(el("span", "ml-section", prefix + title(sections[k])));
        }
      }

      right.replaceChildren();
      if (cfg.sectionNav) {
        var toc = document.querySelector(".reveal .slides section#TOC");
        var prev = k > 0 ? sections[k - 1] : null;
        var next = k + 1 < sections.length ? sections[k + 1] : null;
        var parts = [];
        if (prev) parts.push(link(prev, "◀ " + title(prev), "nav-prev"));
        if (toc) parts.push(link(toc, "↩ Contents", "nav-home"));
        if (next) parts.push(link(next, title(next) + " ▶", "nav-next"));
        parts.forEach(function (node, i) {
          if (i > 0) right.appendChild(sep());
          right.appendChild(node);
        });
      }

      // The cat rides along the top of the mode-line as the talk progresses
      // (after Emacs's nyan-mode).
      if (cat) {
        var last = Math.max(slides.length - 1, 1);
        cat.style.setProperty("--wp-progress", String(slides.indexOf(current) / last));
      }
    }

    // Reveal sizes `.r-stretch` figures (lone images) to fill the slide down to
    // its bottom edge, which now sits under the mode-line. Shrink them so they
    // end above the bar. Reveal re-sizes them on every layout, so re-apply.
    function fitStretched() {
      var slidesEl = reveal.querySelector(":scope > .slides");
      if (!slidesEl || isPrint) return;
      var scale = Reveal.getScale() || 1;
      var overlap = (slidesEl.getBoundingClientRect().bottom - bar.getBoundingClientRect().top) / scale;
      if (overlap <= 0) return;
      reveal.querySelectorAll(".slides .r-stretch").forEach(function (node) {
        var h = parseFloat(node.style.height);
        if (!h || node.dataset.wpFitted === node.style.height) return;
        node.style.height = Math.max(h - overlap - 8, 40) + "px";
        node.dataset.wpFitted = node.style.height;
      });
    }

    build();
    fitStretched();
    Reveal.on("slidechanged", function () {
      build();
      fitStretched();
    });
    Reveal.on("resize", fitStretched);
  }

  function start() {
    var Reveal = window.Reveal;
    if (!Reveal) return;
    if (Reveal.isReady()) init();
    else Reveal.on("ready", init);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
