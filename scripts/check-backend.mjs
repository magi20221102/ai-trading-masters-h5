import { spawn } from "node:child_process";
import { mkdtemp, rm } from "node:fs/promises";
import { join } from "node:path";
import { tmpdir } from "node:os";

const port = 8799;
const tmp = await mkdtemp(join(tmpdir(), "atm-backend-"));
const dbPath = join(tmp, "smoke.sqlite3");
const child = spawn("python3", ["-m", "backend.app"], {
  cwd: new URL("../", import.meta.url),
  env: { ...process.env, ATM_PORT: String(port), ATM_DB_PATH: dbPath },
  stdio: ["ignore", "pipe", "pipe"],
});

function stop() {
  child.kill("SIGTERM");
}

try {
  let health;
  let lastError;
  for (let attempt = 0; attempt < 20; attempt += 1) {
    try {
      health = await fetch(`http://127.0.0.1:${port}/api/health`).then((res) => res.json());
      break;
    } catch (error) {
      lastError = error;
      await new Promise((resolve) => setTimeout(resolve, 150));
    }
  }
  if (!health) throw lastError;
  if (health.status !== "ok") throw new Error("health check failed");

  const bootstrap = await fetch(`http://127.0.0.1:${port}/api/bootstrap`).then((res) => res.json());
  if (!bootstrap.masters?.length || !bootstrap.strategies?.length) throw new Error("bootstrap check failed");
  if (bootstrap.masters.length < 10) throw new Error("master seed check failed");
  if (Object.keys(bootstrap.algorithmRules || {}).length < 10) throw new Error("master rules check failed");

  const monitoring = await fetch(`http://127.0.0.1:${port}/api/admin/monitoring/masters`).then((res) => res.json());
  if (monitoring.length < 10 || !("nextScanAt" in monitoring[0])) throw new Error("master monitoring check failed");

  const sources = await fetch(`http://127.0.0.1:${port}/api/admin/data-sources`).then((res) => res.json());
  if (!sources.binance_futures || !sources.coingecko || !sources.onchain) throw new Error("data source check failed");

  const scan = await fetch(`http://127.0.0.1:${port}/api/admin/scan-now`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ masterId: "volume", symbol: "BTC/USDT", reason: "smoke" }),
  }).then((res) => res.json());
  if (scan.job?.status !== "completed" || scan.run?.master_id !== "volume") throw new Error("manual scan check failed");

  const runs = await fetch(`http://127.0.0.1:${port}/api/admin/scan-runs`).then((res) => res.json());
  const tasks = await fetch(`http://127.0.0.1:${port}/api/admin/ai-tasks`).then((res) => res.json());
  if (!runs.length || !tasks.length) throw new Error("scan persistence check failed");

  console.log("Backend smoke check passed.");
} finally {
  stop();
  await rm(tmp, { recursive: true, force: true });
}
