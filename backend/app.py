from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
import uuid
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, Optional, Tuple
from urllib.request import Request, urlopen
from urllib.parse import parse_qs, urlencode, unquote, urlparse


JsonDict = Dict[str, Any]
Response = Tuple[int, Dict[str, str], bytes]


MASTERS = [
    {"id": "pullback", "name": "回调低吸派", "type": "intraday", "fit": "趋势回踩", "win": 72, "payoff": 1.8, "drawdown": 6.2, "score": 92, "risk": "balanced", "enabled": 1, "scan_interval_sec": 300, "scan_timeframes": ["5m", "15m", "1h"], "trigger_events": ["trend_pullback", "support_retest"], "monitored_symbols": ["BTC/USDT", "ETH/USDT", "BNB/USDT"], "version": "v1.2.0"},
    {"id": "volume", "name": "量价共振派", "type": "scalping", "fit": "放量突破", "win": 68, "payoff": 1.6, "drawdown": 7.4, "score": 86, "risk": "balanced", "enabled": 1, "scan_interval_sec": 180, "scan_timeframes": ["1m", "5m", "15m"], "trigger_events": ["volume_spike", "breakout_retest"], "monitored_symbols": ["BTC/USDT", "ETH/USDT", "SOL/USDT"], "version": "v1.1.0"},
    {"id": "trend", "name": "趋势突破派", "type": "intraday", "fit": "单边趋势", "win": 64, "payoff": 1.7, "drawdown": 8.1, "score": 81, "risk": "balanced", "enabled": 1, "scan_interval_sec": 600, "scan_timeframes": ["15m", "1h", "4h"], "trigger_events": ["channel_breakout", "atr_expand"], "monitored_symbols": ["BTC/USDT", "ETH/USDT", "SOL/USDT"], "version": "v1.1.0"},
    {"id": "funding", "name": "资金费率派", "type": "event", "fit": "多空拥挤", "win": 61, "payoff": 1.5, "drawdown": 5.9, "score": 77, "risk": "cautious", "enabled": 1, "scan_interval_sec": 1200, "scan_timeframes": ["15m", "1h"], "trigger_events": ["funding_extreme", "oi_spike"], "monitored_symbols": ["BTC/USDT", "ETH/USDT"], "version": "v1.0.0"},
    {"id": "risk", "name": "保守风控派", "type": "swing", "fit": "高风险行情", "win": 60, "payoff": 1.3, "drawdown": 3.8, "score": 75, "risk": "cautious", "enabled": 1, "scan_interval_sec": 3600, "scan_timeframes": ["1h", "4h", "1d"], "trigger_events": ["risk_reward_pass", "volatility_filter"], "monitored_symbols": ["BTC/USDT", "ETH/USDT", "BNB/USDT"], "version": "v1.0.0"},
    {"id": "liquidation", "name": "爆仓猎手派", "type": "scalping", "fit": "高波动插针", "win": 58, "payoff": 2.1, "drawdown": 11.6, "score": 73, "risk": "aggressive", "enabled": 1, "scan_interval_sec": 60, "scan_timeframes": ["1m", "5m"], "trigger_events": ["liquidation_cluster", "wick_reclaim"], "monitored_symbols": ["BTC/USDT", "ETH/USDT", "SOL/USDT"], "version": "v1.0.0"},
    {"id": "range", "name": "箱体均值派", "type": "swing", "fit": "震荡区间", "win": 63, "payoff": 1.35, "drawdown": 4.8, "score": 76, "risk": "cautious", "enabled": 1, "scan_interval_sec": 900, "scan_timeframes": ["15m", "1h", "4h"], "trigger_events": ["range_edge_touch", "mean_reversion"], "monitored_symbols": ["BTC/USDT", "ETH/USDT", "BNB/USDT"], "version": "v1.0.0"},
    {"id": "multi_timeframe", "name": "多周期共振派", "type": "swing", "fit": "大小周期一致", "win": 66, "payoff": 1.65, "drawdown": 6.8, "score": 83, "risk": "balanced", "enabled": 1, "scan_interval_sec": 900, "scan_timeframes": ["15m", "1h", "4h", "1d"], "trigger_events": ["timeframe_alignment", "momentum_confirm"], "monitored_symbols": ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT"], "version": "v1.0.0"},
    {"id": "sentiment", "name": "情绪反转派", "type": "event", "fit": "极端情绪反转", "win": 59, "payoff": 1.9, "drawdown": 9.2, "score": 74, "risk": "aggressive", "enabled": 1, "scan_interval_sec": 300, "scan_timeframes": ["5m", "15m", "1h"], "trigger_events": ["sentiment_extreme", "volume_spike"], "monitored_symbols": ["BTC/USDT", "ETH/USDT"], "version": "v1.0.0"},
    {"id": "onchain", "name": "链上事件派", "type": "event", "fit": "链上异动", "win": 57, "payoff": 1.75, "drawdown": 8.6, "score": 71, "risk": "balanced", "enabled": 1, "scan_interval_sec": 1800, "scan_timeframes": ["1h", "4h", "1d"], "trigger_events": ["exchange_inflow", "whale_transfer"], "monitored_symbols": ["BTC/USDT", "ETH/USDT"], "version": "v1.0.0"},
]

MASTER_ADVISORS = {
    "pullback": {
        "advisor_name": "林澈",
        "logic_profile": "吸收顶级趋势交易者的回撤入场思想，只在主趋势未破坏时等待第一次高质量回踩。",
    },
    "volume": {
        "advisor_name": "周衍",
        "logic_profile": "借鉴量价与供需分析框架，要求价格突破、成交量扩张、回踩确认三者共振。",
    },
    "trend": {
        "advisor_name": "许峥",
        "logic_profile": "采用通道突破和ATR风控思想，接受小亏损，专注捕捉少数强趋势段。",
    },
    "funding": {
        "advisor_name": "沈砚",
        "logic_profile": "以资金费率和持仓量识别拥挤交易，重点寻找多空一致后的反向风险。",
    },
    "liquidation": {
        "advisor_name": "顾临",
        "logic_profile": "围绕清算热区、插针和快速收回构建短线反应系统，只在流动性扫单后行动。",
    },
    "risk": {
        "advisor_name": "程守一",
        "logic_profile": "先计算最坏亏损，再评估收益空间；盈亏比、仓位和失效条件不合格则放弃。",
    },
    "range": {
        "advisor_name": "陆衡",
        "logic_profile": "用均值回归和区间边界思想处理震荡行情，只在箱体上下沿寻找不对称机会。",
    },
    "multi_timeframe": {
        "advisor_name": "韩知远",
        "logic_profile": "以大周期定方向、小周期找触发为核心，要求趋势、结构和动能在多个周期共振。",
    },
    "sentiment": {
        "advisor_name": "江野",
        "logic_profile": "观察多空比、情绪极值和价格衰竭，等待一致预期失败后的反转确认。",
    },
    "onchain": {
        "advisor_name": "孟观澜",
        "logic_profile": "结合交易所流入、巨鲸转账和稳定币流向，判断链上资金是否支持价格结构。",
    },
}

MARKETS = [
    {"symbol": "BTC/USDT", "price": "68,420", "change": "+2.31%", "tag": "趋势回踩", "long_count": 7, "short_count": 2, "wait_count": 3},
    {"symbol": "ETH/USDT", "price": "3,742", "change": "+0.84%", "tag": "箱体上沿", "long_count": 3, "short_count": 2, "wait_count": 7},
    {"symbol": "SOL/USDT", "price": "176.8", "change": "-1.12%", "tag": "高波动回落", "long_count": 2, "short_count": 6, "wait_count": 4},
    {"symbol": "BNB/USDT", "price": "612.4", "change": "+0.42%", "tag": "低波动整理", "long_count": 4, "short_count": 2, "wait_count": 6},
]

ALGORITHM_RULES = {
    "pullback": {
        "sources": ["趋势跟随", "价格行为", "均线回踩"],
        "scan": "5分钟轻量扫描；15m/1h K线收盘后深度分析",
        "regime": "上升趋势中的第一次或第二次回踩",
        "indicators": ["EMA20/EMA60", "RSI 45-60 回升", "缩量回踩", "支撑位确认"],
        "entry": ["趋势向上", "价格回踩关键均线或突破位", "回踩缩量且反弹放量"],
        "stop": ["止损放在回踩低点或关键支撑下方", "15m 收盘跌破失效位则结束"],
        "takeProfit": ["第一止盈看前高或 1R-1.5R", "第二止盈看突破延续位或 2R"],
        "wait": ["趋势不清晰时观望", "资金费率过热时观望"],
    },
    "volume": {
        "sources": ["Wyckoff量价", "突破确认", "成交量异常"],
        "scan": "1-3分钟扫描成交量；放量突破时触发深度分析",
        "regime": "区间突破、放量延续、关键位争夺",
        "indicators": ["成交量均值", "实体K线", "突破位", "回踩确认"],
        "entry": ["突破区间边界", "成交量大于均量 1.3 倍", "回踩不跌回突破位"],
        "stop": ["止损放在突破位下方", "跌回区间则假突破失效"],
        "takeProfit": ["第一止盈看箱体等幅目标", "第二止盈看量能衰减"],
        "wait": ["无量突破不出策略", "连续长影线等待收盘确认"],
    },
    "trend": {
        "sources": ["海龟交易", "通道突破", "ATR风控"],
        "scan": "5-15分钟轻量扫描；突破通道或大周期收盘时深度分析",
        "regime": "强趋势、单边行情、通道突破",
        "indicators": ["Donchian通道", "ATR", "EMA趋势", "MACD"],
        "entry": ["突破过去 N 根 K线高低点", "EMA 同向排列", "动能确认"],
        "stop": ["1.5-2 倍 ATR 初始止损", "重新回到区间则失效"],
        "takeProfit": ["让利润奔跑", "盈利超过 2R 后移动止损"],
        "wait": ["震荡区间内不交易", "收益风险比不足时观望"],
    },
    "funding": {"sources": ["资金费率", "持仓量OI"], "scan": "15-30分钟扫描", "regime": "多空拥挤", "indicators": ["Funding Rate", "Open Interest"], "entry": ["等待拥挤交易衰竭"], "stop": ["结构延续则止损"], "takeProfit": ["均值回归位"], "wait": ["资金费率正常时观望"]},
    "liquidation": {"sources": ["清算热区", "插针反转"], "scan": "30秒-1分钟扫描", "regime": "高波动插针", "indicators": ["爆仓量", "长影线"], "entry": ["清算区出现快速收回"], "stop": ["插针极值外侧"], "takeProfit": ["插针回补 50%"], "wait": ["没有爆仓确认不触发"]},
    "risk": {"sources": ["仓位管理", "盈亏比"], "scan": "1小时扫描", "regime": "高风险行情", "indicators": ["ATR", "R倍数"], "entry": ["多周期一致且盈亏比大于 1.5"], "stop": ["单笔风险不超过 0.5%"], "takeProfit": ["分批止盈"], "wait": ["方向分歧大时观望"]},
    "range": {"sources": ["均值回归", "区间交易"], "scan": "15分钟扫描区间边界；1h收盘确认", "regime": "低波动震荡区间", "indicators": ["布林带", "VWAP", "箱体高低点"], "entry": ["靠近箱体边界", "假突破回收", "量能未扩张"], "stop": ["有效突破箱体外侧"], "takeProfit": ["区间中轴和对侧边界"], "wait": ["单边趋势增强时观望"]},
    "multi_timeframe": {"sources": ["多周期结构", "动能确认"], "scan": "15分钟轻扫；1h/4h收盘后深度分析", "regime": "大周期方向清晰，小周期给入场", "indicators": ["EMA趋势", "MACD", "结构高低点"], "entry": ["4h方向明确", "1h回调不破结构", "15m出现同向触发"], "stop": ["小周期结构失效"], "takeProfit": ["前高前低和大周期目标位"], "wait": ["周期方向冲突时观望"]},
    "sentiment": {"sources": ["市场情绪", "多空比", "量价反转"], "scan": "5分钟扫描情绪极值；极端读数触发", "regime": "一致预期后的反向修复", "indicators": ["多空比", "恐慌贪婪", "成交量", "长影线"], "entry": ["情绪达到极值", "价格不再延续", "反向K线确认"], "stop": ["突破情绪极值对应价格"], "takeProfit": ["均值回归区域"], "wait": ["情绪未极端时观望"]},
    "onchain": {"sources": ["交易所流入流出", "巨鲸转账"], "scan": "30分钟扫描链上异动；大额流入触发", "regime": "链上资金异动影响预期", "indicators": ["Exchange Inflow", "Whale Transfer", "Stablecoin Flow"], "entry": ["链上异动与价格结构同向", "现货/合约量能确认"], "stop": ["链上信号被价格反向吞没"], "takeProfit": ["事件影响衰减区"], "wait": ["链上信号与价格背离时观望"]},
}

SEED_STRATEGIES = [
    {"id": "btc-long", "symbol": "BTC/USDT", "master_id": "pullback", "direction": "long", "timeframe": "15m", "entry": "68,200-68,400", "take_profit": "69,100 / 69,800", "stop_loss": "67,800", "confidence": 78, "risk": "medium", "status": "tracking", "result": "+1.8%", "reason": "价格处于突破后的第一次回踩，结构仍偏多。"},
    {"id": "eth-watch", "symbol": "ETH/USDT", "master_id": "risk", "direction": "wait", "timeframe": "1h", "entry": "等待 3,780 突破", "take_profit": "未触发", "stop_loss": "3,680", "confidence": 63, "risk": "low", "status": "waiting_confirmation", "result": "wait", "reason": "ETH 当前收益风险比不足。"},
    {"id": "sol-short", "symbol": "SOL/USDT", "master_id": "trend", "direction": "short", "timeframe": "4h", "entry": "178.0-180.0", "take_profit": "171.5 / 166.0", "stop_loss": "183.4", "confidence": 69, "risk": "medium_high", "status": "waiting_entry", "result": "pending", "reason": "4h 趋势上沿多次受阻。"},
]

SEED_HISTORY = [
    {"symbol": "BTC/USDT", "master": "回调低吸派", "direction": "long", "timeframe": "15m", "outcome": "take_profit", "pnl": "+1.8%", "duration": "42分钟", "market_tag": "趋势回踩"},
    {"symbol": "ETH/USDT", "master": "资金费率派", "direction": "short", "timeframe": "1h", "outcome": "stop_loss", "pnl": "-0.7%", "duration": "3小时", "market_tag": "多头拥挤"},
    {"symbol": "SOL/USDT", "master": "保守风控派", "direction": "wait", "timeframe": "4h", "outcome": "avoid", "pnl": "0.0%", "duration": "1天", "market_tag": "高波动"},
    {"symbol": "BNB/USDT", "master": "量价共振派", "direction": "long", "timeframe": "5m", "outcome": "take_profit", "pnl": "+0.9%", "duration": "18分钟", "market_tag": "放量突破"},
]


def now_ms() -> int:
    return int(time.time() * 1000)


def json_response(
    data: Any,
    status: int = 200,
    headers: Optional[Dict[str, str]] = None,
    origin: Optional[str] = None,
    allowed_origins: Optional[list[str]] = None,
) -> Response:
    allow_origin = "*"
    if allowed_origins and "*" not in allowed_origins:
        allow_origin = origin if origin in allowed_origins else allowed_origins[0]
    base_headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Access-Control-Allow-Origin": allow_origin,
        "Access-Control-Allow-Methods": "GET,POST,PUT,PATCH,OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type,Authorization,X-Admin-Token",
        "Cache-Control": "no-store",
    }
    if headers:
        base_headers.update(headers)
    return status, base_headers, json.dumps(data, ensure_ascii=False).encode("utf-8")


