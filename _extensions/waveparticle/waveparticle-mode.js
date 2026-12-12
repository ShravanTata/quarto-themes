// Light/dark mode switching for the `waveparticle` Reveal.js theme.
//
// Configuration comes from `window.WAVEPARTICLE`, written by waveparticle.lua:
//   { mode: "light" | "dark" | "auto", toggle: true | false }
//
// Runs in <head> so the mode class is applied before first paint.
(function () {
  "use strict";

  var cfg = window.WAVEPARTICLE || {};
  var configured = cfg.mode || "light";
  var root = document.documentElement;
  if (cfg.titleMotif === "bar") root.classList.add("wp-motif-bar");

  // Animations: "off", "on", or "auto" (follow the viewer's reduce-motion setting).
  var reduceMotion = cfg.animations === "off" ||
    (cfg.animations !== "on" && window.matchMedia &&
     window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  if (reduceMotion) root.classList.add("wp-no-motion");
  if (cfg.paletteLight) root.setAttribute("data-wp-light", cfg.paletteLight);
  if (cfg.paletteDark) root.setAttribute("data-wp-dark", cfg.paletteDark);
  var storageKey = "waveparticle-mode:" + location.pathname;
  var media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

  function systemMode() {
    return media && media.matches ? "dark" : "light";
  }

  // A stored choice is only honoured while the document's configured default
  // is unchanged, so editing `theme-mode` in the YAML always takes effect.
  function readStored() {
    try {
      var saved = JSON.parse(localStorage.getItem(storageKey));
      if (saved && saved.base === configured) return saved.mode;
    } catch (e) {}
    return null;
  }

  function writeStored(mode) {
    try {
      localStorage.setItem(storageKey, JSON.stringify({ mode: mode, base: configured }));
    } catch (e) {}
  }

  var current = readStored() || (configured === "auto" ? systemMode() : configured);

  function apply(mode) {
    current = mode;
    root.classList.toggle("wp-dark", mode === "dark");
    root.classList.toggle("wp-light", mode !== "dark");
    var button = document.querySelector(".wp-mode-toggle");
    if (button) {
      var label = mode === "dark" ? "Switch to light mode (D)" : "Switch to dark mode (D)";
      button.textContent = mode === "dark" ? "☀" : "☾"; // ☀ / ☾
      button.title = label;
      button.setAttribute("aria-label", label);
    }
  }

  function toggle() {
    apply(current === "dark" ? "light" : "dark");
    writeStored(current);
  }

  apply(current);

  // Follow the OS setting in `auto` mode until the viewer picks a mode.
  if (configured === "auto" && media && media.addEventListener) {
    media.addEventListener("change", function () {
      if (!readStored()) apply(systemMode());
    });
  }

  // Keep the speaker view and other open windows in sync.
  window.addEventListener("storage", function (event) {
    if (event.key !== storageKey) return;
    var mode = readStored();
    if (mode && mode !== current) apply(mode);
  });

  window.wpToggleMode = toggle;

  function setup() {
    if (cfg.toggle !== false && !document.querySelector(".wp-mode-toggle")) {
      var button = document.createElement("button");
      button.type = "button";
      button.className = "wp-mode-toggle";
      button.addEventListener("click", function (event) {
        event.stopPropagation();
        toggle();
        button.blur();
      });
      document.body.appendChild(button);
      apply(current);
    }

    var reveal = window.Reveal;
    if (reduceMotion && reveal && reveal.configure) {
      var still = function () {
        reveal.configure({ transition: "none", backgroundTransition: "none", autoAnimate: false });
      };
      if (reveal.isReady && reveal.isReady()) still();
      else if (reveal.on) reveal.on("ready", still);
    }
    if (reveal && reveal.addKeyBinding) {
      reveal.addKeyBinding({ keyCode: 68, key: "D", description: "Toggle light/dark mode" }, toggle);
    }

    addMenuItem();
  }

  // Add "Light / Dark Mode" to Quarto's slide menu (☰ → Tools), next to
  // Fullscreen, Speaker View, PDF Export Mode, etc. The menu plugin builds its
  // panels after reveal.js starts, so wait for it. With `menu: false` there
  // is no menu, and the on-screen button moves into its corner.
  function addMenuItem() {
    var tries = 0;
    var timer = setInterval(function () {
      tries += 1;
      var tools = document.querySelector(".slide-menu-custom-panel .slide-menu-items");
      var menuButton = document.querySelector(".slide-menu-button");
      if (tools && !tools.querySelector(".wp-menu-mode")) {
        var item = document.createElement("li");
        item.className = "slide-tool-item wp-menu-mode";
        item.setAttribute("data-item", String(tools.children.length));
        var link = document.createElement("a");
        link.href = "#";
        link.innerHTML = "<kbd>d</kbd> Light / Dark Mode";
        link.addEventListener("click", function (event) {
          event.preventDefault();
          toggle();
        });
        item.appendChild(link);
        tools.appendChild(item);
      }
      if (tools || tries > 50) {
        clearInterval(timer);
        root.classList.toggle("wp-no-menu", !menuButton);
      }
    }, 100);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", setup);
  } else {
    setup();
  }
})();
