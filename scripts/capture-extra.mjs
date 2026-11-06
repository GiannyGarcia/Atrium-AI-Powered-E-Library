import { mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import puppeteer from "puppeteer-core";

const dir = resolve(dirname(fileURLToPath(import.meta.url)), "../docs/slide-images");
mkdirSync(dir, { recursive: true });

const browser = await puppeteer.launch({
  executablePath: "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  headless: true,
});
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900 });
await page.goto("http://127.0.0.1:5173/login", { waitUntil: "networkidle0" });
await page.type("input[type=email]", "reader@atrium.library");
await page.type("input[type=password]", "Atrium2026");
await page.click("button.primary");
await page.waitForFunction(() => document.body.innerText.includes("Demo Reader"));

await page.click("a[href='/app/catalog']");
await page.waitForFunction(() => document.body.innerText.includes("One shelf"));
await page.screenshot({ path: resolve(dir, "catalog.png") });

await page.click("a[href='/app/assistant']");
await page.waitForFunction(() => document.body.innerText.includes("search_books"));
await page.screenshot({ path: resolve(dir, "assistant.png") });

await page.click("a[href='/app/library']");
await page.waitForFunction(() => document.body.innerText.includes("Nothing saved"));
await page.screenshot({ path: resolve(dir, "library.png") });

await page.setViewport({ width: 390, height: 844 });
await page.evaluate(() => {
  sessionStorage.clear();
  localStorage.clear();
});
await page.goto("http://127.0.0.1:5173/login", { waitUntil: "networkidle0" });
await page.waitForFunction(() => document.body.innerText.includes("Welcome back"));
await page.screenshot({ path: resolve(dir, "mobile-login.png") });
await page.click("button.secondary");
await page.waitForFunction(() => document.body.innerText.toLowerCase().includes("guest mode"));
await page.screenshot({ path: resolve(dir, "mobile-guest.png") });
await browser.close();
