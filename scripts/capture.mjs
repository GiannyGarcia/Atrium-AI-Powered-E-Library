import { existsSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import puppeteer from "puppeteer-core";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const outDir = resolve(root, "docs", "slide-images");
mkdirSync(outDir, { recursive: true });

const edgeCandidates = [
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
];
const executablePath = edgeCandidates.find((path) => existsSync(path));
if (!executablePath) {
  throw new Error("Microsoft Edge was not found.");
}

const browser = await puppeteer.launch({
  executablePath,
  headless: true,
  defaultViewport: { width: 1440, height: 900, deviceScaleFactor: 1 },
});

const page = await browser.newPage();
page.setDefaultTimeout(15000);

async function shot(name) {
  await page.screenshot({ path: resolve(outDir, name), type: "png" });
}

await page.goto("http://127.0.0.1:5173/register", { waitUntil: "networkidle0" });
await page.waitForFunction(() => document.body.innerText.includes("Create an account"));
await shot("register.png");

await page.goto("http://127.0.0.1:5173/login", { waitUntil: "networkidle0" });
await page.waitForFunction(() => document.body.innerText.includes("Welcome back"));
await page.type("input[type=email]", "reader@atrium.library");
await page.type("input[type=password]", "wrong-password");
await page.click("button.primary");
await page.waitForFunction(() => document.body.innerText.includes("does not match"));

await page.goto("http://127.0.0.1:5173/login", { waitUntil: "networkidle0" });
await page.waitForFunction(() => document.body.innerText.includes("Continue as guest"));
await shot("login.png");

await page.click("button.secondary");
await page.waitForFunction(() => document.body.innerText.toLowerCase().includes("guest mode"));
await shot("guest.png");

await page.evaluate(() => {
  sessionStorage.clear();
  localStorage.clear();
});
await page.goto("http://127.0.0.1:5173/login", { waitUntil: "networkidle0" });
await page.waitForFunction(() => document.body.innerText.includes("Welcome back"));
await page.type("input[type=email]", "reader@atrium.library");
await page.type("input[type=password]", "Atrium2026");
await page.click("button.primary");
await page.waitForFunction(() => document.body.innerText.includes("Demo Reader"));
await shot("member.png");

await page.click("a[href='/app/catalog']");
await page.waitForFunction(() => document.body.innerText.includes("The shared shelf"));
await page.waitForFunction(() => document.body.innerText.includes("Pride and Prejudice") || document.body.innerText.includes("books"));
await shot("catalog.png");

await page.click("a[href='/app/assistant']");
await page.waitForFunction(() => document.body.innerText.includes("The librarian stays in the room"));
await shot("assistant.png");

await page.click("a[href='/app/account']");
await page.waitForFunction(() => document.body.innerText.includes("Log out"));
await page.click("button.primary");
await page.waitForFunction(() => document.body.innerText.includes("Welcome back"));

await browser.close();
console.log(outDir);
