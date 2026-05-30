# AI Trading Masters Backend

标准库 Python 后端，无外部依赖，使用 SQLite 存储核心业务数据。

## 启动

```bash
ATM_HOST=127.0.0.1 ATM_PORT=8787 ATM_DB_PATH=backend.sqlite3 python3 -m backend.app
```

生产环境建议启用后台 token 和 CORS 白名单：

```bash
ATM_ADMIN_TOKEN=replace-with-secret ATM_ALLOWED_ORIGINS=https://your-h5-domain.com python3 -m backend.app
```

真实数据和扫描调度：

```bash
ATM_DATA_MODE=live \
ATM_SCHEDULER=1 \
ATM_SCAN_TICK_SEC=30 \
ATM_BINANCE_BASE_URL=https://fapi.binance.com \
ATM_COINGECKO_BASE_URL=https://api.coingecko.com/api/v3 \
ATM_AI_PROVIDER=rule_engine \
python3 -m backend.app
```

健康检查：

```bash
curl http://127.0.0.1:8787/api/health
```

前端连接后端：

```html
<script>
  window.ATM_API_BASE = "http://127.0.0.1:8787";
</script>
```

或在浏览器控制台设置：

```js
localStorage.setItem("ATM_API_BASE", "http://127.0.0.1:8787");
location.reload();
```

## API

- `GET /api/admin/overview`
- `GET /api/admin/audit-logs`
- `GET /api/admin/monitoring/masters`
- `GET /api/admin/data-sources`
- `GET /api/admin/scan-jobs`
- `GET /api/admin/scan-runs`
- `GET /api/admin/ai-tasks`
- `POST /api/admin/scan-now`
- `POST /api/admin/masters`
- `PUT /api/admin/markets/:symbol`
- `PUT /api/admin/masters/:id`
- `PATCH /api/admin/masters/:id/status`
- `PATCH /api/admin/strategies/:id`
- `GET /api/health`
- `GET /api/bootstrap`
- `GET /api/markets`
- `GET /api/masters`
- `GET /api/masters/:id/rules`
- `GET /api/strategies`
- `GET /api/strategies?symbol=BTC/USDT`
- `POST /api/strategies`
- `PATCH /api/strategies/:id/status`
- `GET /api/rankings?window=7d`
- `GET /api/history`
- `GET /api/preferences/:userId`
- `PUT /api/preferences/:userId`

## 数据表

- `masters`
- `master_rules`
- `markets`
- `strategies`
- `history`
- `preferences`
- `audit_logs`
- `data_source_status`
- `market_snapshots`
- `funding_snapshots`
- `open_interest_snapshots`
- `liquidation_events`
- `onchain_events`
- `scan_jobs`
- `master_scan_runs`
- `ai_analysis_tasks`

## 生产化建议

这个后端适合 MVP 和静态产品联调。真实商业上线建议进一步加入：

- 用户账号、分级权限和后台二次验证
- 真实行情数据接入和队列
- AI 调用服务、模型版本管理和策略回放
- 速率限制
- 错误监控
- 数据备份
- 合规风控审核
