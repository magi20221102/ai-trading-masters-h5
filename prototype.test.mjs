import { readFile } from "node:fs/promises";

const html = await readFile(new URL("./index.html", import.meta.url), "utf8");
const app = await readFile(new URL("./app.js", import.meta.url), "utf8");
const adminHtml = await readFile(new URL("./admin.html", import.meta.url), "utf8");
const adminJs = await readFile(new URL("./admin.js", import.meta.url), "utf8");

const requiredHtml = [
  "AI虚拟交易大师",
  "data-view=\"home\"",
  "data-view=\"market\"",
  "data-view=\"strategy\"",
  "data-view=\"ranking\"",
  "data-view=\"history\"",
  "data-view=\"preferences\"",
  "data-view=\"membership\"",
  "data-view=\"rules\"",
  "风险提示",
];

const requiredCss = [
  "signal-hero",
  "radar-orbit",
  "live-strip",
  "intel-card",
  "master-medal",
  "strategy-card",
  "trust-panel",
  "rule-grid",
  "rule-step",
  "source-chip",
  "language-switcher",
  "header-actions",
  "language-trigger",
  "language-sheet",
  "language-option",
  "current-language",
  "command-center",
  "signal-score",
  "surface-glow",
  "[dir=\"rtl\"]",
  "pro-insight",
  "market-pulse",
  "confidence-ring",
  "execution-panel",
];

const requiredJs = [
  "let masters",
  "let strategies",
  "renderHome",
  "renderMarket",
  "renderStrategy",
  "renderRanking",
  "renderHistory",
  "renderPreferences",
  "renderMembership",
  "renderRules",
  "navigateTo",
  "algorithmRules",
  "data-master",
  "大师算法库",
  "入场规则",
  "止损规则",
  "观望条件",
  "const i18n",
  "setLanguage",
  "data-lang",
  "data-language-trigger",
  "language-switcher",
  "language-sheet",
  "currentLanguageLabel",
  "lang: \"zh\"",
  "lang: \"en\"",
  "lang: \"ar\"",
  "renderProInsight",
  "renderMarketPulse",
  "renderExecutionPanel",
  "renderCommandCenter",
  "command-center",
  "renderOverlay",
  "showToast",
  "data-market",
  "data-timeframe",
  "data-pref",
  "data-plan",
  "data-alert",
  "data-dismiss",
  "renderLiveStrip",
  "renderTrustPanel",
  "signal-hero",
  "strategy-card",
  "serviceWorker",
  "service-worker.js",
];

const requiredAdminHtml = [
  "后台管理",
  "data-admin-view=\"overview\"",
  "data-admin-view=\"strategies\"",
  "data-admin-view=\"markets\"",
  "data-admin-view=\"masters\"",
  "data-admin-view=\"monitoring\"",
  "data-admin-view=\"sources\"",
  "data-admin-view=\"jobs\"",
  "data-admin-view=\"runs\"",
  "data-admin-view=\"ai\"",
  "data-admin-view=\"audit\"",
  "admin.js",
];

const requiredAdminJs = [
  "/api/admin/overview",
  "/api/admin/strategies/",
  "/api/admin/markets/",
  "/api/admin/masters/",
  "/api/admin/monitoring/masters",
  "/api/admin/data-sources",
  "/api/admin/scan-jobs",
  "/api/admin/scan-runs",
  "/api/admin/ai-tasks",
  "/api/admin/scan-now",
  "data-scan-now",
  "data-master-edit",
  "data-master-toggle",
  "data-master-save",
  "/api/admin/audit-logs",
  "X-Admin-Token",
  "data-market-boost",
  "data-master-score",
  "data-create-demo",
];

const missingHtml = requiredHtml.filter((item) => !html.includes(item));
const css = await readFile(new URL("./styles.css", import.meta.url), "utf8");
const missingCss = requiredCss.filter((item) => !css.includes(item));
const missingJs = requiredJs.filter((item) => !app.includes(item));
const missingAdminHtml = requiredAdminHtml.filter((item) => !adminHtml.includes(item));
const missingAdminJs = requiredAdminJs.filter((item) => !adminJs.includes(item));

if (missingHtml.length || missingCss.length || missingJs.length || missingAdminHtml.length || missingAdminJs.length) {
  console.error("Prototype contract failed.");
  if (missingHtml.length) console.error("Missing HTML:", missingHtml.join(", "));
  if (missingCss.length) console.error("Missing CSS:", missingCss.join(", "));
  if (missingJs.length) console.error("Missing JS:", missingJs.join(", "));
  if (missingAdminHtml.length) console.error("Missing Admin HTML:", missingAdminHtml.join(", "));
  if (missingAdminJs.length) console.error("Missing Admin JS:", missingAdminJs.join(", "));
  process.exit(1);
}

console.log("Prototype contract passed.");
