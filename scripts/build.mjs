import { cp, mkdir, readFile, rm, writeFile } from "node:fs/promises";
import { basename, join } from "node:path";

const root = new URL("../", import.meta.url);
const dist = new URL("../dist/", import.meta.url);
const siteUrl = (process.env.SITE_URL || "https://example.com").replace(/\/$/, "");

await rm(dist, { recursive: true, force: true });
await mkdir(dist, { recursive: true });
await mkdir(new URL("./public/", dist), { recursive: true });

const files = ["index.html", "styles.css", "app.js", "admin.html", "admin.css", "admin.js", "manifest.webmanifest", "service-worker.js", "robots.txt", "sitemap.xml", "404.html"];
for (const file of files) {
  const source = new URL(file, root);
  const output = new URL(file, dist);
  let content = await readFile(source, "utf8");

  if (file.endsWith(".css")) {
    content = content.replace(/\/\*[\s\S]*?\*\//g, "").replace(/\s+/g, " ").replace(/\s*([{}:;,>])\s*/g, "$1").trim();
  }

  if (file.endsWith(".js")) {
    content = content.replace(/^\s*\/\/.*$/gm, "").replace(/\n{3,}/g, "\n\n").trim();
  }

  content = content.replaceAll("https://example.com", siteUrl);

  await writeFile(output, content);
}

await cp(new URL("../public/", import.meta.url), new URL("./public/", dist), { recursive: true });
await cp(new URL("../legal/", import.meta.url), new URL("./legal/", dist), { recursive: true });

const generated = files.map((file) => `- ${basename(file)}`).join("\n");
await writeFile(join(dist.pathname, "BUILD.txt"), `AI Trading Masters H5\nSite URL: ${siteUrl}\nGenerated files:\n${generated}\n- legal/risk.html\n- legal/privacy.html\n- legal/terms.html\n`);
