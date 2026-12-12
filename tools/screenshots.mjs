// Capture gallery screenshots of the demo deck, in light and dark mode.
//
//   quarto render
//   node tools/screenshots.mjs            # writes assets/gallery/*.png
//
// Needs Node 22+ (built-in WebSocket) and Google Chrome. No npm packages.
import { spawn } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const ROOT = resolve(import.meta.dirname, "..");
const DECK = join(ROOT, "_output/examples/waveparticle/template.html");
const OUT = join(ROOT, "assets/gallery");
const CHROME =
  process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const PORT = 9334;

// [file name, slide heading to find (null = title slide)]
const SHOTS = [
  ["title", null],
  ["colours", "Colour carries meaning"],
  ["figure", "Figures follow the theme"],
  ["maths", "Maths"],
  ["section", "Code and data"],
  ["closing", "Thank you"],
];

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const profile = mkdtempSync(join(tmpdir(), "qt-chrome-"));
const chrome = spawn(CHROME, [
  "--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, "about:blank",
], { stdio: "ignore" });

try {
  let tab;
  for (let i = 0; i < 50 && !tab; i++) {
    try {
      tab = await (await fetch(`http://127.0.0.1:${PORT}/json/new?about:blank`, { method: "PUT" })).json();
    } catch { await sleep(200); }
  }
  if (!tab) throw new Error("Chrome did not start");

  const ws = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((r) => (ws.onopen = r));
  let id = 0;
  const pending = {};
  ws.onmessage = (e) => {
    const m = JSON.parse(e.data);
    if (pending[m.id]) { pending[m.id](m.result); delete pending[m.id]; }
  };
  const send = (method, params = {}) =>
    new Promise((r) => { pending[++id] = r; ws.send(JSON.stringify({ id, method, params })); });
  const ev = async (expression) =>
    (await send("Runtime.evaluate", { expression, awaitPromise: true })).result.value;

  await send("Emulation.setDeviceMetricsOverride", { width: 1600, height: 900, deviceScaleFactor: 1, mobile: false });
  await send("Page.navigate", { url: "file://" + DECK });
  await sleep(3000);
  await ev("document.fonts.ready.then(() => 1)");
  mkdirSync(OUT, { recursive: true });

  const total = await ev("Reveal.getTotalSlides()");
  for (const [name, heading] of SHOTS) {
    await ev("Reveal.slide(0, 0)");
    if (heading) {
      let found = false;
      // Reveal.next() also steps through fragments, so walk until the end.
      for (let i = 0; i < total * 10; i++) {
        const h = await ev('(Reveal.getCurrentSlide().querySelector("h1, h2") || {}).textContent');
        if (h && h.trim() === heading) { found = true; break; }
        if (await ev("Reveal.isLastSlide() && !Reveal.availableFragments().next")) break;
        await ev("Reveal.next()");
      }
      if (!found) { console.warn(`slide not found: ${heading}`); continue; }
    }
    await ev("while (Reveal.nextFragment()) {}");
    for (const mode of ["light", "dark"]) {
      await ev(`document.documentElement.classList.toggle("wp-dark", ${mode === "dark"});
                document.documentElement.classList.toggle("wp-light", ${mode === "light"});`);
      await sleep(500);
      const shot = await send("Page.captureScreenshot", {
        format: "png", clip: { x: 0, y: 0, width: 1600, height: 900, scale: 0.5 },
      });
      const file = join(OUT, `${name}-${mode}.png`);
      writeFileSync(file, Buffer.from(shot.data, "base64"));
      console.log("wrote", file.replace(ROOT + "/", ""));
    }
  }
  ws.close();
} finally {
  chrome.kill();
  await sleep(300);
  rmSync(profile, { recursive: true, force: true });
}
