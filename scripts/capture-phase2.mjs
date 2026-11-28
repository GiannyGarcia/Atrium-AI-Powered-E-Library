import { existsSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import puppeteer from "puppeteer-core";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const outDir = resolve(root, "docs", "phase2-images");
mkdirSync(outDir, { recursive: true });

const executablePath = [
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
].find((path) => existsSync(path));
if (!executablePath) throw new Error("Microsoft Edge was not found.");

const browser = await puppeteer.launch({
  executablePath,
  headless: true,
  defaultViewport: { width: 1440, height: 900, deviceScaleFactor: 1 },
});
const page = await browser.newPage();
page.setDefaultTimeout(20000);

async function shot(name) {
  await page.screenshot({ path: resolve(outDir, name), type: "png" });
}

async function signIn(email) {
  await page.goto("http://127.0.0.1:5173/login", { waitUntil: "networkidle0" });
  await page.evaluate(() => {
    sessionStorage.clear();
    localStorage.clear();
  });
  await page.goto("http://127.0.0.1:5173/login", { waitUntil: "networkidle0" });
  await page.waitForFunction(() => document.body.innerText.includes("Welcome back"));
  await page.type("input[type=email]", email);
  await page.type("input[type=password]", "Atrium2026");
  await page.click("button.primary");
  await page.waitForFunction(() => document.body.innerText.includes("of 200 books"));
}

await signIn("reader@atrium.library");
await shot("member.png");

await page.click("a[href='/app/catalog']");
await page.waitForFunction(() => document.body.innerText.includes("200 books"));
await shot("catalog.png");

await page.select("select", "Poetry");
await page.waitForFunction(() => document.body.innerText.includes("Poetry") && !document.body.innerText.includes("200 books"));
await shot("filter.png");

await page.click("a[href='/app/assistant']");
await page.waitForFunction(() => document.body.innerText.includes("asks before it saves"));
await page.type("input[placeholder='Ask the shelf for a title or author']", "Dracula");
await page.click("button.primary");
await page.waitForFunction(() => document.body.innerText.includes("Bram Stoker"));
await shot("assistant.png");

await signIn("librarian@atrium.library");
await page.click("a[href='/app/desk']");
await page.waitForFunction(() => document.body.innerText.includes("Add a book"));
await shot("desk.png");

await browser.close();
console.log(outDir);
