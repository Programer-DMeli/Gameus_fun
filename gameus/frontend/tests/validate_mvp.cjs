const assert = require("node:assert/strict");
const { chromium } = require("playwright");
const axe = require("axe-core");

const base = process.env.GAMEUS_URL || "http://localhost:5173";
const browserChannel = process.env.GAMEUS_BROWSER || "msedge";
const routes = [
  ["/", "Juega y aprende", ".module-card"],
  ["/memoria", "Memoria visual", ".category-card"],
  ["/game?category=animales", "Animales", ".memory-card"],
  ["/acertijos", "Acertijos", ".riddle-card"],
  ["/diccionario", "Diccionario dinámico", ".dictionary-collection"],
  ["/progreso", "Mi progreso", ".progress-guest"],
];
const wcagTags = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

async function checkRoute(page, [route, title, ready]) {
  const response = await page.goto(base + route);
  assert.equal(response.status(), 200);
  assert.match(response.headers()["content-security-policy"], /frame-ancestors 'none'/);
  assert.equal(response.headers()["x-content-type-options"], "nosniff");
  await page.getByRole("heading", { name: title, level: 1, exact: true }).waitFor();
  await page.locator(ready).first().waitFor();
  await page.evaluate(() => document.fonts.ready);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
}

async function audit(page, label) {
  await page.evaluate(axe.source);
  const { violations, incomplete } = await page.evaluate(async tags => {
    const result = await axe.run({ runOnly: { type: "tag", values: tags } });
    const brief = rule => ({ rule: rule.id, targets: rule.nodes.map(node => node.target) });
    return { violations: result.violations.map(brief), incomplete: result.incomplete.map(brief) };
  }, wcagTags);
  console.log(JSON.stringify({ audit: label, violations, manual: incomplete }));
  assert.deepEqual(violations, []);
}

async function accessibility(browser) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("console", message => {
    if (/Content.Security.Policy/i.test(message.text())) errors.push(message.text());
  });
  for (const theme of ["light", "dark"]) {
    await page.emulateMedia({ colorScheme: theme });
    for (const route of routes) {
      await checkRoute(page, route);
      await audit(page, route[0] + " " + theme);
      for (const width of [320, 390, 768, 1024, 1440]) {
        await page.setViewportSize({ width, height: 844 });
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), route[0] + " " + width);
      }
    }
  }
  await page.goto(base);
  await page.keyboard.press("Tab");
  assert.equal(await page.evaluate(() => document.activeElement.textContent.trim()), "Saltar al contenido");
  await page.keyboard.press("Enter");
  assert.equal(await page.evaluate(() => document.activeElement.id), "main-content");
  await page.emulateMedia({ reducedMotion: "reduce" });
  assert.equal(await page.locator(".network-reward").first().evaluate(element => getComputedStyle(element).animationName), "none");
  assert.deepEqual(errors, []);
  await context.close();
}

async function measure(browser, route, mobile) {
  const context = await browser.newContext({
    viewport: mobile ? { width: 390, height: 844 } : { width: 1440, height: 900 },
    isMobile: mobile, hasTouch: mobile, colorScheme: "light",
  });
  const page = await context.newPage();
  await page.bringToFront();
  await page.addInitScript(() => {
    window.gameusMeasurement = { lcp: 0, cls: 0, events: [] };
    new PerformanceObserver(list => {
      const entry = list.getEntries().at(-1);
      if (entry) window.gameusMeasurement.lcp = entry.startTime;
    }).observe({ type: "largest-contentful-paint", buffered: true });
    new PerformanceObserver(list => {
      for (const entry of list.getEntries()) {
        if (!entry.hadRecentInput) window.gameusMeasurement.cls += entry.value;
      }
    }).observe({ type: "layout-shift", buffered: true });
    new PerformanceObserver(list => {
      for (const entry of list.getEntries()) {
        if (entry.interactionId) window.gameusMeasurement.events.push(entry.duration);
      }
    }).observe({ type: "event", buffered: true, durationThreshold: 16 });
  });
  const cdp = await context.newCDPSession(page);
  if (mobile) {
    await cdp.send("Network.enable");
    await cdp.send("Network.emulateNetworkConditions", {
      offline: false, latency: 150, downloadThroughput: 200_000, uploadThroughput: 93_750,
    });
    await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  }
  try {
    await checkRoute(page, route);
    const readyMs = await page.evaluate(() => Math.round(performance.now()));
    await page.waitForFunction(() => window.gameusMeasurement.lcp > 0, undefined, { timeout: 8000 });
    await page.waitForTimeout(300);
    const result = await page.evaluate(() => {
      const navigation = performance.getEntriesByType("navigation")[0];
      const resources = performance.getEntriesByType("resource");
      return {
        lcp_ms: Math.round(window.gameusMeasurement.lcp),
        cls: Number(window.gameusMeasurement.cls.toFixed(4)),
        ttfb_ms: Math.round(navigation.responseStart),
        transfer_kb: Math.round((navigation.transferSize + resources.reduce((size, entry) => size + entry.transferSize, 0)) / 1024),
      };
    });
    result.ready_ms = readyMs;
    await page.getByRole("button", { name: "Tema oscuro" }).click();
    await page.waitForTimeout(300);
    result.interaction_ms = await page.evaluate(() => Math.max(0, ...window.gameusMeasurement.events));
    console.log(JSON.stringify({ measurement: route[0], mobile, ...result }));
    assert.ok(result.lcp_ms > 0, "LCP unavailable");
    assert.ok(result.cls <= 0.1, "Unexpected layout shifts: " + JSON.stringify(result));
    return result;
  } finally {
    await context.close();
  }
}

async function main() {
  const browser = await chromium.launch(browserChannel === "chromium" ? {} : { channel: browserChannel });
  try {
    if (!process.argv.includes("--performance-only")) await accessibility(browser);
    if (!process.argv.includes("--accessibility-only")) {
      for (const mobile of [false, true]) {
        for (let sample = 0; sample < 3; sample++) await measure(browser, routes[0], mobile);
      }
      for (const route of routes.slice(1)) await measure(browser, route, true);
    }
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
