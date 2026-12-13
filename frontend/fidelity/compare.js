/**
 * Compares the eight company pages with the prototype at 375, 768 and 1440.
 * The prototype shot applies the same public hides and Terms corrections as the site.
 * A page fails when more than 0.1% of pixels differ.
 */
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright");
const { PNG } = require("pngjs");
const pixelmatchModule = require("pixelmatch");
const pixelmatch = typeof pixelmatchModule === "function" ? pixelmatchModule : pixelmatchModule.default;

const ROOT = path.resolve(__dirname, "../..");
const PROTOTYPE = path.join(ROOT, "design", "Thankses_Workshop_Prototype_T&C.html");
const OUT = path.join(__dirname, "out");
const BASE = process.env.FIDELITY_BASE || "http://127.0.0.1:3010";
const PAGES = ["about", "pricing", "contact", "terms", "privacy", "refund", "shipping", "transparency"];
const WIDTHS = [375, 768, 1440];
const LIMIT = 0.001;

const SHOT_CSS = `
  html, body, #stage, #app, .screen {
    height: auto !important;
    min-height: 0 !important;
    overflow: visible !important;
    width: 100% !important;
    animation: none !important;
  }
  body, #stage { display: block !important; }
  #bar, .veil, .fx { display: none !important; }
`;

function preparePrototype({ id, logoUrl }) {
  document.getElementById("bar")?.remove();
  document.body.classList.remove("phone");
  document.querySelectorAll(".screen").forEach((screen) => {
    screen.hidden = screen.id !== id;
  });
  document.querySelectorAll("[data-logo]").forEach((img) => {
    img.setAttribute("src", logoUrl);
  });
  const root = document.getElementById(id);
  const replace = (from, to) => {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let node = walker.nextNode();
    while (node) {
      if (node.nodeValue.includes(from)) node.nodeValue = node.nodeValue.replace(from, to);
      node = walker.nextNode();
    }
  };
  replace(
    "You agree to receive transactional messages about your payments, passes and account by email, SMS and WhatsApp.",
    "You agree to receive transactional messages about your payments, passes and account by email.",
  );
  replace("see clause 19 above", "see clause 19 below");
  replace("latest version, We will", "latest version. We will");
  replace(
    "college or institution name, its Google Maps link and, if we ask, proof of enrolment.",
    "college or institution name and its Google Maps link.",
  );
  replace(
    "appreciation pages, smart QR standees and appreciation links",
    "appreciation pages and appreciation links",
  );
  replace("Share your link or print your QR standee at events", "Share your link at events");
  replace("through the contact form or by email", "by email");
  root.querySelectorAll("a").forEach((anchor) => {
    if (anchor.textContent.trim() !== "contact form") return;
    const prev = anchor.previousSibling;
    const next = anchor.nextSibling;
    const lead = prev && prev.nodeType === Node.TEXT_NODE ? prev.nodeValue : "";
    const tail = next && next.nodeType === Node.TEXT_NODE ? next.nodeValue : "";
    if (lead.endsWith("Use the “Refund request” topic on our ") && tail.startsWith(", or email ")) {
      prev.nodeValue = lead.slice(0, -"Use the “Refund request” topic on our ".length) + "Email ";
      next.nodeValue = tail.slice(", or email ".length);
    } else if (lead.endsWith("Use the “Data request” topic on our ") && tail.startsWith(", or email ")) {
      prev.nodeValue = lead.slice(0, -"Use the “Data request” topic on our ".length) + "Email ";
      next.nodeValue = tail.slice(", or email ".length);
    } else if (lead.endsWith("through the ") && tail.startsWith(" or at ")) {
      prev.nodeValue = lead.slice(0, -"through the ".length);
      next.nodeValue = tail.slice(" or ".length);
    } else if (lead.endsWith("through our ") && tail.startsWith(" or by emailing")) {
      prev.nodeValue = lead.slice(0, -"through our ".length);
      next.nodeValue = tail.slice(" or ".length);
    }
    anchor.remove();
  });
  root.querySelector("#contactForm")?.remove();
  const plans = root.querySelectorAll("section.plan");
  if (plans[1]) plans[1].remove();
  root.querySelectorAll("li").forEach((item) => {
    if (item.textContent.trim() === "Smart QR standees as print-ready digital files") item.remove();
  });
  root.querySelectorAll("dt").forEach((term) => {
    if (term.textContent.trim() === "Smart QR standees") term.parentElement.remove();
  });
}

async function shoot(page, selector) {
  await page.addStyleTag({ content: SHOT_CSS });
  await page.evaluate(() => document.fonts.ready);
  const box = page.locator(selector);
  await box.waitFor({ state: "visible" });
  return box.screenshot({ animations: "disabled" });
}

function compare(left, right) {
  const a = PNG.sync.read(left);
  const b = PNG.sync.read(right);
  if (a.width !== b.width || a.height !== b.height) {
    return { ratio: 1, width: a.width, height: a.height, other: `${b.width}x${b.height}`, diff: null };
  }
  const diff = new PNG({ width: a.width, height: a.height });
  const mismatched = pixelmatch(a.data, b.data, diff.data, a.width, a.height, { threshold: 0.1 });
  return { ratio: mismatched / (a.width * a.height), width: a.width, height: a.height, diff: PNG.sync.write(diff) };
}

async function main() {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const failures = [];
  try {
    for (const width of WIDTHS) {
      const context = await browser.newContext({ viewport: { width, height: 900 }, deviceScaleFactor: 1 });
      const proto = await context.newPage();
      const live = await context.newPage();
      for (const id of PAGES) {
        const fileUrl = `${pathToFileURL(PROTOTYPE).href}#${id}`;
        await proto.goto(fileUrl, { waitUntil: "networkidle" });
        await proto.evaluate(preparePrototype, { id, logoUrl: `${BASE}/brand/logo.png` });
        await live.goto(`${BASE}/${id}`, { waitUntil: "networkidle" });
        const protoPng = await shoot(proto, `#${id}`);
        const livePng = await shoot(live, `#${id}`);
        const result = compare(protoPng, livePng);
        const name = `${id}-${width}`;
        const pct = (result.ratio * 100).toFixed(3);
        const size = result.other ? `${result.width}x${result.height} vs ${result.other}` : `${result.width}x${result.height}`;
        const ok = result.ratio <= LIMIT;
        console.log(`${ok ? "ok" : "DIFF"} ${name} ${pct}% ${size}`);
        if (!ok) {
          failures.push(name);
          fs.writeFileSync(path.join(OUT, `${name}-prototype.png`), protoPng);
          fs.writeFileSync(path.join(OUT, `${name}-live.png`), livePng);
          if (result.diff) fs.writeFileSync(path.join(OUT, `${name}-diff.png`), result.diff);
        }
      }
      await context.close();
    }
  } finally {
    await browser.close();
  }
  if (failures.length) {
    console.error(`failed ${failures.join(", ")}`);
    process.exit(1);
  }
  console.log("fidelity within 0.1%");
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
