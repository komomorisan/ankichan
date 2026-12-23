// Runtime smoke test for the built SvelteKit app (out/sveltekit).
//
// Bundler problems such as dropped imports only show up when the page runs
// ("Icon is not defined"), never at build time. This loads each route in
// headless Chromium and fails on any uncaught script error.
//
// Usage: node desktop/scripts/smoke-routes.mjs [route ...]
import { chromium } from "@playwright/test";
import { createServer } from "node:http";
import { existsSync, readFileSync, statSync } from "node:fs";
import { extname, join, normalize } from "node:path";

const root = normalize(join(import.meta.dirname, "../../out/sveltekit"));
const routes = process.argv.length > 2 ? process.argv.slice(2) : ["/deck-browser"];
const types = {
    ".html": "text/html",
    ".js": "text/javascript",
    ".css": "text/css",
    ".json": "application/json",
    ".svg": "image/svg+xml",
    ".woff2": "font/woff2",
};

const server = createServer((req, res) => {
    const path = new URL(req.url, "http://x").pathname;
    let file = normalize(join(root, path));
    if (req.method !== "GET" || !file.startsWith(root)) {
        // backend RPC: reply with an empty protobuf message
        res.writeHead(200, { "content-type": "application/binary" }).end();
        return;
    }
    if (!existsSync(file) || statSync(file).isDirectory()) {
        file = join(root, "index.html");
    }
    res.writeHead(200, { "content-type": types[extname(file)] ?? "application/octet-stream" });
    res.end(readFileSync(file));
});
await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const base = `http://127.0.0.1:${server.address().port}`;

const browser = await chromium.launch();
let failed = false;
for (const route of routes) {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto(base + route, { waitUntil: "networkidle" });
    await page.waitForTimeout(500);
    const bad = errors.filter((m) => /is not defined|Can't find variable|is not a function/.test(m));
    console.log(`${bad.length ? "FAIL" : "ok  "} ${route}`);
    for (const m of bad) console.log(`    ${m}`);
    failed ||= bad.length > 0;
    await page.close();
}
await browser.close();
server.close();
process.exit(failed ? 1 : 0);
