const state = {
  view: "overview",
  apiBase: new URLSearchParams(location.search).get("api") || localStorage.getItem("ATM_ADMIN_API_BASE") || "https://ai-trading-masters-api.onrender.com",
  adminToken: localStorage.getItem("ATM_ADMIN_TOKEN") || "",
  overview: null,
  bootstrap: null,
  auditLogs: [],
  monitoring: [],
  sources: {},
  jobs: [],
  runs: [],
  aiTasks: [],
  editingMaster: null,
  toast: "",
};

const app = document.querySelector("#admin-app");
const title = document.querySelector("#admin-title");
const apiInput = document.querySelector("#api-base");
const tokenInput = document.querySelector("#admin-token");
const saveApi = document.querySelector("#save-api");
const navButtons = document.querySelectorAll("[data-admin-view]");

apiInput.value = state.apiBase;
tokenInput.value = state.adminToken;

function api(path, options = {}) {
  return fetch(`${state.apiBase}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(state.adminToken ? { "X-Admin-Token": state.adminToken } : {}),
      ...(options.headers || {}),
    },
  }).then(async (response) => {
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || `API ${response.status}`);
    return data;
  });
}

function badge(value) {
  const tone = String(value).includes("stop") || String(value).includes("short") ? "red" : String(value).includes("wait") || String(value).includes("pending") ? "amber" : "";
  return `<span class="badge ${tone}">${value}</span>`;
}

function showToast(message) {
  state.toast = message;
  render();
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => {
    state.toast = "";
    render();
  }, 1800);
}

async function loadData() {
  const [overview, bootstrap, auditLogs, monitoring, sources, jobs, runs, aiTasks] = await Promise.all([
    api("/api/admin/overview"),
    api("/api/bootstrap"),
    api("/api/admin/audit-logs").catch(() => []),
    api("/api/admin/monitoring/masters").catch(() => []),
    api("/api/admin/data-sources").catch(() => ({})),
    api("/api/admin/scan-jobs").catch(() => []),
    api("/api/admin/scan-runs").catch(() => []),
    api("/api/admin/ai-tasks").catch(() => []),
  ]);
  state.overview = overview;
  state.bootstrap = bootstrap;
  state.auditLogs = auditLogs;
  state.monitoring = monitoring;
  state.sources = sources;
  state.jobs = jobs;
  state.runs = runs;
  state.aiTasks = aiTasks;
}

function renderStats() {
  const totals = state.overview?.totals || {};
  return `
    <section class="stats-grid">
      ${[
        ["大师", totals.masters],
        ["行情", totals.markets],
        ["策略", totals.strategies],
        ["历史", totals.history],
        ["偏好", totals.preferences],
      ].map(([label, value]) => `<div class="stat"><span>${label}</span><b>${value ?? 0}</b></div>`).join("")}
    </section>
  `;
}

function renderOverview() {
  return `
    ${renderStats()}
    <section class="panel">
      <div class="section-head"><h2>策略状态</h2><span class="muted">自动统计</span></div>
      <table class="data-table">
        <thead><tr><th>状态</th><th>数量</th></tr></thead>
        <tbody>
          ${(state.overview?.statusBreakdown || []).map((row) => `<tr><td>${badge(row.status)}</td><td>${row.count}</td></tr>`).join("")}
        </tbody>
      </table>
    </section>
    ${renderStrategiesTable(state.overview?.recentStrategies || [])}
  `;
}

function renderStrategiesTable(strategies) {
  return `
    <section class="table-card">
      <div class="section-head"><h2>策略管理</h2><button class="action-button primary" data-create-demo type="button">新增演示策略</button></div>
      <table class="data-table">
        <thead><tr><th>币种</th><th>大师</th><th>方向</th><th>周期</th><th>状态</th><th>信心</th><th>操作</th></tr></thead>
        <tbody>
          ${strategies.map((item) => `
            <tr>
              <td>${item.symbol}</td>
              <td>${item.master_id || item.masterId}</td>
              <td>${badge(item.direction)}</td>
              <td>${item.timeframe}</td>
              <td>${badge(item.status)}</td>
              <td>${item.confidence}</td>
              <td>
                <button class="action-button" data-status="${item.id}:paused" type="button">暂停</button>
                <button class="action-button" data-status="${item.id}:take_profit" type="button">止盈</button>
              </td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    </section>
  `;
}

function renderStrategies() {
  return renderStrategiesTable(state.bootstrap?.strategies || []);
}

function renderMarkets() {
  const markets = state.bootstrap?.markets || [];
  return `
    <section class="table-card">
      <div class="section-head"><h2>行情配置</h2><span class="muted">可手动调整演示行情</span></div>
      <table class="data-table">
        <thead><tr><th>币种</th><th>价格</th><th>涨跌</th><th>标签</th><th>多/空/观望</th><th>操作</th></tr></thead>
        <tbody>
          ${markets.map((item) => `
            <tr>
              <td>${item.symbol}</td>
              <td>${item.price}</td>
              <td>${item.change}</td>
              <td>${item.tag}</td>
              <td>${item.long_count}/${item.short_count}/${item.wait_count}</td>
              <td><button class="action-button" data-market-boost="${item.symbol}" type="button">模拟拉升</button></td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    </section>
  `;
}

function renderMasters() {
  const masters = state.bootstrap?.masters || [];
  const editing = state.editingMaster || emptyMaster();
  return `
    <section class="table-card">
      <div class="section-head">
        <div><h2>大师管理</h2><span class="muted">新增、编辑、启停虚拟交易流派</span></div>
        <button class="action-button primary" data-master-new type="button">新增大师</button>
      </div>
      <table class="data-table">
        <thead><tr><th>顾问 / 流派</th><th>状态</th><th>类型</th><th>适合行情</th><th>逻辑胜率</th><th>扫描</th><th>评分</th><th>操作</th></tr></thead>
        <tbody>
          ${masters.map((item) => `
            <tr>
              <td><b>${item.displayName || `${item.advisorName || item.name} · ${item.name}`}</b><br><span class="muted">${item.logicProfile || item.fit}</span></td>
              <td>${badge(item.enabled ? "启用" : "停用")}</td>
              <td>${item.type}</td>
              <td>${item.fit}</td>
              <td>${item.performance?.logicWinRate ?? item.win}% <span class="muted">(${item.performance?.completedStrategies ?? 0}/${item.performance?.totalStrategies ?? 0})</span></td>
              <td>${formatInterval(item.scan_interval_sec)} · ${(item.scan_timeframes || []).join("/")}</td>
              <td>${item.score}</td>
              <td>
                <button class="action-button" data-master-edit="${item.id}" type="button">编辑</button>
                <button class="action-button" data-master-toggle="${item.id}:${item.enabled ? "0" : "1"}" type="button">${item.enabled ? "停用" : "启用"}</button>
                <button class="action-button" data-master-score="${item.id}:${Number(item.score) + 1}" type="button">评分 +1</button>
              </td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    </section>
    ${renderMasterForm(editing)}
  `;
}

function emptyMaster() {
  return {
    id: "",
    name: "",
    advisorName: "",
    logicProfile: "",
    type: "intraday",
    fit: "",
    win: 60,
    payoff: 1.5,
    drawdown: 6,
    score: 70,
    risk: "balanced",
    enabled: true,
    scan_interval_sec: 300,
    scan_timeframes: ["5m", "15m"],
    trigger_events: ["custom_signal"],
    monitored_symbols: ["BTC/USDT", "ETH/USDT"],
    version: "v1.0.0",
    rules: {
      sources: ["自定义逻辑"],
      scan: "5分钟扫描；触发条件满足时深度分析",
      regime: "自定义适配行情",
      indicators: ["趋势", "量能"],
      entry: ["满足核心入场条件"],
      stop: ["结构失效则止损"],
      takeProfit: ["达到目标位分批止盈"],
      wait: ["条件不完整时观望"],
    },
  };
}

function csv(value) {
  return Array.isArray(value) ? value.join(", ") : value || "";
}

function parseCsv(value) {
  return value.split(",").map((item) => item.trim()).filter(Boolean);
}

function formatInterval(seconds) {
  const value = Number(seconds || 0);
  if (value >= 3600) return `${Math.round(value / 3600)}小时`;
  if (value >= 60) return `${Math.round(value / 60)}分钟`;
  return `${value}秒`;
}

function renderMasterForm(master) {
  const rules = master.rules || state.bootstrap?.algorithmRules?.[master.id] || emptyMaster().rules;
  return `
    <section class="form-card">
      <div class="section-head"><h2>${master.id ? "编辑大师" : "新增大师"}</h2><span class="muted">保存后前台算法库与监控策略同步更新</span></div>
      <form id="master-form" class="form-grid">
        <label class="field"><span>ID</span><input name="id" value="${master.id || ""}" ${master.id ? "readonly" : ""} required></label>
        <label class="field"><span>顾问名</span><input name="advisorName" value="${master.advisorName || master.advisor_name || ""}" placeholder="林澈" required></label>
        <label class="field"><span>流派名</span><input name="name" value="${master.name || ""}" required></label>
        <label class="field"><span>类型</span><select name="type">
          ${["scalping", "intraday", "swing", "event"].map((type) => `<option value="${type}" ${master.type === type ? "selected" : ""}>${type}</option>`).join("")}
        </select></label>
        <label class="field"><span>适合行情</span><input name="fit" value="${master.fit || ""}" required></label>
        <label class="field"><span>风险</span><select name="risk">
          ${["cautious", "balanced", "aggressive"].map((risk) => `<option value="${risk}" ${master.risk === risk ? "selected" : ""}>${risk}</option>`).join("")}
        </select></label>
        <label class="field"><span>版本</span><input name="version" value="${master.version || "v1.0.0"}"></label>
        <label class="field"><span>胜率</span><input name="win" type="number" step="0.1" value="${master.win ?? 60}"></label>
        <label class="field"><span>盈亏比</span><input name="payoff" type="number" step="0.1" value="${master.payoff ?? 1.5}"></label>
        <label class="field"><span>最大回撤</span><input name="drawdown" type="number" step="0.1" value="${master.drawdown ?? 6}"></label>
        <label class="field"><span>评分</span><input name="score" type="number" step="0.1" value="${master.score ?? 70}"></label>
        <label class="field"><span>扫描间隔秒</span><input name="scanIntervalSec" type="number" min="30" value="${master.scan_interval_sec || master.scanIntervalSec || 300}"></label>
        <label class="field"><span>启用</span><select name="enabled"><option value="1" ${master.enabled !== false ? "selected" : ""}>启用</option><option value="0" ${master.enabled === false ? "selected" : ""}>停用</option></select></label>
        <label class="field full"><span>扫描周期</span><input name="scanTimeframes" value="${csv(master.scan_timeframes || master.scanTimeframes)}" placeholder="5m, 15m, 1h"></label>
        <label class="field full"><span>触发事件</span><input name="triggerEvents" value="${csv(master.trigger_events || master.triggerEvents)}" placeholder="volume_spike, trend_pullback"></label>
        <label class="field full"><span>监控币种</span><input name="monitoredSymbols" value="${csv(master.monitored_symbols || master.monitoredSymbols)}" placeholder="BTC/USDT, ETH/USDT"></label>
        <label class="field full"><span>顾问逻辑画像</span><textarea name="logicProfile" rows="4">${master.logicProfile || master.logic_profile || ""}</textarea></label>
        <label class="field full"><span>规则 JSON</span><textarea name="rules" rows="10">${JSON.stringify(rules, null, 2)}</textarea></label>
        <div class="form-actions full">
          <button class="action-button primary" data-master-save type="submit">保存大师</button>
          <button class="action-button" data-master-cancel type="button">取消编辑</button>
        </div>
      </form>
    </section>
  `;
}

function renderMonitoring() {
  const rows = state.monitoring || [];
  return `
    <section class="table-card">
      <div class="section-head"><h2>大师监控策略</h2><span class="muted">扫描频率、触发事件和下一次看盘时间</span></div>
      <table class="data-table">
        <thead><tr><th>大师</th><th>状态</th><th>间隔</th><th>周期</th><th>币种</th><th>触发事件</th><th>活跃策略</th><th>下一次扫描</th></tr></thead>
        <tbody>
          ${rows.map((item) => `
            <tr>
              <td>${item.name}</td>
              <td>${badge(item.scanStatus)}</td>
              <td>${formatInterval(item.scan_interval_sec)}</td>
              <td>${(item.scan_timeframes || []).join(" / ")}</td>
              <td>${(item.monitored_symbols || []).join(" / ")}</td>
              <td>${(item.trigger_events || []).join(" / ")}</td>
              <td>${item.activeStrategies}</td>
              <td>${item.nextScanAt ? new Date(item.nextScanAt).toLocaleString() : "已停用"}</td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    </section>
  `;
}

function renderSources() {
  const rows = Object.values(state.sources || {});
  return `
    <section class="table-card">
      <div class="section-head">
        <div><h2>数据源状态</h2><span class="muted">真实行情、备用行情和链上数据接入状态</span></div>
        <button class="action-button primary" data-scan-now type="button">立即扫描 BTC</button>
      </div>
      <table class="data-table">
        <thead><tr><th>数据源</th><th>状态</th><th>模式</th><th>延迟</th><th>最近成功</th><th>错误</th></tr></thead>
        <tbody>
          ${rows.map((item) => `<tr><td>${item.name}</td><td>${badge(item.status)}</td><td>${item.mode}</td><td>${item.latency_ms}ms</td><td>${item.last_success_at ? new Date(item.last_success_at).toLocaleString() : "-"}</td><td>${item.last_error || "-"}</td></tr>`).join("")}
        </tbody>
      </table>
    </section>
  `;
}

function renderJobs() {
  return `
    <section class="table-card">
      <div class="section-head"><h2>任务队列</h2><span class="muted">扫描任务状态、重试和错误追踪</span></div>
      <table class="data-table">
        <thead><tr><th>类型</th><th>大师</th><th>币种</th><th>状态</th><th>次数</th><th>原因</th><th>完成时间</th></tr></thead>
        <tbody>
          ${(state.jobs || []).map((item) => `<tr><td>${item.type}</td><td>${item.master_id}</td><td>${item.symbol}</td><td>${badge(item.status)}</td><td>${item.attempts}/${item.max_attempts}</td><td>${item.reason}</td><td>${item.finished_at ? new Date(item.finished_at).toLocaleString() : "-"}</td></tr>`).join("") || `<tr><td colspan="7" class="muted">暂无任务</td></tr>`}
        </tbody>
      </table>
    </section>
  `;
}

function renderRuns() {
  return `
    <section class="table-card">
      <div class="section-head"><h2>扫描记录</h2><span class="muted">每位大师扫描后的方向、信心和特征摘要</span></div>
      <table class="data-table">
        <thead><tr><th>大师</th><th>币种</th><th>方向</th><th>信心</th><th>特征</th><th>策略</th><th>时间</th></tr></thead>
        <tbody>
          ${(state.runs || []).map((item) => `<tr><td>${item.master_id}</td><td>${item.symbol}</td><td>${badge(item.direction)}</td><td>${item.confidence}</td><td>${Object.entries(item.features || {}).slice(0, 4).map(([key, value]) => `${key}: ${value}`).join(" / ")}</td><td>${item.strategy_id || "未生成"}</td><td>${new Date(item.created_at).toLocaleString()}</td></tr>`).join("") || `<tr><td colspan="7" class="muted">暂无扫描记录</td></tr>`}
        </tbody>
      </table>
    </section>
  `;
}

function renderAiTasks() {
  return `
    <section class="table-card">
      <div class="section-head"><h2>AI 分析任务</h2><span class="muted">当前为规则引擎，可替换为外部 AI provider</span></div>
      <table class="data-table">
        <thead><tr><th>Provider</th><th>状态</th><th>Prompt</th><th>方向</th><th>信心</th><th>时间</th></tr></thead>
        <tbody>
          ${(state.aiTasks || []).map((item) => `<tr><td>${item.provider}</td><td>${badge(item.status)}</td><td>${item.prompt}</td><td>${item.response?.direction || "-"}</td><td>${item.response?.confidence || "-"}</td><td>${new Date(item.created_at).toLocaleString()}</td></tr>`).join("") || `<tr><td colspan="6" class="muted">暂无 AI 任务</td></tr>`}
        </tbody>
      </table>
    </section>
  `;
}

function renderHistory() {
  const rows = state.bootstrap?.history || [];
  return `
    <section class="table-card">
      <div class="section-head"><h2>历史战绩</h2><span class="muted">透明记录</span></div>
      <table class="data-table">
        <thead><tr><th>币种</th><th>大师</th><th>方向</th><th>结果</th><th>收益</th><th>用时</th></tr></thead>
        <tbody>
          ${rows.map((item) => `<tr><td>${item.symbol}</td><td>${item.master}</td><td>${badge(item.direction)}</td><td>${badge(item.outcome)}</td><td>${item.pnl}</td><td>${item.duration}</td></tr>`).join("")}
        </tbody>
      </table>
    </section>
  `;
}

function renderAudit() {
  const rows = state.auditLogs || [];
  return `
    <section class="table-card">
      <div class="section-head"><h2>审计日志</h2><span class="muted">最近 100 条后台操作</span></div>
      <table class="data-table">
        <thead><tr><th>动作</th><th>目标</th><th>操作者</th><th>时间</th><th>摘要</th></tr></thead>
        <tbody>
          ${rows.map((item) => `
            <tr>
              <td>${badge(item.action)}</td>
              <td>${item.target}</td>
              <td>${item.actor}</td>
              <td>${new Date(item.createdAt).toLocaleString()}</td>
              <td>${Object.entries(item.payload || {}).slice(0, 3).map(([key, value]) => `${key}: ${value}`).join(" / ")}</td>
            </tr>
          `).join("") || `<tr><td colspan="5" class="muted">暂无后台变更记录</td></tr>`}
        </tbody>
      </table>
    </section>
  `;
}

function render() {
  title.textContent = {
    overview: "总览",
    strategies: "策略管理",
    markets: "行情配置",
    masters: "大师管理",
    monitoring: "监控策略",
    sources: "数据源",
    jobs: "任务队列",
    runs: "扫描记录",
    ai: "AI任务",
    history: "历史战绩",
    audit: "审计日志",
  }[state.view];

  const views = {
    overview: renderOverview,
    strategies: renderStrategies,
    markets: renderMarkets,
    masters: renderMasters,
    monitoring: renderMonitoring,
    sources: renderSources,
    jobs: renderJobs,
    runs: renderRuns,
    ai: renderAiTasks,
    history: renderHistory,
    audit: renderAudit,
  };

  app.innerHTML = state.overview ? views[state.view]() : `<section class="panel"><h2>正在连接后台...</h2><p class="muted">${state.apiBase}</p></section>`;
  navButtons.forEach((button) => button.classList.toggle("active", button.dataset.adminView === state.view));
  if (state.toast) app.insertAdjacentHTML("beforeend", `<div class="toast">${state.toast}</div>`);
}

async function refresh(message) {
  try {
    await loadData();
    if (message) showToast(message);
    render();
  } catch (error) {
    app.innerHTML = `<section class="panel"><h2>后台连接失败</h2><p class="muted">${error.message}</p></section>`;
  }
}

document.addEventListener("click", async (event) => {
  const nav = event.target.closest("[data-admin-view]");
  if (nav) {
    state.view = nav.dataset.adminView;
    render();
    return;
  }

  const status = event.target.closest("[data-status]");
  if (status) {
    const [id, nextStatus] = status.dataset.status.split(":");
    await api(`/api/admin/strategies/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ status: nextStatus, result: nextStatus === "take_profit" ? "+1.8%" : "manual_review" }),
    });
    await refresh("策略状态已更新");
    return;
  }

  const market = event.target.closest("[data-market-boost]");
  if (market) {
    const symbol = market.dataset.marketBoost;
    await api(`/api/admin/markets/${encodeURIComponent(symbol)}`, {
      method: "PUT",
      body: JSON.stringify({ price: "69,001", change: "+3.10%", tag: "强势突破", long_count: 8, short_count: 1, wait_count: 3 }),
    });
    await refresh("行情已更新");
    return;
  }

  const master = event.target.closest("[data-master-score]");
  if (master) {
    const [id, score] = master.dataset.masterScore.split(":");
    await api(`/api/admin/masters/${id}`, {
      method: "PUT",
      body: JSON.stringify({ score: Number(score) }),
    });
    await refresh("大师评分已更新");
    return;
  }

  const masterNew = event.target.closest("[data-master-new]");
  if (masterNew) {
    state.editingMaster = emptyMaster();
    render();
    return;
  }

  const masterEdit = event.target.closest("[data-master-edit]");
  if (masterEdit) {
    const id = masterEdit.dataset.masterEdit;
    const item = (state.bootstrap?.masters || []).find((masterItem) => masterItem.id === id);
    state.editingMaster = { ...item, rules: state.bootstrap?.algorithmRules?.[id] || emptyMaster().rules };
    render();
    document.querySelector("#master-form")?.scrollIntoView({ behavior: "smooth", block: "start" });
    return;
  }

  const masterToggle = event.target.closest("[data-master-toggle]");
  if (masterToggle) {
    const [id, enabled] = masterToggle.dataset.masterToggle.split(":");
    await api(`/api/admin/masters/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ enabled: enabled === "1" }),
    });
    await refresh(enabled === "1" ? "大师已启用" : "大师已停用");
    return;
  }

  const masterCancel = event.target.closest("[data-master-cancel]");
  if (masterCancel) {
    state.editingMaster = null;
    render();
    return;
  }

  const scanNow = event.target.closest("[data-scan-now]");
  if (scanNow) {
    const topMaster = state.bootstrap?.masters?.[0]?.id || "pullback";
    await api("/api/admin/scan-now", {
      method: "POST",
      body: JSON.stringify({ masterId: topMaster, symbol: "BTC/USDT", reason: "admin_manual" }),
    });
    await refresh("扫描任务已完成");
    state.view = "runs";
    render();
    return;
  }

  const createDemo = event.target.closest("[data-create-demo]");
  if (createDemo) {
    await api("/api/strategies", {
      method: "POST",
      body: JSON.stringify({
        symbol: "BTC/USDT",
        masterId: "volume",
        direction: "long",
        timeframe: "5m",
        entry: "68,500-68,650",
        takeProfit: "69,100",
        stopLoss: "68,120",
        confidence: 71,
        risk: "medium",
        reason: "后台手动创建的放量突破演示策略",
      }),
    });
    await refresh("策略已创建");
  }
});

document.addEventListener("submit", async (event) => {
  if (event.target.id !== "master-form") return;
  event.preventDefault();
  const form = new FormData(event.target);
  let rules;
  try {
    rules = JSON.parse(form.get("rules"));
  } catch {
    showToast("规则 JSON 格式不正确");
    return;
  }
  const id = String(form.get("id")).trim();
  const payload = {
    id,
    name: String(form.get("name")).trim(),
    advisorName: String(form.get("advisorName")).trim(),
    logicProfile: String(form.get("logicProfile")).trim(),
    type: form.get("type"),
    fit: String(form.get("fit")).trim(),
    risk: form.get("risk"),
    version: String(form.get("version")).trim(),
    win: Number(form.get("win")),
    payoff: Number(form.get("payoff")),
    drawdown: Number(form.get("drawdown")),
    score: Number(form.get("score")),
    enabled: form.get("enabled") === "1",
    scanIntervalSec: Number(form.get("scanIntervalSec")),
    scanTimeframes: parseCsv(String(form.get("scanTimeframes"))),
    triggerEvents: parseCsv(String(form.get("triggerEvents"))),
    monitoredSymbols: parseCsv(String(form.get("monitoredSymbols"))),
    rules,
  };
  const exists = (state.bootstrap?.masters || []).some((item) => item.id === id);
  await api(exists ? `/api/admin/masters/${id}` : "/api/admin/masters", {
    method: exists ? "PUT" : "POST",
    body: JSON.stringify(payload),
  });
  state.editingMaster = null;
  await refresh(exists ? "大师已更新" : "大师已创建");
});

saveApi.addEventListener("click", async () => {
  state.apiBase = apiInput.value.trim();
  state.adminToken = tokenInput.value.trim();
  localStorage.setItem("ATM_ADMIN_API_BASE", state.apiBase);
  localStorage.setItem("ATM_ADMIN_TOKEN", state.adminToken);
  await refresh("API 已连接");
});

render();
refresh();
