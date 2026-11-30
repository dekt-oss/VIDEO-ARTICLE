// Run the exact authored timeline against the local Chromium used for fixture review.
const { createHash } = require("node:crypto");
const { readFileSync } = require("node:fs");
const { resolve, join } = require("node:path");
const { pathToFileURL } = require("node:url");

async function main() {
  const [project, puppeteerPath, executablePath] = process.argv.slice(2);
  if (!project || !puppeteerPath || !executablePath) {
    throw new Error("Usage: node inspect.cjs PROJECT PUPPETEER_CORE CHROME");
  }
  const puppeteer = require(resolve(puppeteerPath));
  const plan = JSON.parse(readFileSync(join(project, "plan.json"), "utf8"));
  const browser = await puppeteer.launch({
    executablePath: resolve(executablePath),
    headless: true,
    args: ["--allow-file-access-from-files", "--disable-background-networking", "--disable-component-update"],
  });
  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
    await page.setRequestInterception(true);
    const remote = [];
    page.on("request", request => {
      if (["file:", "data:"].includes(new URL(request.url()).protocol)) {
        void request.continue();
      } else {
        remote.push(request.url());
        void request.abort();
      }
    });
    await page.goto(pathToFileURL(resolve(project, "index.html")).href, { waitUntil: "load" });
    const result = await page.evaluate(async scenes => {
      await Promise.all([document.fonts.load("500 32px Paper"), document.fonts.load("700 40px Paper")]);
      const fontStatus = [...document.fonts].map(font => [font.weight, font.status]);
      if (fontStatus.length !== 2 || fontStatus.some(([, status]) => status !== "loaded")) {
        throw new Error("Both local Paper weights must load");
      }
      const violations = [];
      const qa = [];
      const boundaries = {};
      const flatScenes = {};
      const textRuns = new Map();
      const modelGap = {};
      const MIN_MODEL_GAP = 16;
      const timeline = window.__timelines.paper;
      const duration = scenes.at(-1).end;
      const fps = 30;
      const safe = { x1: 90, y1: 216, x2: 930, y2: 1440 };
      const fpsFrames = duration * fps;
      const inside = box => box.left >= safe.x1 && box.top >= safe.y1
        && box.right <= safe.x2 && box.bottom <= safe.y2;
      const fullBounds = { x1: Infinity, y1: Infinity, x2: -Infinity, y2: -Infinity };
      function checkRect(box, frame, node, kind) {
        if (box.width === 0 || box.height === 0) return;
        fullBounds.x1 = Math.min(fullBounds.x1, box.left);
        fullBounds.y1 = Math.min(fullBounds.y1, box.top);
        fullBounds.x2 = Math.max(fullBounds.x2, box.right);
        fullBounds.y2 = Math.max(fullBounds.y2, box.bottom);
        if (!inside(box)) violations.push({ frame, kind, tag: node.tagName, rect: box.toJSON() });
      }
      for (let frame = 0; frame < fpsFrames; frame++) {
        timeline.totalTime(frame / fps, false);
        const active = [...document.querySelectorAll(".scene")].filter(x => getComputedStyle(x).visibility === "visible");
        const expected = scenes.find(x => frame >= x.start * fps && frame < x.end * fps);
        if (active.length !== 1 || active[0].id !== expected.id) {
          violations.push({ frame, kind: "scene_timing", active: active.map(x => x.id), expected: expected.id });
          continue;
        }
        const panel = active[0];
        boundaries[panel.id] ??= frame;
        const nodes = [...panel.querySelectorAll("[data-qa], svg rect, svg polygon, svg circle, svg line, svg path")];
        for (const node of nodes) {
          checkRect(node.getBoundingClientRect(), frame, node, "element");
          if (node.children.length || !node.textContent) continue;
          const { fontWeight } = getComputedStyle(node);
          textRuns.set(node.textContent, fontWeight);
          if (node.namespaceURI.includes("svg")) continue;
          const range = document.createRange();
          range.selectNodeContents(node);
          for (const line of range.getClientRects()) checkRect(line, frame, node, "font_ink_proxy");
        }
        // B1/B2 regression: nothing may leave the inner panel, and the two model drawings keep a visible gap.
        const visual = panel.querySelector(".visual");
        const upper = panel.querySelector('g.model[data-model="2"]');
        const lower = panel.querySelector('g.model[data-model="3"]');
        if (visual && upper && lower) {
          const frameBox = visual.getBoundingClientRect();
          for (const node of panel.querySelectorAll(".visual svg rect, .visual svg polygon, .visual svg circle, .visual svg line, .visual svg path, .visual svg text")) {
            const box = node.getBoundingClientRect();
            if (box.width === 0 && box.height === 0) continue;
            if (box.left < frameBox.left + 2 || box.right > frameBox.right - 2
              || box.top < frameBox.top + 2 || box.bottom > frameBox.bottom - 2) {
              violations.push({ frame, kind: "visual_panel", tag: node.tagName, rect: box.toJSON() });
            }
          }
          // Each channel label must sit level with the channel it names, in both films and every frame.
          [upper, lower].forEach((model, index) => {
            const rows = [[".heat-fill", ".labels text.hot"], [".cold-fill", ".labels text.cold"]];
            for (const [shape, label] of rows) {
              const target = model.querySelector(shape).getBoundingClientRect();
              const word = panel.querySelectorAll(label)[index].getBoundingClientRect();
              const middle = (word.top + word.bottom) / 2;
              if (middle < target.top || middle > target.bottom) {
                violations.push({ frame, kind: "label_level", label, model: index + 2, middle, rows: [target.top, target.bottom] });
              }
            }
          });
          const gap = lower.getBoundingClientRect().top - upper.getBoundingClientRect().bottom;
          modelGap[panel.id] = Math.min(modelGap[panel.id] ?? Infinity, gap);
          if (gap < MIN_MODEL_GAP) violations.push({ frame, kind: "model_gap", gap });
        }
        if (frame === expected.start * fps) {
          qa.push({ id: panel.id, pattern: expected.pattern, diagram: Boolean(panel.querySelector("svg")) });
          if (["B3", "B4"].includes(panel.id)) flatScenes[panel.id] = panel.innerHTML;
        }
      }
      return { fontStatus, fpsFrames, safe, fullBounds, boundaries, violations, qa, flatScenes, modelGap, textRuns: [...textRuns] };
    }, plan.scenes);
    const flatSceneHashes = Object.fromEntries(Object.entries(result.flatScenes)
      .map(([id, content]) => [id, createHash("sha256").update(content).digest("hex")]));
    delete result.flatScenes;
    console.log(JSON.stringify({ ...result, flatSceneHashes, blockedRemoteRequests: remote }, null, 2));
    if (remote.length || result.violations.length) process.exitCode = 1;
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
