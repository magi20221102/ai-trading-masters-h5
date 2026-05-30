# Real Data Scan Engine Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first production-capable real market data, AI task queue, and scheduled master scanning loop for AI Trading Masters.

**Architecture:** Keep the current dependency-light Python backend and static H5/admin frontend. Add focused backend adapters for Binance, CoinGecko, on-chain placeholders, a SQLite-backed queue, scan run persistence, and admin endpoints. The scheduler is opt-in via `ATM_SCHEDULER=1` and can also be triggered manually from admin.

**Tech Stack:** Python standard library, SQLite, HTTP REST, static HTML/CSS/JS, Binance Futures public REST, CoinGecko fallback API, optional Etherscan API key.

---

### Task 1: Backend Data Model And Contracts

**Files:**
- Modify: `tests/test_backend.py`
- Modify: `backend/app.py`

- [ ] **Step 1: Write failing backend tests**

Add tests for data-source status, scan jobs, manual scan, scan runs, AI tasks, and market-data snapshots.

- [ ] **Step 2: Verify RED**

Run: `python3 -m unittest tests/test_backend.py`
Expected: fails because `/api/admin/data-sources`, `/api/admin/scan-now`, `/api/admin/scan-jobs`, `/api/admin/scan-runs`, and `/api/admin/ai-tasks` do not exist.

- [ ] **Step 3: Implement schema and endpoints**

Add tables: `market_snapshots`, `funding_snapshots`, `open_interest_snapshots`, `liquidation_events`, `onchain_events`, `scan_jobs`, `master_scan_runs`, `ai_analysis_tasks`, `data_source_status`.

- [ ] **Step 4: Verify GREEN**

Run: `python3 -m unittest tests/test_backend.py`
Expected: all tests pass.

### Task 2: Data Source Adapters

**Files:**
- Modify: `backend/app.py`
- Modify: `tests/test_backend.py`

- [ ] **Step 1: Write failing adapter tests**

Test deterministic fallback fetches for Binance-style market, funding, OI, liquidation, on-chain, and CoinGecko fallback snapshots without needing network.

- [ ] **Step 2: Implement adapters**

Add `MarketDataAdapter` with network methods using public endpoints and deterministic fallback methods for unavailable network/API keys.

- [ ] **Step 3: Verify**

Run: `python3 -m unittest tests/test_backend.py`

### Task 3: Scan Engine And Queue

**Files:**
- Modify: `backend/app.py`
- Modify: `scripts/check-backend.mjs`

- [ ] **Step 1: Write failing queue test**

Manual scan creates a job, records one scan run, creates one AI analysis task, writes snapshots, and may create a strategy candidate.

- [ ] **Step 2: Implement minimal scan engine**

Add job enqueue, job execution, master due checks, `run_master_scan`, simple rule-based strategy generation, and status persistence.

- [ ] **Step 3: Verify**

Run: `python3 -m unittest tests/test_backend.py && node scripts/check-backend.mjs`

### Task 4: Admin UI

**Files:**
- Modify: `admin.html`
- Modify: `admin.js`
- Modify: `admin.css`
- Modify: `prototype.test.mjs`
- Modify: `scripts/check-dist.mjs`

- [ ] **Step 1: Write failing prototype assertions**

Admin must contain views for data sources, scan jobs, scan runs, AI tasks, and manual scan action.

- [ ] **Step 2: Implement UI**

Add nav items, render tables, manual scan button, and refresh wiring.

- [ ] **Step 3: Verify**

Run: `node prototype.test.mjs && node scripts/build.mjs && node scripts/check-dist.mjs`

### Task 5: Runtime And Docs

**Files:**
- Modify: `backend/README.md`
- Modify: `backend/DEPLOYMENT.md`
- Modify: `scripts/check-backend.mjs`

- [ ] **Step 1: Document environment**

Document `ATM_SCHEDULER`, `ATM_DATA_MODE`, `ATM_BINANCE_BASE_URL`, `ATM_COINGECKO_BASE_URL`, `ATM_ETHERSCAN_API_KEY`, and `ATM_SCAN_TICK_SEC`.

- [ ] **Step 2: Final verification**

Run: `python3 -m unittest tests/test_backend.py && node prototype.test.mjs && node --check app.js && node --check admin.js && python3 -m py_compile backend/app.py && SITE_URL=https://demo.ai-trading-masters.example node scripts/build.mjs && node scripts/check-dist.mjs && node scripts/check-backend.mjs`

Expected: all checks pass with clean output.
