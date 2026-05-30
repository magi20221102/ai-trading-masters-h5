# Backend Deployment

The backend is a dependency-free Python 3 service using SQLite.

## Local

```bash
ATM_HOST=0.0.0.0 ATM_PORT=8787 ATM_DB_PATH=/data/atm.sqlite3 python3 -m backend.app
```

## Environment Variables

- `ATM_HOST`: bind host, default `127.0.0.1`
- `ATM_PORT`: bind port, default `8787`
- `ATM_DB_PATH`: SQLite file path, default `backend.sqlite3`
- `ATM_ADMIN_TOKEN`: required admin token for `/api/admin/*` in production
- `ATM_ALLOWED_ORIGINS`: comma-separated frontend origins, for example `https://your-h5-domain.com`
- `ATM_ACCESS_LOG`: set `1` to enable access logs
- `ATM_DATA_MODE`: `fallback` for deterministic local data, `live` for public market APIs
- `ATM_SCHEDULER`: set `1` to start the built-in master scan scheduler
- `ATM_SCAN_TICK_SEC`: scheduler polling interval, default `30`
- `ATM_BINANCE_BASE_URL`: default `https://fapi.binance.com`
- `ATM_COINGECKO_BASE_URL`: default `https://api.coingecko.com/api/v3`
- `ATM_ETHERSCAN_API_KEY`: optional key for on-chain adapter enrichment
- `ATM_AI_PROVIDER`: default `rule_engine`; reserve this for an external AI provider integration

## Reverse Proxy

For production, put the service behind Nginx, Caddy, Cloudflare Tunnel, Fly.io, Render, Railway, or a container platform.

Recommended:

- terminate HTTPS at the proxy
- add request size limits
- add rate limiting
- back up the SQLite file
- restrict CORS to your frontend domain
- keep `ATM_ADMIN_TOKEN` in your hosting secret manager, not in frontend code
- move AI calls and exchange API credentials to server-side jobs
- run `ATM_DATA_MODE=fallback` until exchange API rate limits, logging, and retries are monitored in production
- keep the first release read-only: do not store user exchange keys or place orders from this service

## Frontend API Connection

Use:

```text
https://your-h5-domain.com?api=https://your-api-domain.com
```

The frontend falls back to local static demo data if the backend is unavailable.