def parse_json(body: Optional[bytes]) -> JsonDict:
    if not body:
        return {}
    try:
        parsed = json.loads(body.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("Invalid JSON body") from exc
    if not isinstance(parsed, dict):
        raise ValueError("JSON body must be an object")
    return parsed


def format_market_price(price: float) -> str:
    if price >= 1000:
        return f"{price:,.2f}".rstrip("0").rstrip(".")
    return f"{price:.4f}".rstrip("0").rstrip(".")


def format_market_change(change_pct: float) -> str:
    return f"{change_pct:+.2f}%"


def market_tag_from_change(change_pct: float) -> str:
    if change_pct >= 2:
        return "强势突破"
    if change_pct > 0:
        return "趋势回踩"
    if change_pct <= -2:
        return "高波动回落"
    return "低波动整理"


@dataclass
class TradingMastersApp:
    db_path: str
    admin_token: Optional[str] = None
    allowed_origins: Optional[list[str]] = None

    def __post_init__(self) -> None:
        if self.admin_token is None:
            self.admin_token = os.environ.get("ATM_ADMIN_TOKEN")
        if self.allowed_origins is None:
            origins = os.environ.get("ATM_ALLOWED_ORIGINS", "*")
            self.allowed_origins = [item.strip() for item in origins.split(",") if item.strip()] or ["*"]
        self._request_headers: Dict[str, str] = {}
        self.init_db()
        self.seed()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS masters (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    advisor_name TEXT NOT NULL DEFAULT '',
                    logic_profile TEXT NOT NULL DEFAULT '',
                    type TEXT NOT NULL,
                    fit TEXT NOT NULL,
                    win REAL NOT NULL,
                    payoff REAL NOT NULL,
                    drawdown REAL NOT NULL,
                    score REAL NOT NULL,
                    risk TEXT NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    scan_interval_sec INTEGER NOT NULL DEFAULT 900,
                    scan_timeframes TEXT NOT NULL DEFAULT '[]',
                    trigger_events TEXT NOT NULL DEFAULT '[]',
                    monitored_symbols TEXT NOT NULL DEFAULT '[]',
                    version TEXT NOT NULL DEFAULT 'v1.0.0',
                    updated_at INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS master_rules (
                    master_id TEXT PRIMARY KEY,
                    rules_json TEXT NOT NULL,
                    updated_at INTEGER NOT NULL,
                    FOREIGN KEY(master_id) REFERENCES masters(id)
                );
                CREATE TABLE IF NOT EXISTS markets (
                    symbol TEXT PRIMARY KEY,
                    price TEXT NOT NULL,
                    change TEXT NOT NULL,
                    tag TEXT NOT NULL,
                    long_count INTEGER NOT NULL,
                    short_count INTEGER NOT NULL,
                    wait_count INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS strategies (
                    id TEXT PRIMARY KEY,
                    symbol TEXT NOT NULL,
                    master_id TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    entry TEXT NOT NULL,
                    take_profit TEXT NOT NULL,
                    stop_loss TEXT NOT NULL,
                    confidence INTEGER NOT NULL,
                    risk TEXT NOT NULL,
                    status TEXT NOT NULL,
                    result TEXT NOT NULL DEFAULT 'pending',
                    reason TEXT NOT NULL,
                    created_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS history (
                    id TEXT PRIMARY KEY,
                    symbol TEXT NOT NULL,
                    master TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    pnl TEXT NOT NULL,
                    duration TEXT NOT NULL,
                    market_tag TEXT NOT NULL,
                    created_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS preferences (
                    user_id TEXT PRIMARY KEY,
                    language TEXT NOT NULL,
                    cycle_preference TEXT NOT NULL,
                    risk_preference TEXT NOT NULL,
                    watchlist TEXT NOT NULL,
                    updated_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id TEXT PRIMARY KEY,
                    action TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    target TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS data_source_status (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    last_success_at INTEGER,
                    last_error TEXT,
                    latency_ms INTEGER NOT NULL DEFAULT 0,
                    updated_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS market_snapshots (
                    id TEXT PRIMARY KEY,
                    symbol TEXT NOT NULL,
                    source TEXT NOT NULL,
                    price REAL NOT NULL,
                    change_pct REAL NOT NULL,
                    volume REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    payload TEXT NOT NULL,
                    created_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS funding_snapshots (
                    id TEXT PRIMARY KEY,
                    symbol TEXT NOT NULL,
                    source TEXT NOT NULL,
                    funding_rate REAL NOT NULL,
                    next_funding_time INTEGER NOT NULL,
                    payload TEXT NOT NULL,
                    created_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS open_interest_snapshots (
                    id TEXT PRIMARY KEY,
                    symbol TEXT NOT NULL,
                    source TEXT NOT NULL,
                    open_interest REAL NOT NULL,
                    payload TEXT NOT NULL,
                    created_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS liquidation_events (
                    id TEXT PRIMARY KEY,
                    symbol TEXT NOT NULL,
                    source TEXT NOT NULL,
                    side TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    price REAL NOT NULL,
                    payload TEXT NOT NULL,
                    created_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS onchain_events (
                    id TEXT PRIMARY KEY,
                    symbol TEXT NOT NULL,
                    source TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    value_usd REAL NOT NULL,
                    payload TEXT NOT NULL,
                    created_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS scan_jobs (
                    id TEXT PRIMARY KEY,
                    type TEXT NOT NULL,
                    master_id TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    status TEXT NOT NULL,
                    attempts INTEGER NOT NULL,
                    max_attempts INTEGER NOT NULL,
                    reason TEXT NOT NULL,
                    error TEXT,
                    scheduled_at INTEGER NOT NULL,
                    started_at INTEGER,
                    finished_at INTEGER,
                    created_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS master_scan_runs (
                    id TEXT PRIMARY KEY,
                    job_id TEXT NOT NULL,
                    master_id TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    confidence INTEGER NOT NULL,
                    features TEXT NOT NULL,
                    rationale TEXT NOT NULL,
                    strategy_id TEXT,
                    created_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS ai_analysis_tasks (
                    id TEXT PRIMARY KEY,
                    job_id TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    status TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    response TEXT NOT NULL,
                    error TEXT,
                    created_at INTEGER NOT NULL,
                    updated_at INTEGER NOT NULL
                );
                """
            )
            existing_columns = {row[1] for row in conn.execute("PRAGMA table_info(masters)").fetchall()}
            migrations = {
                "advisor_name": "ALTER TABLE masters ADD COLUMN advisor_name TEXT NOT NULL DEFAULT ''",
                "logic_profile": "ALTER TABLE masters ADD COLUMN logic_profile TEXT NOT NULL DEFAULT ''",
                "enabled": "ALTER TABLE masters ADD COLUMN enabled INTEGER NOT NULL DEFAULT 1",
                "scan_interval_sec": "ALTER TABLE masters ADD COLUMN scan_interval_sec INTEGER NOT NULL DEFAULT 900",
                "scan_timeframes": "ALTER TABLE masters ADD COLUMN scan_timeframes TEXT NOT NULL DEFAULT '[]'",
                "trigger_events": "ALTER TABLE masters ADD COLUMN trigger_events TEXT NOT NULL DEFAULT '[]'",
                "monitored_symbols": "ALTER TABLE masters ADD COLUMN monitored_symbols TEXT NOT NULL DEFAULT '[]'",
                "version": "ALTER TABLE masters ADD COLUMN version TEXT NOT NULL DEFAULT 'v1.0.0'",
                "updated_at": "ALTER TABLE masters ADD COLUMN updated_at INTEGER NOT NULL DEFAULT 0",
            }
            for column, statement in migrations.items():
                if column not in existing_columns:
                    conn.execute(statement)

    def seed(self) -> None:
        with self.connect() as conn:
            for master in MASTERS:
                row = self.prepare_master_row(master)
                conn.execute(
                    """
                    INSERT INTO masters
                    (id,name,advisor_name,logic_profile,type,fit,win,payoff,drawdown,score,risk,enabled,scan_interval_sec,scan_timeframes,trigger_events,monitored_symbols,version,updated_at)
                    VALUES (:id,:name,:advisor_name,:logic_profile,:type,:fit,:win,:payoff,:drawdown,:score,:risk,:enabled,:scan_interval_sec,:scan_timeframes,:trigger_events,:monitored_symbols,:version,:updated_at)
                    ON CONFLICT(id) DO UPDATE SET
                    advisor_name=CASE WHEN masters.advisor_name = '' THEN excluded.advisor_name ELSE masters.advisor_name END,
                    logic_profile=CASE WHEN masters.logic_profile = '' THEN excluded.logic_profile ELSE masters.logic_profile END,
                    enabled=COALESCE(masters.enabled, excluded.enabled),
                    scan_interval_sec=CASE WHEN masters.scan_interval_sec = 900 THEN excluded.scan_interval_sec ELSE masters.scan_interval_sec END,
                    scan_timeframes=CASE WHEN masters.scan_timeframes = '[]' THEN excluded.scan_timeframes ELSE masters.scan_timeframes END,
                    trigger_events=CASE WHEN masters.trigger_events = '[]' THEN excluded.trigger_events ELSE masters.trigger_events END,
                    monitored_symbols=CASE WHEN masters.monitored_symbols = '[]' THEN excluded.monitored_symbols ELSE masters.monitored_symbols END,
                    version=CASE WHEN masters.version = 'v1.0.0' THEN excluded.version ELSE masters.version END
                    """,
                    row,
                )
            for master_id, rules in ALGORITHM_RULES.items():
                conn.execute(
                    """
                    INSERT INTO master_rules (master_id,rules_json,updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(master_id) DO NOTHING
                    """,
                    (master_id, json.dumps(rules, ensure_ascii=False), now_ms()),
                )
            if conn.execute("SELECT COUNT(*) FROM markets").fetchone()[0] == 0:
                conn.executemany(
                    "INSERT INTO markets VALUES (:symbol,:price,:change,:tag,:long_count,:short_count,:wait_count)",
                    MARKETS,
                )
            if conn.execute("SELECT COUNT(*) FROM strategies").fetchone()[0] == 0:
                rows = [dict(item, created_at=now_ms(), updated_at=now_ms()) for item in SEED_STRATEGIES]
                conn.executemany(
                    """
                    INSERT INTO strategies
                    (id,symbol,master_id,direction,timeframe,entry,take_profit,stop_loss,confidence,risk,status,result,reason,created_at,updated_at)
                    VALUES (:id,:symbol,:master_id,:direction,:timeframe,:entry,:take_profit,:stop_loss,:confidence,:risk,:status,:result,:reason,:created_at,:updated_at)
                    """,
                    rows,
                )
            if conn.execute("SELECT COUNT(*) FROM history").fetchone()[0] == 0:
                rows = [dict(item, id=str(uuid.uuid4()), created_at=now_ms()) for item in SEED_HISTORY]
                conn.executemany(
                    "INSERT INTO history VALUES (:id,:symbol,:master,:direction,:timeframe,:outcome,:pnl,:duration,:market_tag,:created_at)",
                    rows,
                )
            for source_id, name in [
                ("binance_futures", "Binance Futures"),
                ("coinbase_spot", "Coinbase Spot"),
                ("coingecko", "CoinGecko fallback"),
                ("onchain", "On-chain events"),
            ]:
                conn.execute(
                    """
                    INSERT INTO data_source_status (id,name,status,mode,last_success_at,last_error,latency_ms,updated_at)
                    VALUES (?, ?, 'ready', ?, ?, NULL, 0, ?)
                    ON CONFLICT(id) DO NOTHING
                    """,
                    (source_id, name, os.environ.get("ATM_DATA_MODE", "fallback"), now_ms(), now_ms()),
                )

    def rows(self, query: str, params: tuple = ()) -> list:
        with self.connect() as conn:
            return [dict(row) for row in conn.execute(query, params).fetchall()]

    def one(self, query: str, params: tuple = ()) -> Optional[JsonDict]:
        with self.connect() as conn:
            row = conn.execute(query, params).fetchone()
            return dict(row) if row else None

    def public_symbol(self, symbol: str) -> str:
        return symbol.replace("/", "")

    def coingecko_id(self, symbol: str) -> Optional[str]:
        return {
            "BTC/USDT": "bitcoin",
            "ETH/USDT": "ethereum",
            "SOL/USDT": "solana",
            "BNB/USDT": "binancecoin",
        }.get(symbol)

    def coinbase_product(self, symbol: str) -> Optional[str]:
        return {
            "BTC/USDT": "BTC-USD",
            "ETH/USDT": "ETH-USD",
            "SOL/USDT": "SOL-USD",
        }.get(symbol)

    def http_json(self, url: str, timeout: float = 4.0) -> Any:
        request = Request(url, headers={"User-Agent": "AI-Trading-Masters/1.0"})
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))

    def update_source_status(self, source_id: str, status: str, latency_ms: int = 0, error: Optional[str] = None) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE data_source_status
                SET status=?, mode=?, last_success_at=CASE WHEN ? = 'online' THEN ? ELSE last_success_at END,
                    last_error=?, latency_ms=?, updated_at=?
                WHERE id=?
                """,
                (status, os.environ.get("ATM_DATA_MODE", "fallback"), status, now_ms(), error, latency_ms, now_ms(), source_id),
            )

    def data_sources(self) -> JsonDict:
        return {row["id"]: row for row in self.rows("SELECT * FROM data_source_status ORDER BY id")}

    def fetch_market_snapshot(self, symbol: str) -> JsonDict:
        mode = os.environ.get("ATM_DATA_MODE", "fallback")
        if mode == "live":
            started = now_ms()
            try:
                endpoint = os.environ.get("ATM_BINANCE_BASE_URL", "https://fapi.binance.com")
                data = self.http_json(f"{endpoint}/fapi/v1/ticker/24hr?symbol={self.public_symbol(symbol)}")
                snapshot = {
                    "id": str(uuid.uuid4()),
                    "symbol": symbol,
                    "source": "binance_futures",
                    "price": float(data["lastPrice"]),
                    "change_pct": float(data["priceChangePercent"]),
                    "volume": float(data["volume"]),
                    "high": float(data["highPrice"]),
                    "low": float(data["lowPrice"]),
                    "payload": data,
                    "created_at": now_ms(),
                }
                self.update_source_status("binance_futures", "online", now_ms() - started)
                return snapshot
            except Exception as exc:
                self.update_source_status("binance_futures", "degraded", now_ms() - started, str(exc))
                coinbase_started = now_ms()
                try:
                    product = self.coinbase_product(symbol)
                    if not product:
                        raise ValueError(f"Unsupported Coinbase symbol: {symbol}")
                    endpoint = os.environ.get("ATM_COINBASE_BASE_URL", "https://api.exchange.coinbase.com")
                    ticker = self.http_json(f"{endpoint}/products/{product}/ticker")
                    stats = self.http_json(f"{endpoint}/products/{product}/stats")
                    price = float(ticker["price"])
                    open_price = float(stats.get("open") or price)
                    change_pct = ((price - open_price) / open_price * 100) if open_price else 0
                    snapshot = {
                        "id": str(uuid.uuid4()),
                        "symbol": symbol,
                        "source": "coinbase_spot",
                        "price": price,
                        "change_pct": change_pct,
                        "volume": float(stats.get("volume") or ticker.get("volume") or 0),
                        "high": float(stats.get("high") or price),
                        "low": float(stats.get("low") or price),
                        "payload": {"ticker": ticker, "stats": stats},
                        "created_at": now_ms(),
                    }
                    self.update_source_status("coinbase_spot", "online", now_ms() - coinbase_started)
                    return snapshot
                except Exception as coinbase_exc:
                    self.update_source_status("coinbase_spot", "degraded", now_ms() - coinbase_started, str(coinbase_exc))
                coingecko_started = now_ms()
                try:
                    coin_id = self.coingecko_id(symbol)
                    if not coin_id:
                        raise ValueError(f"Unsupported CoinGecko symbol: {symbol}")
                    endpoint = os.environ.get("ATM_COINGECKO_BASE_URL", "https://api.coingecko.com")
                    query = urlencode({
                        "ids": coin_id,
                        "vs_currencies": "usd",
                        "include_24hr_change": "true",
                        "include_24hr_vol": "true",
                    })
                    data = self.http_json(f"{endpoint}/api/v3/simple/price?{query}")
                    coin = data[coin_id]
                    price = float(coin["usd"])
                    change_pct = float(coin.get("usd_24h_change") or 0)
                    snapshot = {
                        "id": str(uuid.uuid4()),
                        "symbol": symbol,
                        "source": "coingecko",
                        "price": price,
                        "change_pct": change_pct,
                        "volume": float(coin.get("usd_24h_vol") or 0),
                        "high": price * (1 + max(change_pct, 0) / 100),
                        "low": price * (1 + min(change_pct, 0) / 100),
                        "payload": coin,
                        "created_at": now_ms(),
                    }
                    self.update_source_status("coingecko", "online", now_ms() - coingecko_started)
                    return snapshot
                except Exception as fallback_exc:
                    self.update_source_status("coingecko", "degraded", now_ms() - coingecko_started, str(fallback_exc))
        base = {"BTC/USDT": 69001, "ETH/USDT": 3742, "SOL/USDT": 176.8, "BNB/USDT": 612.4}.get(symbol, 100.0)
        change = {"BTC/USDT": 3.1, "ETH/USDT": 0.84, "SOL/USDT": -1.12, "BNB/USDT": 0.42}.get(symbol, 0.5)
        return {
            "id": str(uuid.uuid4()),
            "symbol": symbol,
            "source": "fallback_market",
            "price": base,
            "change_pct": change,
            "volume": base * 1200,
            "high": base * 1.025,
            "low": base * 0.975,
            "payload": {"mode": "fallback"},
            "created_at": now_ms(),
        }

    def update_market_from_snapshot(self, snapshot: JsonDict) -> JsonDict:
        symbol = snapshot["symbol"]
        existing = self.one("SELECT * FROM markets WHERE symbol = ?", (symbol,))
        if not existing:
            return {}
        updated = {
            "symbol": symbol,
            "price": format_market_price(float(snapshot["price"])),
            "change": format_market_change(float(snapshot["change_pct"])),
            "tag": market_tag_from_change(float(snapshot["change_pct"])),
            "long_count": existing["long_count"],
            "short_count": existing["short_count"],
            "wait_count": existing["wait_count"],
        }
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE markets
                SET price=:price, change=:change, tag=:tag,
                    long_count=:long_count, short_count=:short_count, wait_count=:wait_count
                WHERE symbol=:symbol
                """,
                updated,
            )
        return updated

    def refresh_market_prices(self) -> list:
        refreshed = []
        for market in self.rows("SELECT * FROM markets ORDER BY symbol"):
            try:
                snapshot = self.fetch_market_snapshot(market["symbol"])
                self.persist_market_snapshot(snapshot)
                refreshed.append(self.update_market_from_snapshot(snapshot))
            except Exception as exc:
                self.update_source_status("binance_futures", "degraded", 0, str(exc))
                refreshed.append(market)
        return self.rows("SELECT * FROM markets ORDER BY symbol")

    def fetch_funding_snapshot(self, symbol: str) -> JsonDict:
        mode = os.environ.get("ATM_DATA_MODE", "fallback")
        if mode == "live":
            started = now_ms()
            try:
                endpoint = os.environ.get("ATM_BINANCE_BASE_URL", "https://fapi.binance.com")
                data = self.http_json(f"{endpoint}/fapi/v1/premiumIndex?symbol={self.public_symbol(symbol)}")
                snapshot = {
                    "id": str(uuid.uuid4()),
                    "symbol": symbol,
                    "source": "binance_futures",
                    "funding_rate": float(data.get("lastFundingRate", 0)),
                    "next_funding_time": int(data.get("nextFundingTime", now_ms() + 8 * 3600 * 1000)),
                    "payload": data,
                    "created_at": now_ms(),
                }
                self.update_source_status("binance_futures", "online", now_ms() - started)
                return snapshot
            except Exception as exc:
                self.update_source_status("binance_futures", "degraded", now_ms() - started, str(exc))
        return {
            "id": str(uuid.uuid4()),
            "symbol": symbol,
            "source": "fallback_funding",
            "funding_rate": 0.00038 if symbol.startswith("BTC") else 0.00016,
            "next_funding_time": now_ms() + 4 * 3600 * 1000,
            "payload": {"mode": "fallback"},
            "created_at": now_ms(),
        }

    def fetch_open_interest_snapshot(self, symbol: str) -> JsonDict:
        mode = os.environ.get("ATM_DATA_MODE", "fallback")
        if mode == "live":
            started = now_ms()
            try:
                endpoint = os.environ.get("ATM_BINANCE_BASE_URL", "https://fapi.binance.com")
                data = self.http_json(f"{endpoint}/fapi/v1/openInterest?symbol={self.public_symbol(symbol)}")
                snapshot = {
                    "id": str(uuid.uuid4()),
                    "symbol": symbol,
                    "source": "binance_futures",
                    "open_interest": float(data.get("openInterest", 0)),
                    "payload": data,
                    "created_at": now_ms(),
                }
                self.update_source_status("binance_futures", "online", now_ms() - started)
                return snapshot
            except Exception as exc:
                self.update_source_status("binance_futures", "degraded", now_ms() - started, str(exc))
        return {
            "id": str(uuid.uuid4()),
            "symbol": symbol,
            "source": "fallback_open_interest",
            "open_interest": 125000.0 if symbol.startswith("BTC") else 72000.0,
            "payload": {"mode": "fallback"},
            "created_at": now_ms(),
        }

    def fetch_liquidation_events(self, symbol: str, price: float) -> list:
        return [{
            "id": str(uuid.uuid4()),
            "symbol": symbol,
            "source": "fallback_liquidation",
            "side": "SELL" if symbol.startswith("BTC") else "BUY",
            "quantity": 18.4,
            "price": price * 0.992,
            "payload": {"mode": "fallback", "note": "use websocket forceOrder in live mode"},
            "created_at": now_ms(),
        }]

    def fetch_onchain_events(self, symbol: str, price: float) -> list:
        api_key = os.environ.get("ATM_ETHERSCAN_API_KEY")
        source = "etherscan_v2" if api_key else "fallback_onchain"
        return [{
            "id": str(uuid.uuid4()),
            "symbol": symbol,
            "source": source,
            "event_type": "exchange_inflow" if symbol.startswith("BTC") else "whale_transfer",
            "value_usd": price * 42,
            "payload": {"mode": "fallback" if not api_key else "key_configured"},
            "created_at": now_ms(),
        }]

    def json_list(self, value: Any) -> list:
        if isinstance(value, list):
            return value
        if value in (None, ""):
            return []
        if isinstance(value, str):
            parsed = json.loads(value)
            return parsed if isinstance(parsed, list) else []
        return []

    def prepare_master_row(self, payload: JsonDict) -> JsonDict:
        master_id = str(payload["id"]).strip()
        advisor_defaults = MASTER_ADVISORS.get(master_id, {})
        return {
            "id": master_id,
            "name": str(payload["name"]).strip(),
            "advisor_name": str(payload.get("advisor_name", payload.get("advisorName", advisor_defaults.get("advisor_name", payload.get("name", master_id))))).strip(),
            "logic_profile": str(payload.get("logic_profile", payload.get("logicProfile", advisor_defaults.get("logic_profile", "")))).strip(),
            "type": str(payload.get("type", "intraday")).strip(),
            "fit": str(payload.get("fit", "")).strip(),
            "win": float(payload.get("win", 0)),
            "payoff": float(payload.get("payoff", 1)),
            "drawdown": float(payload.get("drawdown", 0)),
            "score": float(payload.get("score", 0)),
            "risk": str(payload.get("risk", "balanced")).strip(),
            "enabled": 1 if payload.get("enabled", True) else 0,
            "scan_interval_sec": int(payload.get("scan_interval_sec", payload.get("scanIntervalSec", 900))),
            "scan_timeframes": json.dumps(payload.get("scan_timeframes", payload.get("scanTimeframes", [])), ensure_ascii=False),
            "trigger_events": json.dumps(payload.get("trigger_events", payload.get("triggerEvents", [])), ensure_ascii=False),
            "monitored_symbols": json.dumps(payload.get("monitored_symbols", payload.get("monitoredSymbols", [])), ensure_ascii=False),
            "version": str(payload.get("version", "v1.0.0")).strip(),
            "updated_at": now_ms(),
        }

    def format_master(self, row: JsonDict) -> JsonDict:
        formatted = dict(row)
        performance = self.master_performance(formatted["id"], float(formatted.get("win") or 0))
        formatted["enabled"] = bool(formatted.get("enabled"))
        formatted["scan_timeframes"] = self.json_list(formatted.get("scan_timeframes"))
        formatted["trigger_events"] = self.json_list(formatted.get("trigger_events"))
        formatted["monitored_symbols"] = self.json_list(formatted.get("monitored_symbols"))
        formatted["advisorName"] = formatted.get("advisor_name") or formatted["name"]
        formatted["logicProfile"] = formatted.get("logic_profile") or ""
        formatted["displayName"] = f"{formatted['advisorName']} · {formatted['name']}"
        formatted["performance"] = performance
        formatted["scanIntervalSec"] = formatted["scan_interval_sec"]
        formatted["scanTimeframes"] = formatted["scan_timeframes"]
        formatted["triggerEvents"] = formatted["trigger_events"]
        formatted["monitoredSymbols"] = formatted["monitored_symbols"]
        formatted["updatedAt"] = formatted.get("updated_at")
        return formatted

    def master_performance(self, master_id: str, fallback_win_rate: float = 0) -> JsonDict:
        strategies = self.rows("SELECT status,result FROM strategies WHERE master_id = ?", (master_id,))
        total = len(strategies)
        wins = 0
        losses = 0
        pending = 0
        for strategy in strategies:
            status = str(strategy.get("status") or "")
            result = str(strategy.get("result") or "")
            if status == "take_profit" or result.startswith("+"):
                wins += 1
            elif status == "stop_loss" or result.startswith("-"):
                losses += 1
            else:
                pending += 1
        completed = wins + losses
        logic_win_rate = round((wins / completed) * 100, 1) if completed else round(fallback_win_rate, 1)
        return {
            "totalStrategies": total,
            "completedStrategies": completed,
            "pendingStrategies": pending,
            "winCount": wins,
            "lossCount": losses,
            "logicWinRate": logic_win_rate,
            "sampleReliable": completed >= 10,
        }

    def master_rows(self, query: str = "SELECT * FROM masters ORDER BY score DESC", params: tuple = ()) -> list:
        return [self.format_master(row) for row in self.rows(query, params)]

    def rules_map(self) -> JsonDict:
        rows = self.rows("SELECT master_id, rules_json FROM master_rules")
        return {row["master_id"]: json.loads(row["rules_json"]) for row in rows}

    def master_rules(self, master_id: str) -> Optional[JsonDict]:
        row = self.one("SELECT rules_json FROM master_rules WHERE master_id = ?", (master_id,))
        return json.loads(row["rules_json"]) if row else None

    def response(self, data: Any, status: int = 200, headers: Optional[Dict[str, str]] = None) -> Response:
        return json_response(
            data,
            status,
            headers,
            origin=self.request_header("Origin"),
            allowed_origins=self.allowed_origins,
        )

    def request_header(self, name: str) -> Optional[str]:
        expected = name.lower()
        for key, value in self._request_headers.items():
            if key.lower() == expected:
                return value
        return None

    def handle(self, method: str, path: str, body: Optional[bytes] = None, headers: Optional[Dict[str, str]] = None) -> Response:
        self._request_headers = headers or {}
        parsed = urlparse(path)
        route = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)

        try:
            if method == "OPTIONS":
                return self.response({"ok": True})
            if method == "GET" and route == "/api/health":
                return self.response({"status": "ok", "timestamp": now_ms(), "service": "ai-trading-masters-api"})
            if method == "GET" and route == "/api/bootstrap":
                markets = self.refresh_market_prices()
                return self.response({
                    "markets": markets,
                    "masters": self.master_rows(),
                    "strategies": self.rows("SELECT * FROM strategies ORDER BY created_at DESC"),
                    "history": self.rows("SELECT * FROM history ORDER BY created_at DESC LIMIT 20"),
                    "algorithmRules": self.rules_map(),
                })
            if method == "GET" and route == "/api/markets":
                return self.response(self.refresh_market_prices())
            if method == "GET" and route == "/api/masters":
                return self.response(self.master_rows())
            if method == "GET" and route.startswith("/api/masters/") and route.endswith("/rules"):
                master_id = route.split("/")[3]
                rules = self.master_rules(master_id)
                if not rules:
                    return self.response({"error": "Master rules not found"}, 404)
                return self.response(rules)
            if method == "GET" and route == "/api/strategies":
                symbol = query.get("symbol", [None])[0]
                if symbol:
                    return self.response(self.rows("SELECT * FROM strategies WHERE symbol = ? ORDER BY created_at DESC", (symbol,)))
                return self.response(self.rows("SELECT * FROM strategies ORDER BY created_at DESC"))
            if method == "POST" and route == "/api/strategies":
                payload = parse_json(body)
                return self.create_strategy(payload)
            if method == "PATCH" and route.startswith("/api/strategies/") and route.endswith("/status"):
                strategy_id = route.split("/")[3]
                return self.update_strategy_status(strategy_id, parse_json(body))
            if method == "GET" and route == "/api/rankings":
                return self.response(self.rankings(query.get("window", ["7d"])[0]))
            if method == "GET" and route == "/api/history":
                return self.response(self.rows("SELECT * FROM history ORDER BY created_at DESC"))
            if route.startswith("/api/admin/"):
                auth_error = self.require_admin()
                if auth_error:
                    return auth_error
                if method == "GET" and route == "/api/admin/overview":
                    return self.response(self.admin_overview())
                if method == "GET" and route == "/api/admin/audit-logs":
                    return self.response(self.admin_audit_logs())
                if method == "GET" and route == "/api/admin/data-sources":
                    return self.response(self.data_sources())
                if method == "GET" and route == "/api/admin/scan-jobs":
                    return self.response(self.admin_scan_jobs())
                if method == "GET" and route == "/api/admin/scan-runs":
                    return self.response(self.admin_scan_runs())
                if method == "GET" and route == "/api/admin/ai-tasks":
                    return self.response(self.admin_ai_tasks())
                if method == "POST" and route == "/api/admin/scan-now":
                    return self.admin_scan_now(parse_json(body))
                if method == "GET" and route == "/api/admin/monitoring/masters":
                    return self.response(self.admin_master_monitoring())
                if method == "POST" and route == "/api/admin/masters":
                    return self.admin_create_master(parse_json(body))
                if method == "PUT" and route.startswith("/api/admin/markets/"):
                    symbol = unquote(route.split("/")[4])
                    return self.admin_update_market(symbol, parse_json(body))
                if method == "PATCH" and route.startswith("/api/admin/masters/") and route.endswith("/status"):
                    master_id = route.split("/")[4]
                    return self.admin_update_master_status(master_id, parse_json(body))
                if method == "PUT" and route.startswith("/api/admin/masters/"):
                    master_id = route.split("/")[4]
                    return self.admin_update_master(master_id, parse_json(body))
                if method == "PATCH" and route.startswith("/api/admin/strategies/"):
                    strategy_id = route.split("/")[4]
                    payload = parse_json(body)
                    self.record_audit("strategy.status", strategy_id, payload)
                    return self.update_strategy_status(strategy_id, payload)
            if method == "PUT" and route.startswith("/api/preferences/"):
                user_id = route.split("/")[3]
                return self.upsert_preferences(user_id, parse_json(body))
            if method == "GET" and route.startswith("/api/preferences/"):
                user_id = route.split("/")[3]
                prefs = self.one("SELECT * FROM preferences WHERE user_id = ?", (user_id,))
                if not prefs:
                    return self.response({"error": "Preferences not found"}, 404)
                prefs["watchlist"] = json.loads(prefs["watchlist"])
                return self.response(prefs)
            return self.response({"error": "Route not found", "path": route}, 404)
        except ValueError as exc:
            return self.response({"error": str(exc)}, 400)
        except Exception as exc:  # pragma: no cover - defensive production guard
            return self.response({"error": "Internal server error", "detail": str(exc)}, 500)

    def create_strategy(self, payload: JsonDict) -> Response:
        required = ["symbol", "masterId", "direction", "timeframe", "entry", "takeProfit", "stopLoss", "confidence", "risk", "reason"]
        missing = [key for key in required if key not in payload]
        if missing:
            raise ValueError(f"Missing required fields: {', '.join(missing)}")

        strategy_id = str(uuid.uuid4())
        row = {
            "id": strategy_id,
            "symbol": payload["symbol"],
            "master_id": payload["masterId"],
            "direction": payload["direction"],
            "timeframe": payload["timeframe"],
            "entry": payload["entry"],
            "take_profit": payload["takeProfit"],
            "stop_loss": payload["stopLoss"],
            "confidence": int(payload["confidence"]),
            "risk": payload["risk"],
            "status": "waiting_entry",
            "result": "pending",
            "reason": payload["reason"],
            "created_at": now_ms(),
            "updated_at": now_ms(),
        }
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO strategies
                (id,symbol,master_id,direction,timeframe,entry,take_profit,stop_loss,confidence,risk,status,result,reason,created_at,updated_at)
                VALUES (:id,:symbol,:master_id,:direction,:timeframe,:entry,:take_profit,:stop_loss,:confidence,:risk,:status,:result,:reason,:created_at,:updated_at)
                """,
                row,
            )
        return self.response(self.format_strategy(row), 201)

    def require_admin(self) -> Optional[Response]:
        # MVP mode: if ATM_ADMIN_TOKEN is unset, admin endpoints are open for local use.
        # Set ATM_ADMIN_TOKEN in production and send X-Admin-Token from the admin UI/proxy.
        if not self.admin_token:
            return None
        supplied = self.request_header("X-Admin-Token") or self.request_header("Authorization")
        if supplied and supplied.startswith("Bearer "):
            supplied = supplied[7:]
        if supplied == self.admin_token:
            return None
        return self.response({"error": "Unauthorized admin request"}, 401)

    def record_audit(self, action: str, target: str, payload: JsonDict) -> None:
        token = self.request_header("X-Admin-Token") or self.request_header("Authorization") or "local-dev"
        actor = "admin-token" if token != "local-dev" else token
        row = {
            "id": str(uuid.uuid4()),
            "action": action,
            "actor": actor,
            "target": target,
            "payload": json.dumps(payload, ensure_ascii=False),
            "created_at": now_ms(),
        }
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO audit_logs (id,action,actor,target,payload,created_at) VALUES (:id,:action,:actor,:target,:payload,:created_at)",
                row,
            )

    def admin_audit_logs(self) -> list:
        logs = self.rows("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 100")
        for row in logs:
            row["payload"] = json.loads(row["payload"])
            row["createdAt"] = row.pop("created_at")
        return logs

    def admin_overview(self) -> JsonDict:
        markets = self.refresh_market_prices()
        totals = {
            "masters": self.one("SELECT COUNT(*) AS count FROM masters")["count"],
            "markets": self.one("SELECT COUNT(*) AS count FROM markets")["count"],
            "strategies": self.one("SELECT COUNT(*) AS count FROM strategies")["count"],
            "history": self.one("SELECT COUNT(*) AS count FROM history")["count"],
            "preferences": self.one("SELECT COUNT(*) AS count FROM preferences")["count"],
        }
        status_rows = self.rows("SELECT status, COUNT(*) AS count FROM strategies GROUP BY status ORDER BY count DESC")
        return {
            "totals": totals,
            "statusBreakdown": status_rows,
            "topMasters": self.master_rows("SELECT * FROM masters ORDER BY score DESC LIMIT 6"),
            "recentStrategies": self.rows("SELECT * FROM strategies ORDER BY updated_at DESC LIMIT 10"),
            "markets": markets,
        }

    def admin_master_monitoring(self) -> list:
        strategies = self.rows("SELECT master_id, COUNT(*) AS count FROM strategies GROUP BY master_id")
        active_counts = {row["master_id"]: row["count"] for row in strategies}
        now = now_ms()
        monitoring = []
        for master in self.master_rows():
            interval_ms = int(master["scan_interval_sec"]) * 1000
            updated_at = int(master.get("updated_at") or now)
            last_scan_at = updated_at - (updated_at % interval_ms) if interval_ms else updated_at
            monitoring.append({
                **master,
                "activeStrategies": active_counts.get(master["id"], 0),
                "lastScanAt": last_scan_at,
                "nextScanAt": last_scan_at + interval_ms if master["enabled"] else None,
                "scanStatus": "active" if master["enabled"] else "paused",
            })
        return monitoring

    def serialize_row_json(self, row: JsonDict, *keys: str) -> JsonDict:
        result = dict(row)
        for key in keys:
            if key in result and isinstance(result[key], str):
                result[key] = json.loads(result[key])
        return result

    def admin_scan_jobs(self) -> list:
        return self.rows("SELECT * FROM scan_jobs ORDER BY created_at DESC LIMIT 100")

    def admin_scan_runs(self) -> list:
        return [
            self.serialize_row_json(row, "features")
            for row in self.rows("SELECT * FROM master_scan_runs ORDER BY created_at DESC LIMIT 100")
        ]

    def admin_ai_tasks(self) -> list:
        return [
            self.serialize_row_json(row, "response")
            for row in self.rows("SELECT * FROM ai_analysis_tasks ORDER BY created_at DESC LIMIT 100")
        ]

    def persist_scan_snapshots(self, snapshots: JsonDict) -> None:
        market = dict(snapshots["market"])
        funding = dict(snapshots["funding"])
        oi = dict(snapshots["openInterest"])
        liquidations = snapshots["liquidations"]
        onchain = snapshots["onchain"]
        with self.connect() as conn:
            market["payload"] = json.dumps(market["payload"], ensure_ascii=False)
            conn.execute(
                """
                INSERT INTO market_snapshots (id,symbol,source,price,change_pct,volume,high,low,payload,created_at)
                VALUES (:id,:symbol,:source,:price,:change_pct,:volume,:high,:low,:payload,:created_at)
                """,
                market,
            )
            funding["payload"] = json.dumps(funding["payload"], ensure_ascii=False)
            conn.execute(
                """
                INSERT INTO funding_snapshots (id,symbol,source,funding_rate,next_funding_time,payload,created_at)
                VALUES (:id,:symbol,:source,:funding_rate,:next_funding_time,:payload,:created_at)
                """,
                funding,
            )
            oi["payload"] = json.dumps(oi["payload"], ensure_ascii=False)
            conn.execute(
                """
                INSERT INTO open_interest_snapshots (id,symbol,source,open_interest,payload,created_at)
                VALUES (:id,:symbol,:source,:open_interest,:payload,:created_at)
                """,
                oi,
            )
            for event in liquidations:
                event = dict(event)
                event["payload"] = json.dumps(event["payload"], ensure_ascii=False)
                conn.execute(
                    """
                    INSERT INTO liquidation_events (id,symbol,source,side,quantity,price,payload,created_at)
                    VALUES (:id,:symbol,:source,:side,:quantity,:price,:payload,:created_at)
                    """,
                event,
            )
            for event in onchain:
                event = dict(event)
                event["payload"] = json.dumps(event["payload"], ensure_ascii=False)
                conn.execute(
                    """
                    INSERT INTO onchain_events (id,symbol,source,event_type,value_usd,payload,created_at)
                    VALUES (:id,:symbol,:source,:event_type,:value_usd,:payload,:created_at)
                    """,
                    event,
                )

    def persist_market_snapshot(self, market: JsonDict) -> None:
        row = dict(market)
        row["payload"] = json.dumps(row["payload"], ensure_ascii=False)
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO market_snapshots (id,symbol,source,price,change_pct,volume,high,low,payload,created_at)
                VALUES (:id,:symbol,:source,:price,:change_pct,:volume,:high,:low,:payload,:created_at)
                """,
                row,
            )

    def enqueue_scan_job(self, master_id: str, symbol: str, reason: str) -> JsonDict:
        row = {
            "id": str(uuid.uuid4()),
            "type": "master_scan",
            "master_id": master_id,
            "symbol": symbol,
            "status": "queued",
            "attempts": 0,
            "max_attempts": 3,
            "reason": reason,
            "error": None,
            "scheduled_at": now_ms(),
            "started_at": None,
            "finished_at": None,
            "created_at": now_ms(),
            "updated_at": now_ms(),
        }
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO scan_jobs (id,type,master_id,symbol,status,attempts,max_attempts,reason,error,scheduled_at,started_at,finished_at,created_at,updated_at)
                VALUES (:id,:type,:master_id,:symbol,:status,:attempts,:max_attempts,:reason,:error,:scheduled_at,:started_at,:finished_at,:created_at,:updated_at)
                """,
                row,
            )
        return row

    def analyze_scan(self, master: JsonDict, snapshots: JsonDict) -> JsonDict:
        market = snapshots["market"]
        funding = snapshots["funding"]
        oi = snapshots["openInterest"]
        liquidation_value = sum(item["quantity"] * item["price"] for item in snapshots["liquidations"])
        change = float(market["change_pct"])
        funding_rate = float(funding["funding_rate"])
        oi_value = float(oi["open_interest"])
        direction = "wait"
        confidence = 58
        if master["id"] in ("volume", "trend", "pullback", "multi_timeframe") and change > 0.5:
            direction = "long"
            confidence = min(88, 64 + int(abs(change) * 5))
        elif master["id"] in ("funding", "sentiment") and funding_rate > 0.0003:
            direction = "short"
            confidence = 68
        elif master["id"] == "liquidation" and liquidation_value > 100000:
            direction = "long"
            confidence = 72
        elif master["id"] == "risk":
            direction = "wait"
            confidence = 63
        features = {
            "price": market["price"],
            "changePct": change,
            "fundingRate": funding_rate,
            "openInterest": oi_value,
            "liquidationValue": round(liquidation_value, 2),
            "onchainValue": round(sum(item["value_usd"] for item in snapshots["onchain"]), 2),
        }
        return {
            "direction": direction,
            "confidence": confidence,
            "features": features,
            "rationale": f"{master['name']} 根据 {master['fit']} 规则完成扫描，方向为 {direction}，信心 {confidence}。",
        }

    def create_strategy_from_scan(self, master: JsonDict, symbol: str, analysis: JsonDict) -> Optional[str]:
        if analysis["direction"] == "wait" or analysis["confidence"] < 65:
            return None
        price = float(analysis["features"]["price"])
        strategy_id = str(uuid.uuid4())
        direction = analysis["direction"]
        row = {
            "id": strategy_id,
            "symbol": symbol,
            "master_id": master["id"],
            "direction": direction,
            "timeframe": (master.get("scan_timeframes") or ["15m"])[0],
            "entry": f"{price * 0.998:.2f}-{price * 1.002:.2f}",
            "take_profit": f"{price * (1.012 if direction == 'long' else 0.988):.2f}",
            "stop_loss": f"{price * (0.992 if direction == 'long' else 1.008):.2f}",
            "confidence": int(analysis["confidence"]),
            "risk": "medium",
            "status": "waiting_entry",
            "result": "pending",
            "reason": analysis["rationale"],
            "created_at": now_ms(),
            "updated_at": now_ms(),
        }
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO strategies
                (id,symbol,master_id,direction,timeframe,entry,take_profit,stop_loss,confidence,risk,status,result,reason,created_at,updated_at)
                VALUES (:id,:symbol,:master_id,:direction,:timeframe,:entry,:take_profit,:stop_loss,:confidence,:risk,:status,:result,:reason,:created_at,:updated_at)
                """,
                row,
            )
        return strategy_id

    def execute_scan_job(self, job: JsonDict) -> JsonDict:
        started_at = now_ms()
        with self.connect() as conn:
            conn.execute(
                "UPDATE scan_jobs SET status='running', attempts=attempts+1, started_at=?, updated_at=? WHERE id=?",
                (started_at, started_at, job["id"]),
            )
        try:
            master = self.format_master(self.one("SELECT * FROM masters WHERE id = ?", (job["master_id"],)))
            market = self.fetch_market_snapshot(job["symbol"])
            funding = self.fetch_funding_snapshot(job["symbol"])
            oi = self.fetch_open_interest_snapshot(job["symbol"])
            snapshots = {
                "market": market,
                "funding": funding,
                "openInterest": oi,
                "liquidations": self.fetch_liquidation_events(job["symbol"], market["price"]),
                "onchain": self.fetch_onchain_events(job["symbol"], market["price"]),
            }
            self.persist_scan_snapshots(snapshots)
            self.update_market_from_snapshot(market)
            analysis = self.analyze_scan(master, snapshots)
            strategy_id = self.create_strategy_from_scan(master, job["symbol"], analysis)
            run = {
                "id": str(uuid.uuid4()),
                "job_id": job["id"],
                "master_id": job["master_id"],
                "symbol": job["symbol"],
                "direction": analysis["direction"],
                "confidence": analysis["confidence"],
                "features": json.dumps(analysis["features"], ensure_ascii=False),
                "rationale": analysis["rationale"],
                "strategy_id": strategy_id,
                "created_at": now_ms(),
            }
            task = {
                "id": str(uuid.uuid4()),
                "job_id": job["id"],
                "provider": os.environ.get("ATM_AI_PROVIDER", "rule_engine"),
                "status": "completed",
                "prompt": f"Analyze {job['symbol']} with {job['master_id']}",
                "response": json.dumps(analysis, ensure_ascii=False),
                "error": None,
                "created_at": now_ms(),
                "updated_at": now_ms(),
            }
            with self.connect() as conn:
                conn.execute(
                    """
                    INSERT INTO master_scan_runs (id,job_id,master_id,symbol,direction,confidence,features,rationale,strategy_id,created_at)
                    VALUES (:id,:job_id,:master_id,:symbol,:direction,:confidence,:features,:rationale,:strategy_id,:created_at)
                    """,
                    run,
                )
                conn.execute(
                    """
                    INSERT INTO ai_analysis_tasks (id,job_id,provider,status,prompt,response,error,created_at,updated_at)
                    VALUES (:id,:job_id,:provider,:status,:prompt,:response,:error,:created_at,:updated_at)
                    """,
                    task,
                )
                conn.execute(
                    "UPDATE scan_jobs SET status='completed', finished_at=?, updated_at=? WHERE id=?",
                    (now_ms(), now_ms(), job["id"]),
                )
            finished_job = self.one("SELECT * FROM scan_jobs WHERE id = ?", (job["id"],))
            return {
                "job": finished_job,
                "run": self.serialize_row_json(run, "features"),
                "aiTask": self.serialize_row_json(task, "response"),
                "snapshots": snapshots,
            }
        except Exception as exc:
            with self.connect() as conn:
                conn.execute(
                    "UPDATE scan_jobs SET status='failed', error=?, finished_at=?, updated_at=? WHERE id=?",
                    (str(exc), now_ms(), now_ms(), job["id"]),
                )
            raise

    def admin_scan_now(self, payload: JsonDict) -> Response:
        master_id = payload.get("masterId") or payload.get("master_id")
        symbol = payload.get("symbol", "BTC/USDT")
        if not master_id:
            raise ValueError("Missing masterId")
        if not self.one("SELECT id FROM masters WHERE id = ?", (master_id,)):
            return self.response({"error": "Master not found"}, 404)
        job = self.enqueue_scan_job(master_id, symbol, payload.get("reason", "manual"))
        result = self.execute_scan_job(job)
        self.record_audit("scan.run", f"{master_id}:{symbol}", {"jobId": job["id"], "reason": payload.get("reason", "manual")})
        return self.response(result, 201)

    def process_due_scans(self, limit: int = 5) -> int:
        processed = 0
        current = now_ms()
        for master in self.master_rows("SELECT * FROM masters WHERE enabled = 1 ORDER BY score DESC"):
            for symbol in master.get("monitored_symbols", [])[:3]:
                if processed >= limit:
                    return processed
                last = self.one(
                    "SELECT created_at FROM master_scan_runs WHERE master_id=? AND symbol=? ORDER BY created_at DESC LIMIT 1",
                    (master["id"], symbol),
                )
                last_at = int(last["created_at"]) if last else 0
                if current - last_at < int(master["scan_interval_sec"]) * 1000:
                    continue
                queued = self.one(
                    "SELECT id FROM scan_jobs WHERE master_id=? AND symbol=? AND status IN ('queued','running') ORDER BY created_at DESC LIMIT 1",
                    (master["id"], symbol),
                )
                if queued:
                    continue
                job = self.enqueue_scan_job(master["id"], symbol, "scheduled")
                try:
                    self.execute_scan_job(job)
                except Exception:
                    pass
                processed += 1
        return processed

    def scheduler_loop(self, tick_sec: int) -> None:
        while True:
            self.process_due_scans()
            time.sleep(max(5, tick_sec))

    def validate_master_payload(self, payload: JsonDict, creating: bool = False) -> None:
        required = ["id", "name", "fit"] if creating else []
        missing = [key for key in required if not str(payload.get(key, "")).strip()]
        if missing:
            raise ValueError(f"Missing required fields: {', '.join(missing)}")
        if "scanIntervalSec" in payload and int(payload["scanIntervalSec"]) < 30:
            raise ValueError("scanIntervalSec must be at least 30")
        if "scan_interval_sec" in payload and int(payload["scan_interval_sec"]) < 30:
            raise ValueError("scan_interval_sec must be at least 30")

    def admin_create_master(self, payload: JsonDict) -> Response:
        self.validate_master_payload(payload, creating=True)
        if self.one("SELECT id FROM masters WHERE id = ?", (payload["id"],)):
            return self.response({"error": "Master already exists"}, 409)
        row = self.prepare_master_row(payload)
        rules = payload.get("rules") or {
            "sources": [],
            "scan": f"{row['scan_interval_sec']}秒扫描",
            "regime": row["fit"],
            "indicators": [],
            "entry": [],
            "stop": [],
            "takeProfit": [],
            "wait": [],
        }
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO masters
                (id,name,advisor_name,logic_profile,type,fit,win,payoff,drawdown,score,risk,enabled,scan_interval_sec,scan_timeframes,trigger_events,monitored_symbols,version,updated_at)
                VALUES (:id,:name,:advisor_name,:logic_profile,:type,:fit,:win,:payoff,:drawdown,:score,:risk,:enabled,:scan_interval_sec,:scan_timeframes,:trigger_events,:monitored_symbols,:version,:updated_at)
                """,
                row,
            )
            conn.execute(
                "INSERT INTO master_rules (master_id,rules_json,updated_at) VALUES (?, ?, ?)",
                (row["id"], json.dumps(rules, ensure_ascii=False), now_ms()),
            )
        formatted = self.format_master(row)
        self.record_audit("master.create", row["id"], {**formatted, "rules": rules})
        return self.response(formatted, 201)

    def admin_update_market(self, symbol: str, payload: JsonDict) -> Response:
        existing = self.one("SELECT * FROM markets WHERE symbol = ?", (symbol,))
        if not existing:
            return self.response({"error": "Market not found"}, 404)
        updated = {
            "symbol": symbol,
            "price": payload.get("price", existing["price"]),
            "change": payload.get("change", existing["change"]),
            "tag": payload.get("tag", existing["tag"]),
            "long_count": int(payload.get("long_count", existing["long_count"])),
            "short_count": int(payload.get("short_count", existing["short_count"])),
            "wait_count": int(payload.get("wait_count", existing["wait_count"])),
        }
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE markets
                SET price = :price, change = :change, tag = :tag,
                    long_count = :long_count, short_count = :short_count, wait_count = :wait_count
                WHERE symbol = :symbol
                """,
                updated,
            )
        self.record_audit("market.update", symbol, updated)
        return self.response(updated)

    def admin_update_master(self, master_id: str, payload: JsonDict) -> Response:
        existing = self.one("SELECT * FROM masters WHERE id = ?", (master_id,))
        if not existing:
            return self.response({"error": "Master not found"}, 404)
        self.validate_master_payload(payload)
        merged = {**self.format_master(existing), **payload, "id": master_id}
        updated = self.prepare_master_row(merged)
        with self.connect() as conn:
            conn.execute(
                """
                UPDATE masters
                SET name=:name, advisor_name=:advisor_name, logic_profile=:logic_profile,
                    type=:type, fit=:fit, win=:win, payoff=:payoff,
                    drawdown=:drawdown, score=:score, risk=:risk, enabled=:enabled,
                    scan_interval_sec=:scan_interval_sec, scan_timeframes=:scan_timeframes,
                    trigger_events=:trigger_events, monitored_symbols=:monitored_symbols,
                    version=:version, updated_at=:updated_at
                WHERE id=:id
                """,
                updated,
            )
            if "rules" in payload:
                conn.execute(
                    """
                    INSERT INTO master_rules (master_id,rules_json,updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(master_id) DO UPDATE SET rules_json=excluded.rules_json, updated_at=excluded.updated_at
                    """,
                    (master_id, json.dumps(payload["rules"], ensure_ascii=False), now_ms()),
                )
        formatted = self.format_master(updated)
        self.record_audit("master.update", master_id, {**formatted, "rules": payload.get("rules")})
        return self.response(formatted)

    def admin_update_master_status(self, master_id: str, payload: JsonDict) -> Response:
        existing = self.one("SELECT * FROM masters WHERE id = ?", (master_id,))
        if not existing:
            return self.response({"error": "Master not found"}, 404)
        enabled = bool(payload.get("enabled"))
        with self.connect() as conn:
            conn.execute(
                "UPDATE masters SET enabled = ?, updated_at = ? WHERE id = ?",
                (1 if enabled else 0, now_ms(), master_id),
            )
        updated = self.format_master(self.one("SELECT * FROM masters WHERE id = ?", (master_id,)))
        self.record_audit("master.status", master_id, {"enabled": enabled})
        return self.response(updated)

    def update_strategy_status(self, strategy_id: str, payload: JsonDict) -> Response:
        status = payload.get("status")
        if not status:
            raise ValueError("Missing status")
        result = payload.get("result", "pending")
        with self.connect() as conn:
            conn.execute(
                "UPDATE strategies SET status = ?, result = ?, updated_at = ? WHERE id = ?",
                (status, result, now_ms(), strategy_id),
            )
        strategy = self.one("SELECT * FROM strategies WHERE id = ?", (strategy_id,))
        if not strategy:
            return self.response({"error": "Strategy not found"}, 404)
        return self.response(self.format_strategy(strategy))

    def rankings(self, window: str) -> list:
        multiplier = {"24h": 0.97, "7d": 1.0, "30d": 0.94}.get(window, 1.0)
        rankings = self.master_rows("SELECT * FROM masters ORDER BY score DESC")
        for item in rankings:
            item["window"] = window
            item["score"] = round(float(item["score"]) * multiplier, 2)
        return sorted(rankings, key=lambda row: row["score"], reverse=True)

    def upsert_preferences(self, user_id: str, payload: JsonDict) -> Response:
        language = payload.get("language", "zh")
        cycle = payload.get("cyclePreference", "intraday")
        risk = payload.get("riskPreference", "balanced")
        watchlist = payload.get("watchlist", [])
        row = {
            "user_id": user_id,
            "language": language,
            "cycle_preference": cycle,
            "risk_preference": risk,
            "watchlist": json.dumps(watchlist, ensure_ascii=False),
            "updated_at": now_ms(),
        }
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO preferences (user_id,language,cycle_preference,risk_preference,watchlist,updated_at)
                VALUES (:user_id,:language,:cycle_preference,:risk_preference,:watchlist,:updated_at)
                ON CONFLICT(user_id) DO UPDATE SET
                language=excluded.language,
                cycle_preference=excluded.cycle_preference,
                risk_preference=excluded.risk_preference,
                watchlist=excluded.watchlist,
                updated_at=excluded.updated_at
                """,
                row,
            )
        row["watchlist"] = watchlist
        return self.response(row)

    def format_strategy(self, row: JsonDict) -> JsonDict:
        formatted = dict(row)
        formatted["masterId"] = formatted.pop("master_id")
        formatted["takeProfit"] = formatted.pop("take_profit")
        formatted["stopLoss"] = formatted.pop("stop_loss")
        formatted["createdAt"] = formatted.pop("created_at")
        formatted["updatedAt"] = formatted.pop("updated_at")
        return formatted


def create_app(db_path: Optional[str] = None) -> TradingMastersApp:
    resolved = db_path or os.environ.get("ATM_DB_PATH") or os.path.join(os.getcwd(), "backend.sqlite3")
    return TradingMastersApp(resolved)


class ApiHandler(BaseHTTPRequestHandler):
    app: TradingMastersApp

    def do_OPTIONS(self) -> None:
        self.send_response_body(*self.app.handle("OPTIONS", self.path, headers=dict(self.headers)))

    def do_GET(self) -> None:
        self.send_response_body(*self.app.handle("GET", self.path, headers=dict(self.headers)))

    def do_POST(self) -> None:
        self.send_response_body(*self.app.handle("POST", self.path, self.read_body(), headers=dict(self.headers)))

    def do_PUT(self) -> None:
        self.send_response_body(*self.app.handle("PUT", self.path, self.read_body(), headers=dict(self.headers)))

    def do_PATCH(self) -> None:
        self.send_response_body(*self.app.handle("PATCH", self.path, self.read_body(), headers=dict(self.headers)))

    def read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length", "0"))
        return self.rfile.read(length) if length else b""

    def send_response_body(self, status: int, headers: Dict[str, str], body: bytes) -> None:
        self.send_response(status)
        for key, value in headers.items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt: str, *args: Any) -> None:
        if os.environ.get("ATM_ACCESS_LOG") == "1":
            super().log_message(fmt, *args)


def make_handler(app: TradingMastersApp) -> Callable:
    class BoundApiHandler(ApiHandler):
        pass

    BoundApiHandler.app = app
    return BoundApiHandler


def run_server(host: str = "127.0.0.1", port: int = 8787, db_path: Optional[str] = None) -> None:
    app = create_app(db_path)
    if os.environ.get("ATM_SCHEDULER") == "1":
        tick_sec = int(os.environ.get("ATM_SCAN_TICK_SEC", "30"))
        thread = threading.Thread(target=app.scheduler_loop, args=(tick_sec,), daemon=True)
        thread.start()
    server = ThreadingHTTPServer((host, port), make_handler(app))
    print(f"AI Trading Masters API listening on http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run_server(
        host=os.environ.get("ATM_HOST", "127.0.0.1"),
        port=int(os.environ.get("ATM_PORT", "8787")),
        db_path=os.environ.get("ATM_DB_PATH"),
    )
