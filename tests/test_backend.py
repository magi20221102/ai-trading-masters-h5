import json
import os
import tempfile
import unittest
from pathlib import Path

from backend.app import create_app


class BackendContractTest(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test.sqlite3"
        self.app = create_app(str(self.db_path))

    def tearDown(self):
        self.tmpdir.cleanup()

    def request(self, method, path, body=None, headers=None):
        return self.app.handle(
            method,
            path,
            body=json.dumps(body).encode("utf-8") if body is not None else None,
            headers=headers or {},
        )

    def test_health_and_bootstrap_data(self):
        status, headers, body = self.request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["status"], "ok")
        self.assertEqual(headers["Access-Control-Allow-Origin"], "*")

        status, _, body = self.request("GET", "/api/bootstrap")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertGreaterEqual(len(data["masters"]), 6)
        self.assertGreaterEqual(len(data["markets"]), 4)
        self.assertGreaterEqual(len(data["strategies"]), 3)
        self.assertIn("pullback", data["algorithmRules"])

    def test_strategy_lifecycle(self):
        create_payload = {
            "symbol": "BTC/USDT",
            "masterId": "pullback",
            "direction": "long",
            "timeframe": "15m",
            "entry": "68,200-68,400",
            "takeProfit": "69,100 / 69,800",
            "stopLoss": "67,800",
            "confidence": 78,
            "risk": "medium",
            "reason": "Pullback confirmation",
        }
        status, _, body = self.request("POST", "/api/strategies", create_payload)
        self.assertEqual(status, 201)
        strategy = json.loads(body)
        self.assertEqual(strategy["status"], "waiting_entry")

        status, _, body = self.request("PATCH", f"/api/strategies/{strategy['id']}/status", {
            "status": "take_profit",
            "result": "+1.8%",
        })
        self.assertEqual(status, 200)
        updated = json.loads(body)
        self.assertEqual(updated["status"], "take_profit")
        self.assertEqual(updated["result"], "+1.8%")

    def test_rankings_history_preferences_and_errors(self):
        status, _, body = self.request("GET", "/api/rankings?window=7d")
        self.assertEqual(status, 200)
        rankings = json.loads(body)
        self.assertGreaterEqual(len(rankings), 6)
        self.assertGreaterEqual(rankings[0]["score"], rankings[-1]["score"])

        status, _, body = self.request("GET", "/api/history")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(len(json.loads(body)), 4)

        status, _, body = self.request("PUT", "/api/preferences/demo-user", {
            "language": "en",
            "cyclePreference": "intraday",
            "riskPreference": "balanced",
            "watchlist": ["BTC/USDT", "ETH/USDT"],
        })
        self.assertEqual(status, 200)
        prefs = json.loads(body)
        self.assertEqual(prefs["language"], "en")
        self.assertEqual(prefs["watchlist"], ["BTC/USDT", "ETH/USDT"])

        status, _, body = self.request("GET", "/api/not-found")
        self.assertEqual(status, 404)
        self.assertIn("error", json.loads(body))

    def test_admin_overview_and_management_actions(self):
        status, _, body = self.request("GET", "/api/admin/overview")
        self.assertEqual(status, 200)
        overview = json.loads(body)
        self.assertGreaterEqual(overview["totals"]["masters"], 6)
        self.assertGreaterEqual(overview["totals"]["strategies"], 3)
        self.assertIn("statusBreakdown", overview)

        status, _, body = self.request("PUT", "/api/admin/markets/BTC%2FUSDT", {
            "price": "69,001",
            "change": "+3.10%",
            "tag": "强势突破",
            "long_count": 8,
            "short_count": 1,
            "wait_count": 3,
        })
        self.assertEqual(status, 200)
        market = json.loads(body)
        self.assertEqual(market["price"], "69,001")
        self.assertEqual(market["tag"], "强势突破")

        status, _, body = self.request("PUT", "/api/admin/masters/pullback", {
            "score": 95,
            "fit": "趋势回踩确认",
            "risk": "balanced",
        })
        self.assertEqual(status, 200)
        master = json.loads(body)
        self.assertEqual(master["score"], 95)
        self.assertEqual(master["fit"], "趋势回踩确认")

        status, _, body = self.request("PATCH", "/api/admin/strategies/btc-long", {
            "status": "paused",
            "result": "manual_review",
        })
        self.assertEqual(status, 200)
        strategy = json.loads(body)
        self.assertEqual(strategy["status"], "paused")
        self.assertEqual(strategy["result"], "manual_review")

    def test_admin_security_cors_and_audit(self):
        self.app.admin_token = "secret-token"
        self.app.allowed_origins = ["https://app.example.com"]
        request_headers = {"Origin": "https://app.example.com"}

        status, headers, body = self.request("GET", "/api/admin/overview", headers=request_headers)
        self.assertEqual(status, 401)
        self.assertEqual(headers["Access-Control-Allow-Origin"], "https://app.example.com")
        self.assertIn("Unauthorized", json.loads(body)["error"])

        authed_headers = {**request_headers, "X-Admin-Token": "secret-token"}
        status, _, body = self.request("GET", "/api/admin/overview", headers=authed_headers)
        self.assertEqual(status, 200)
        self.assertIn("totals", json.loads(body))

        status, _, _ = self.request("PUT", "/api/admin/markets/BTC%2FUSDT", {
            "price": "70,100",
            "change": "+4.00%",
            "tag": "审计测试",
        }, headers=authed_headers)
        self.assertEqual(status, 200)

        status, _, body = self.request("GET", "/api/admin/audit-logs", headers=authed_headers)
        self.assertEqual(status, 200)
        logs = json.loads(body)
        self.assertEqual(logs[0]["action"], "market.update")
        self.assertEqual(logs[0]["target"], "BTC/USDT")

    def test_masters_are_operational_and_manageable(self):
        status, _, body = self.request("GET", "/api/bootstrap")
        self.assertEqual(status, 200)
        bootstrap = json.loads(body)
        self.assertGreaterEqual(len(bootstrap["masters"]), 10)
        for master in bootstrap["masters"]:
            self.assertIn(master["id"], bootstrap["algorithmRules"])
            self.assertIn("advisorName", master)
            self.assertIn("displayName", master)
            self.assertIn("logicProfile", master)
            self.assertIn("performance", master)
            self.assertIn("logicWinRate", master["performance"])
            self.assertIn("scan_interval_sec", master)
            self.assertIn("scan_timeframes", master)
            self.assertIn("trigger_events", master)
            self.assertIn("monitored_symbols", master)
            self.assertIn("enabled", master)
        pullback = next(master for master in bootstrap["masters"] if master["id"] == "pullback")
        self.assertEqual(pullback["advisorName"], "林澈")
        self.assertIn("回调低吸派", pullback["displayName"])

        status, _, body = self.request("GET", "/api/admin/monitoring/masters")
        self.assertEqual(status, 200)
        monitoring = json.loads(body)
        self.assertGreaterEqual(len(monitoring), 10)
        self.assertIn("nextScanAt", monitoring[0])
        self.assertIn("activeStrategies", monitoring[0])

        create_payload = {
            "id": "custom_sentiment",
            "name": "情绪反转派",
            "advisorName": "秦问夏",
            "logicProfile": "借鉴顶级反转交易者的极端情绪识别框架，只在一致预期衰竭后行动。",
            "type": "event",
            "fit": "极端情绪反转",
            "win": 59,
            "payoff": 1.9,
            "drawdown": 9.2,
            "score": 74,
            "risk": "aggressive",
            "enabled": True,
            "scanIntervalSec": 300,
            "scanTimeframes": ["5m", "15m", "1h"],
            "triggerEvents": ["sentiment_extreme", "volume_spike"],
            "monitoredSymbols": ["BTC/USDT", "ETH/USDT"],
            "version": "v1.0.0",
            "rules": {
                "sources": ["情绪指标", "量价反转"],
                "scan": "5分钟扫描情绪极值",
                "regime": "极端一致预期后的反向修复",
                "indicators": ["多空比", "成交量", "长影线"],
                "entry": ["情绪达到极值", "价格不再创新低或新高"],
                "stop": ["突破情绪极值对应价格"],
                "takeProfit": ["回归均值区域"],
                "wait": ["情绪不极端时观望"],
            },
        }
        status, _, body = self.request("POST", "/api/admin/masters", create_payload)
        self.assertEqual(status, 201)
        created = json.loads(body)
        self.assertEqual(created["id"], "custom_sentiment")
        self.assertEqual(created["advisorName"], "秦问夏")
        self.assertIn("极端情绪", created["logicProfile"])
        self.assertEqual(created["scan_timeframes"], ["5m", "15m", "1h"])

        status, _, body = self.request("PATCH", "/api/admin/masters/custom_sentiment/status", {"enabled": False})
        self.assertEqual(status, 200)
        disabled = json.loads(body)
        self.assertFalse(disabled["enabled"])

        status, _, body = self.request("GET", "/api/masters/custom_sentiment/rules")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["regime"], "极端一致预期后的反向修复")

    def test_master_performance_tracks_logic_win_rate_from_strategy_history(self):
        status, _, body = self.request("POST", "/api/strategies", {
            "symbol": "BTC/USDT",
            "masterId": "volume",
            "direction": "long",
            "timeframe": "5m",
            "entry": "73700-73800",
            "takeProfit": "74200",
            "stopLoss": "73400",
            "confidence": 70,
            "risk": "medium",
            "reason": "volume confirmation",
        })
        self.assertEqual(status, 201)
        winner = json.loads(body)
        status, _, _ = self.request("PATCH", f"/api/strategies/{winner['id']}/status", {
            "status": "take_profit",
            "result": "+0.8%",
        })
        self.assertEqual(status, 200)

        status, _, body = self.request("POST", "/api/strategies", {
            "symbol": "ETH/USDT",
            "masterId": "volume",
            "direction": "short",
            "timeframe": "5m",
            "entry": "2010-2020",
            "takeProfit": "1980",
            "stopLoss": "2035",
            "confidence": 66,
            "risk": "medium",
            "reason": "failed breakout",
        })
        self.assertEqual(status, 201)
        loser = json.loads(body)
        status, _, _ = self.request("PATCH", f"/api/strategies/{loser['id']}/status", {
            "status": "stop_loss",
            "result": "-0.4%",
        })
        self.assertEqual(status, 200)

        status, _, body = self.request("GET", "/api/rankings?window=7d")
        self.assertEqual(status, 200)
        volume = next(master for master in json.loads(body) if master["id"] == "volume")
        self.assertEqual(volume["performance"]["winCount"], 1)
        self.assertEqual(volume["performance"]["lossCount"], 1)
        self.assertEqual(volume["performance"]["completedStrategies"], 2)
        self.assertEqual(volume["performance"]["logicWinRate"], 50.0)

    def test_real_data_queue_and_manual_scan_flow(self):
        status, _, body = self.request("GET", "/api/admin/data-sources")
        self.assertEqual(status, 200)
        sources = json.loads(body)
        self.assertIn("binance_futures", sources)
        self.assertIn("coingecko", sources)
        self.assertIn("onchain", sources)

        status, _, body = self.request("POST", "/api/admin/scan-now", {
            "masterId": "volume",
            "symbol": "BTC/USDT",
            "reason": "contract-test",
        })
        self.assertEqual(status, 201)
        scan = json.loads(body)
        self.assertEqual(scan["job"]["status"], "completed")
        self.assertEqual(scan["run"]["master_id"], "volume")
        self.assertEqual(scan["run"]["symbol"], "BTC/USDT")
        self.assertGreaterEqual(scan["run"]["confidence"], 50)
        self.assertIn(scan["run"]["direction"], ["long", "short", "wait"])
        self.assertIn("market", scan["snapshots"])
        self.assertIn("funding", scan["snapshots"])
        self.assertIn("openInterest", scan["snapshots"])
        self.assertIn("liquidations", scan["snapshots"])
        self.assertIn("onchain", scan["snapshots"])

        status, _, body = self.request("GET", "/api/admin/scan-jobs")
        self.assertEqual(status, 200)
        jobs = json.loads(body)
        self.assertEqual(jobs[0]["type"], "master_scan")
        self.assertEqual(jobs[0]["status"], "completed")

        status, _, body = self.request("GET", "/api/admin/scan-runs")
        self.assertEqual(status, 200)
        runs = json.loads(body)
        self.assertEqual(runs[0]["master_id"], "volume")
        self.assertIn("features", runs[0])

        status, _, body = self.request("GET", "/api/admin/ai-tasks")
        self.assertEqual(status, 200)
        tasks = json.loads(body)
        self.assertEqual(tasks[0]["provider"], "rule_engine")
        self.assertEqual(tasks[0]["status"], "completed")

    def test_manual_scan_updates_market_monitor_price(self):
        status, _, body = self.request("POST", "/api/admin/scan-now", {
            "masterId": "volume",
            "symbol": "BTC/USDT",
            "reason": "price-sync-test",
        })
        self.assertEqual(status, 201)
        scan = json.loads(body)
        snapshot_price = scan["snapshots"]["market"]["price"]

        status, _, body = self.request("GET", "/api/markets")
        self.assertEqual(status, 200)
        markets = json.loads(body)
        btc = next(item for item in markets if item["symbol"] == "BTC/USDT")
        self.assertEqual(float(btc["price"].replace(",", "")), snapshot_price)

    def test_bootstrap_refreshes_market_prices_from_snapshots(self):
        def fake_snapshot(symbol):
            price_map = {
                "BTC/USDT": 73744.0,
                "ETH/USDT": 2020.0,
                "SOL/USDT": 179.25,
                "BNB/USDT": 695.5,
            }
            return {
                "id": f"snapshot-{symbol}",
                "symbol": symbol,
                "source": "test_market",
                "price": price_map[symbol],
                "change_pct": 1.25,
                "volume": 1000.0,
                "high": price_map[symbol] * 1.01,
                "low": price_map[symbol] * 0.99,
                "payload": {"test": True},
                "created_at": 123456789,
            }

        self.app.fetch_market_snapshot = fake_snapshot
        status, _, body = self.request("GET", "/api/bootstrap")
        self.assertEqual(status, 200)
        data = json.loads(body)
        btc = next(item for item in data["markets"] if item["symbol"] == "BTC/USDT")
        eth = next(item for item in data["markets"] if item["symbol"] == "ETH/USDT")
        self.assertEqual(btc["price"], "73,744")
        self.assertEqual(eth["price"], "2,020")

    def test_live_market_snapshot_falls_back_to_coingecko_when_binance_is_blocked(self):
        old_mode = os.environ.get("ATM_DATA_MODE")
        os.environ["ATM_DATA_MODE"] = "live"

        def fake_http_json(url):
            if "fapi.binance.com" in url:
                raise RuntimeError("HTTP Error 451")
            if "api.coingecko.com" in url:
                return {
                    "bitcoin": {
                        "usd": 73744.0,
                        "usd_24h_change": 0.838,
                        "usd_24h_vol": 9348783515.46,
                    }
                }
            raise AssertionError(url)

        self.app.http_json = fake_http_json
        try:
            snapshot = self.app.fetch_market_snapshot("BTC/USDT")
        finally:
            if old_mode is None:
                os.environ.pop("ATM_DATA_MODE", None)
            else:
                os.environ["ATM_DATA_MODE"] = old_mode

        self.assertEqual(snapshot["source"], "coingecko")
        self.assertEqual(snapshot["price"], 73744.0)
        self.assertEqual(snapshot["change_pct"], 0.838)

    def test_live_market_snapshot_uses_coinbase_when_binance_and_coingecko_fail(self):
        old_mode = os.environ.get("ATM_DATA_MODE")
        os.environ["ATM_DATA_MODE"] = "live"

        def fake_http_json(url):
            if "fapi.binance.com" in url:
                raise RuntimeError("HTTP Error 451")
            if "api.coingecko.com" in url:
                raise RuntimeError("HTTP Error 429")
            if "api.exchange.coinbase.com/products/BTC-USD/ticker" in url:
                return {"price": "73700.02", "volume": "8084.18"}
            if "api.exchange.coinbase.com/products/BTC-USD/stats" in url:
                return {"open": "73023.84", "high": "74224.84", "low": "72364.13", "volume": "8084.91"}
            raise AssertionError(url)

        self.app.http_json = fake_http_json
        try:
            snapshot = self.app.fetch_market_snapshot("BTC/USDT")
        finally:
            if old_mode is None:
                os.environ.pop("ATM_DATA_MODE", None)
            else:
                os.environ["ATM_DATA_MODE"] = old_mode

        self.assertEqual(snapshot["source"], "coinbase_spot")
        self.assertEqual(snapshot["price"], 73700.02)
        self.assertAlmostEqual(snapshot["change_pct"], 0.926, places=3)


if __name__ == "__main__":
    unittest.main()
