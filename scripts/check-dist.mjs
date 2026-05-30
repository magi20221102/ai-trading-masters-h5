import { access, readFile, stat } from "node:fs/promises";

const required = [
  "dist/index.html",
  "dist/styles.css",
  "dist/app.js",
  "dist/admin.html",
  "dist/admin.css",
  "dist/admin.js",
  "dist/manifest.webmanifest",
  "dist/service-worker.js",
  "dist/robots.txt",
  "dist/sitemap.xml",
  "dist/404.html",
  "dist/legal/risk.html",
  "dist/legal/privacy.html",
  "dist/legal/terms.html",
  "dist/public/icon.svg",
  "dist/public/social-preview.svg"
];

for (const file of required) {
  await access(file);
  const info = await stat(file);
  if (info.size === 0) throw new Error(`${file} is empty`);
}

const html = await readFile("dist/index.html", "utf8");
const app = await readFile("dist/app.js", "utf8");
const admin = await readFile("dist/admin.js", "utf8");
const manifest = await readFile("dist/manifest.webmanifest", "utf8");

for (const snippet of ["manifest.webmanifest", "AI虚拟交易大师", "theme-color", "app.js"]) {
  if (!html.includes(snippet)) throw new Error(`dist/index.html missing ${snippet}`);
}

for (const snippet of ["const i18n", "renderCommandCenter", "algorithmRules", "setLanguage"]) {
  if (!app.includes(snippet)) throw new Error(`dist/app.js missing ${snippet}`);
}

for (const snippet of ["api(\"/api/admin/overview\")", "api(\"/api/admin/audit-logs\")", "api(\"/api/admin/monitoring/masters\")", "api(\"/api/admin/data-sources\")", "api(\"/api/admin/scan-jobs\")", "api(\"/api/admin/scan-runs\")", "api(\"/api/admin/ai-tasks\")", "/api/admin/scan-now", "X-Admin-Token", "data-scan-now", "data-master-edit", "data-master-toggle", "data-market-boost", "data-master-score"]) {
  if (!admin.includes(snippet)) throw new Error(`dist/admin.js missing ${snippet}`);
}

for (const snippet of ["legal/risk.html", "legal/privacy.html", "legal/terms.html"]) {
  if (!app.includes(snippet)) throw new Error(`dist/app.js missing ${snippet}`);
}

if (!manifest.includes("AI虚拟交易大师")) throw new Error("manifest missing product name");

console.log("Distribution check passed.");
