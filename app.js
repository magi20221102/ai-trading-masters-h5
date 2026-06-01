let masters = [
  { id: "pullback", name: "回调低吸派", short: "低", type: "日内", fit: "趋势回踩", win: 72, payoff: 1.8, drawdown: 6.2, score: 92, color: "green", note: "等待突破后的第一次有效回踩" },
  { id: "volume", name: "量价共振派", short: "量", type: "短线", fit: "放量突破", win: 68, payoff: 1.6, drawdown: 7.4, score: 86, color: "cyan", note: "价格与成交量同步确认后出手" },
  { id: "trend", name: "趋势突破派", short: "突", type: "日内", fit: "单边趋势", win: 64, payoff: 1.7, drawdown: 8.1, score: 81, color: "green", note: "突破关键压力后跟随趋势" },
  { id: "funding", name: "资金费率派", short: "费", type: "事件", fit: "多空拥挤", win: 61, payoff: 1.5, drawdown: 5.9, score: 77, color: "amber", note: "用资金费率识别拥挤交易" },
  { id: "liquidation", name: "爆仓猎手派", short: "爆", type: "短线", fit: "高波动插针", win: 58, payoff: 2.1, drawdown: 11.6, score: 73, color: "red", note: "只在清算热区附近触发" },
  { id: "risk", name: "保守风控派", short: "稳", type: "波段", fit: "高风险行情", win: 60, payoff: 1.3, drawdown: 3.8, score: 75, color: "violet", note: "优先控制回撤，信号较少" },
  { id: "range", name: "箱体均值派", short: "箱", type: "波段", fit: "震荡区间", win: 63, payoff: 1.35, drawdown: 4.8, score: 76, color: "cyan", note: "只在区间边缘做均值回归" },
  { id: "multi_timeframe", name: "多周期共振派", short: "共", type: "波段", fit: "大小周期一致", win: 66, payoff: 1.65, drawdown: 6.8, score: 83, color: "green", note: "大周期定方向，小周期找入场" },
  { id: "sentiment", name: "情绪反转派", short: "绪", type: "事件", fit: "极端情绪反转", win: 59, payoff: 1.9, drawdown: 9.2, score: 74, color: "red", note: "拥挤一致后等待反向确认" },
  { id: "onchain", name: "链上事件派", short: "链", type: "事件", fit: "链上异动", win: 57, payoff: 1.75, drawdown: 8.6, score: 71, color: "amber", note: "观察交易所流入与巨鲸转账" },
];

let algorithmRules = {
  pullback: {
    sources: ["趋势跟随", "价格行为", "均线回踩"],
    scan: "5分钟轻量扫描；15m/1h K线收盘后深度分析",
    regime: "上升趋势中的第一次或第二次回踩",
    indicators: ["EMA20/EMA60", "RSI 45-60 回升", "缩量回踩", "支撑位确认"],
    entry: [
      "大周期 EMA20 位于 EMA60 上方，趋势保持向上。",
      "价格回踩 EMA20、EMA60 或前突破位后止跌。",
      "回踩量能低于突破量能，反弹 K 线重新放量。",
      "入场区间取支撑位上方 0.15%-0.35% 的缓冲区域。",
    ],
    stop: [
      "止损放在回踩低点或关键支撑下方。",
      "若 15m 收盘跌破失效位，不继续等待反抽。",
      "单笔建议风险不超过账户权益的 0.5%-1%。",
    ],
    takeProfit: [
      "第一止盈看前高或 1R-1.5R。",
      "第二止盈看突破延续位或 2R。",
      "触发第一止盈后，剩余仓位用成本价或 EMA20 移动止损。",
    ],
    wait: [
      "趋势不清晰时观望。",
      "回踩没有缩量，或资金费率过热时观望。",
      "跌破支撑后不追多，等待下一轮结构。",
    ],
  },
  volume: {
    sources: ["Wyckoff量价", "突破确认", "成交量异常"],
    scan: "1-3分钟扫描成交量；放量突破时触发深度分析",
    regime: "区间突破、放量延续、关键位争夺",
    indicators: ["成交量均值", "实体K线", "突破位", "回踩确认"],
    entry: [
      "价格突破近 20-50 根 K线高点或区间边界。",
      "成交量大于过去 20 根均量的 1.3 倍。",
      "突破 K 线实体占比高，影线不过长。",
      "若回踩不跌回突破位，生成二次确认入场。",
    ],
    stop: [
      "止损放在突破位下方或放量 K 线低点下方。",
      "突破后快速跌回区间，判定假突破并失效。",
      "高波动时降低信心分和建议仓位。",
    ],
    takeProfit: [
      "第一止盈看箱体等幅目标。",
      "第二止盈看成交量衰减或上方压力区。",
      "若继续放量，允许移动止盈延长持仓。",
    ],
    wait: [
      "无量突破不出策略。",
      "只放量但价格不动，判定为分歧，不追单。",
      "连续长影线时等待收盘确认。",
    ],
  },
  trend: {
    sources: ["海龟交易", "通道突破", "ATR风控"],
    scan: "5-15分钟轻量扫描；突破通道或大周期收盘时深度分析",
    regime: "强趋势、单边行情、通道突破",
    indicators: ["Donchian通道", "ATR", "EMA趋势", "MACD"],
    entry: [
      "价格突破过去 N 根 K线高点做多，跌破低点做空。",
      "EMA20 与 EMA60 同向排列。",
      "ATR 不处于极端异常，避免追在波动尾端。",
      "突破方向与 MACD 动能一致时提高信心分。",
    ],
    stop: [
      "使用 1.5-2 倍 ATR 设置初始止损。",
      "通道突破失败并重新回到区间内，策略失效。",
      "连续两次假突破后进入冷却。",
    ],
    takeProfit: [
      "不急于固定止盈，优先让利润奔跑。",
      "趋势减弱或跌破短周期均线时减仓。",
      "盈利超过 2R 后启动移动止损。",
    ],
    wait: [
      "震荡区间内不交易。",
      "突破距离止损过远，收益风险比不足时观望。",
      "成交量不配合时降低策略优先级。",
    ],
  },
  funding: {
    sources: ["资金费率", "持仓量OI", "拥挤交易反向"],
    scan: "15-30分钟扫描；资金费率/OI异常时触发",
    regime: "多空拥挤、资金费率极端、逼空/多杀多前后",
    indicators: ["Funding Rate", "Open Interest", "多空比", "价格背离"],
    entry: [
      "价格上涨、OI上升、正资金费率极高，警惕多头拥挤。",
      "价格下跌、OI上升、负资金费率极低，警惕空头拥挤。",
      "资金极端但价格无法延续时，寻找反向机会。",
      "必须等待价格结构确认，不提前猜顶底。",
    ],
    stop: [
      "止损放在拥挤结构继续延续的确认位之外。",
      "资金费率极端但价格继续强趋势，不逆势硬做。",
      "事件型策略仓位建议低于普通策略。",
    ],
    takeProfit: [
      "第一止盈看拥挤仓位释放后的均值回归位。",
      "第二止盈看OI快速下降后的动能衰减。",
      "反向策略不恋战，达到目标后优先落袋。",
    ],
    wait: [
      "资金费率正常时不强行输出。",
      "OI与价格方向不一致时等待更多确认。",
      "交易所数据分歧过大时观望。",
    ],
  },
  liquidation: {
    sources: ["清算热区", "插针反转", "短线流动性"],
    scan: "30秒-1分钟扫描；爆仓潮/插针时立即触发",
    regime: "高波动、插针、清算瀑布",
    indicators: ["爆仓量", "清算热力区", "长影线", "OI急降"],
    entry: [
      "价格触及清算密集区并出现长影线收回。",
      "爆仓量放大后，OI快速下降，卖压或买压释放。",
      "短周期出现反包或止跌结构后才入场。",
      "只给短线策略，持仓时间通常不超过 20 分钟。",
    ],
    stop: [
      "止损必须紧贴插针极值外侧。",
      "若价格再次跌破/突破插针极值，策略立即失效。",
      "风险等级默认中高，不推荐新手默认跟随。",
    ],
    takeProfit: [
      "第一止盈看插针回补的 50%。",
      "第二止盈看插针前震荡中轴。",
      "若反弹无量，提前收紧止盈。",
    ],
    wait: [
      "没有爆仓数据确认时不触发。",
      "插针后无法快速收回时观望。",
      "流动性过差的币种不输出策略。",
    ],
  },
  risk: {
    sources: ["Van Tharp仓位管理", "盈亏比", "回撤控制"],
    scan: "1小时扫描；大波动或策略拥挤时触发",
    regime: "高风险行情、方向混乱、波段确认",
    indicators: ["ATR", "最大回撤", "R倍数", "多周期一致性"],
    entry: [
      "只有多周期方向一致时才考虑出手。",
      "入场点必须靠近明确支撑/压力，不能追价。",
      "预期盈亏比低于 1.5 不发交易策略。",
      "风险温度过高时优先输出观望。",
    ],
    stop: [
      "每条策略必须先定义最大亏损。",
      "单笔风险建议不超过账户权益的 0.5%。",
      "连续亏损后自动进入冷却。",
    ],
    takeProfit: [
      "优先分批止盈，降低心理压力。",
      "到达 1R 后可移动止损到成本附近。",
      "行情不配合时允许主动结束策略。",
    ],
    wait: [
      "方向分歧大时观望。",
      "止损距离过大时观望。",
      "重大事件前后不做模糊策略。",
    ],
  },
  range: {
    sources: ["均值回归", "区间交易"],
    scan: "15分钟扫描区间边界；1h收盘确认",
    regime: "低波动震荡区间",
    indicators: ["布林带", "VWAP", "箱体高低点"],
    entry: ["靠近箱体边界。", "假突破回收。", "量能未扩张。"],
    stop: ["有效突破箱体外侧。"],
    takeProfit: ["区间中轴和对侧边界。"],
    wait: ["单边趋势增强时观望。"],
  },
  multi_timeframe: {
    sources: ["多周期结构", "动能确认"],
    scan: "15分钟轻扫；1h/4h收盘后深度分析",
    regime: "大周期方向清晰，小周期给入场",
    indicators: ["EMA趋势", "MACD", "结构高低点"],
    entry: ["4h方向明确。", "1h回调不破结构。", "15m出现同向触发。"],
    stop: ["小周期结构失效。"],
    takeProfit: ["前高前低和大周期目标位。"],
    wait: ["周期方向冲突时观望。"],
  },
  sentiment: {
    sources: ["市场情绪", "多空比", "量价反转"],
    scan: "5分钟扫描情绪极值；极端读数触发",
    regime: "一致预期后的反向修复",
    indicators: ["多空比", "恐慌贪婪", "成交量"],
    entry: ["情绪达到极值。", "价格不再延续。", "反向K线确认。"],
    stop: ["突破情绪极值对应价格。"],
    takeProfit: ["均值回归区域。"],
    wait: ["情绪未极端时观望。"],
  },
  onchain: {
    sources: ["交易所流入流出", "巨鲸转账"],
    scan: "30分钟扫描链上异动；大额流入触发",
    regime: "链上资金异动影响预期",
    indicators: ["Exchange Inflow", "Whale Transfer", "Stablecoin Flow"],
    entry: ["链上异动与价格结构同向。", "现货/合约量能确认。"],
    stop: ["链上信号被价格反向吞没。"],
    takeProfit: ["事件影响衰减区。"],
    wait: ["链上信号与价格背离时观望。"],
  },
};

const i18n = {
  zh: {
    lang: "zh",
    dir: "ltr",
    brand: "AI虚拟交易大师",
    home: "策略大厅",
    market: "币种策略",
    strategy: "策略详情",
    ranking: "大师排行榜",
    history: "历史战绩",
    preferences: "我的偏好",
    membership: "会员方案",
    rules: "大师算法库",
    all: "全部",
    scalping: "短线",
    intraday: "日内",
    swing: "波段",
    event: "事件",
    viewBtc: "查看 BTC 策略",
    setAlert: "设置提醒",
    currentState: "当前市场状态",
    topMaster: "今日最适配大师",
    viewRanking: "查看榜单",
    strategyList: "策略",
    liveTracking: "正在追踪",
    riskNotice: "风险提示",
    riskCopy: "本产品仅用于行情分析和策略研究，不构成投资建议，不承诺收益。",
    long: "看多",
    short: "看空",
    wait: "观望",
    entryRules: "入场规则",
    stopRules: "止损规则",
    takeProfitRules: "止盈规则",
    waitRules: "观望条件",
    callRhythm: "调用节奏",
    coreIndicators: "核心指标",
    suitableMarket: "适合行情",
    scanFrequency: "调用频率",
    masterAlgorithm: "大师算法库",
    languageChanged: "语言已切换",
    aiScan: "AI扫描",
    dataLatency: "数据延迟",
    strategyQuality: "策略质量",
    mastersOnline: "10 位大师在线",
    heroTitle: "趋势回踩窗口正在打开",
    heroDesc: "10 位虚拟大师完成本轮扫描，当前由回调低吸派主导，多头共识增强，但风险温度仍处中高位。",
    marketPhase: "行情阶段",
    consensus: "多空共识",
    recommendedSchool: "推荐流派",
    opportunityWindow: "机会窗口",
    bullishConsensus: "7多 · 2空 · 3观望",
    minutes45: "45分钟",
    mustRead: "必读",
    decisionBrief: "当前更像“趋势回踩后的二次确认”，优先参考回调低吸派与量价共振派；若 15m 收盘跌破关键支撑，所有多头策略降级。",
    viewRules: "查看规则",
    executeStrategy: "执行策略",
    masters: {
      pullback: "回调低吸派",
      volume: "量价共振派",
      trend: "趋势突破派",
      funding: "资金费率派",
      liquidation: "爆仓猎手派",
      risk: "保守风控派",
    },
  },
  en: {
    lang: "en",
    dir: "ltr",
    brand: "AI Trading Masters",
    home: "Strategy Hub",
    market: "Markets",
    strategy: "Strategy Detail",
    ranking: "Master Rankings",
    history: "Track Record",
    preferences: "Preferences",
    membership: "Plans",
    rules: "Master Algorithms",
    all: "All",
    scalping: "Scalping",
    intraday: "Intraday",
    swing: "Swing",
    event: "Event",
    viewBtc: "View BTC Strategy",
    setAlert: "Set Alert",
    currentState: "Market State",
    topMaster: "Best-Fit Master",
    viewRanking: "View Ranking",
    strategyList: "Strategies",
    liveTracking: "tracking",
    riskNotice: "Risk Notice",
    riskCopy: "This product is for market analysis and strategy research only. It is not investment advice and does not promise returns.",
    long: "Bullish",
    short: "Bearish",
    wait: "Wait",
    entryRules: "Entry Rules",
    stopRules: "Stop Rules",
    takeProfitRules: "Take-Profit Rules",
    waitRules: "Wait Conditions",
    callRhythm: "Call Rhythm",
    coreIndicators: "Core Indicators",
    suitableMarket: "Suitable Market",
    scanFrequency: "Scan Frequency",
    masterAlgorithm: "Master Algorithms",
    languageChanged: "Language switched",
    aiScan: "AI Scan",
    dataLatency: "Data Latency",
    strategyQuality: "Signal Quality",
    mastersOnline: "10 masters online",
    heroTitle: "Pullback window is opening",
    heroDesc: "10 virtual masters completed this scan. Pullback logic leads the current setup, bullish consensus is improving, but risk remains elevated.",
    marketPhase: "Market Phase",
    consensus: "Consensus",
    recommendedSchool: "Recommended Style",
    opportunityWindow: "Opportunity Window",
    bullishConsensus: "7 long · 2 short · 3 wait",
    minutes45: "45 min",
    mustRead: "Must read",
    decisionBrief: "The setup now looks like a second confirmation after a trend pullback. Prioritize Pullback Buyer and Volume-Price Master; if the 15m close breaks key support, downgrade all bullish strategies.",
    viewRules: "View Rules",
    executeStrategy: "Execute",
    masters: {
      pullback: "Pullback Buyer",
      volume: "Volume-Price Master",
      trend: "Trend Breakout",
      funding: "Funding-Rate Analyst",
      liquidation: "Liquidation Hunter",
      risk: "Risk Guardian",
    },
  },
  ar: {
    lang: "ar",
    dir: "rtl",
    brand: "أساتذة التداول بالذكاء الاصطناعي",
    home: "مركز الاستراتيجيات",
    market: "الأسواق",
    strategy: "تفاصيل الاستراتيجية",
    ranking: "ترتيب الأساتذة",
    history: "السجل",
    preferences: "التفضيلات",
    membership: "الخطط",
    rules: "خوارزميات الأساتذة",
    all: "الكل",
    scalping: "قصير",
    intraday: "يومي",
    swing: "متوسط",
    event: "حدث",
    viewBtc: "عرض استراتيجية BTC",
    setAlert: "تنبيه",
    currentState: "حالة السوق",
    topMaster: "الأستاذ الأنسب",
    viewRanking: "عرض الترتيب",
    strategyList: "الاستراتيجيات",
    liveTracking: "قيد المتابعة",
    riskNotice: "تنبيه المخاطر",
    riskCopy: "هذا المنتج مخصص لتحليل السوق وبحث الاستراتيجيات فقط، ولا يعد نصيحة استثمارية ولا يضمن العوائد.",
    long: "صعود",
    short: "هبوط",
    wait: "انتظار",
    entryRules: "قواعد الدخول",
    stopRules: "قواعد وقف الخسارة",
    takeProfitRules: "قواعد جني الربح",
    waitRules: "شروط الانتظار",
    callRhythm: "إيقاع الاستدعاء",
    coreIndicators: "المؤشرات الأساسية",
    suitableMarket: "السوق المناسب",
    scanFrequency: "تكرار الفحص",
    masterAlgorithm: "خوارزميات الأساتذة",
    languageChanged: "تم تغيير اللغة",
    aiScan: "فحص AI",
    dataLatency: "تأخر البيانات",
    strategyQuality: "جودة الإشارة",
    mastersOnline: "10 أساتذة متصلون",
    heroTitle: "نافذة الارتداد تفتح الآن",
    heroDesc: "أكمل 12 أستاذًا افتراضيًا هذا الفحص. منطق الارتداد يقود الإعداد الحالي، والإجماع الصاعد يتحسن، لكن مستوى المخاطر لا يزال مرتفعًا.",
    marketPhase: "مرحلة السوق",
    consensus: "الإجماع",
    recommendedSchool: "الأسلوب المقترح",
    opportunityWindow: "نافذة الفرصة",
    bullishConsensus: "7 صعود · 2 هبوط · 3 انتظار",
    minutes45: "45 دقيقة",
    mustRead: "مهم",
    decisionBrief: "يشبه الإعداد الحالي تأكيدًا ثانيًا بعد ارتداد الاتجاه. أعطِ الأولوية لصياد الارتداد وخبير الحجم والسعر؛ وإذا أغلق إطار 15 دقيقة دون الدعم الرئيسي، يتم خفض كل الاستراتيجيات الصاعدة.",
    viewRules: "عرض القواعد",
    executeStrategy: "تنفيذ",
    masters: {
      pullback: "صياد الارتداد",
      volume: "خبير الحجم والسعر",
      trend: "اختراق الاتجاه",
      funding: "محلل التمويل",
      liquidation: "صياد التصفية",
      risk: "حارس المخاطر",
    },
  },
};

let markets = [
  { symbol: "BTC/USDT", price: "68,420", change: "+2.31%", tag: "趋势回踩", long: 7, short: 2, wait: 3 },
  { symbol: "ETH/USDT", price: "3,742", change: "+0.84%", tag: "箱体上沿", long: 3, short: 2, wait: 7 },
  { symbol: "SOL/USDT", price: "176.8", change: "-1.12%", tag: "高波动回落", long: 2, short: 6, wait: 4 },
  { symbol: "BNB/USDT", price: "612.4", change: "+0.42%", tag: "低波动整理", long: 4, short: 2, wait: 6 },
];

let strategies = [
  {
    id: "btc-long",
    symbol: "BTC/USDT",
    price: "68,420",
    change: "+2.31%",
    masterId: "pullback",
    direction: "做多",
    timeframe: "15m",
    confidence: 78,
    risk: "中",
    entry: "68,200-68,400",
    takeProfit: "69,100 / 69,800",
    stopLoss: "67,800",
    status: "追踪中",
    result: "+1.8%",
    reason: "价格处于突破后的第一次回踩，15m 结构仍保持更高低点。成交量没有明显衰减，资金费率未进入过热区，适合小仓位等待回踩确认。",
    invalidation: "若跌破 67,800 且 15m K线收盘无法收回，策略自动判定失效。",
  },
  {
    id: "eth-watch",
    symbol: "ETH/USDT",
    price: "3,742",
    change: "+0.84%",
    masterId: "risk",
    direction: "观望",
    timeframe: "1h",
    confidence: 63,
    risk: "低",
    entry: "等待 3,780 突破",
    takeProfit: "未触发",
    stopLoss: "3,680",
    status: "等待确认",
    result: "观望",
    reason: "ETH 当前位于窄幅震荡区间上沿附近，追多收益风险比不足，保守风控派建议等待方向确认。",
    invalidation: "若放量突破 3,780，可重新评估日内多头策略。",
  },
  {
    id: "sol-short",
    symbol: "SOL/USDT",
    price: "176.8",
    change: "-1.12%",
    masterId: "trend",
    direction: "做空",
    timeframe: "4h",
    confidence: 69,
    risk: "中高",
    entry: "178.0-180.0",
    takeProfit: "171.5 / 166.0",
    stopLoss: "183.4",
    status: "等待入场",
    result: "未触发",
    reason: "4h 趋势上沿多次受阻，反弹量能减弱，若价格再次回抽压力区无法突破，空头策略更有优势。",
    invalidation: "若 4h 收盘站上 183.4，空头结构失效。",
  },
];

let history = [
  { symbol: "BTC/USDT", master: "回调低吸派", side: "做多", timeframe: "15m", outcome: "止盈", pnl: "+1.8%", time: "42分钟", tag: "趋势回踩" },
  { symbol: "ETH/USDT", master: "资金费率派", side: "做空", timeframe: "1h", outcome: "止损", pnl: "-0.7%", time: "3小时", tag: "多头拥挤" },
  { symbol: "SOL/USDT", master: "保守风控派", side: "观望", timeframe: "4h", outcome: "避险", pnl: "0.0%", time: "1天", tag: "高波动" },
  { symbol: "BNB/USDT", master: "量价共振派", side: "做多", timeframe: "5m", outcome: "止盈", pnl: "+0.9%", time: "18分钟", tag: "放量突破" },
];

const state = {
  view: "home",
  selectedStrategyId: "btc-long",
  selectedMarket: "BTC/USDT",
  selectedTimeframe: "15m",
  rankFilter: "7天",
  homeFilter: "全部",
  riskPreference: "平衡",
  cyclePreference: "日内",
  selectedPlan: "Pro版",
  selectedMasterId: "pullback",
  language: "zh",
  overlay: null,
  toast: "",
  apiStatus: "local",
};

const titles = {
  home: "home",
  market: "market",
  strategy: "strategy",
  ranking: "ranking",
  history: "history",
  preferences: "preferences",
  membership: "membership",
  rules: "rules",
};

const app = document.querySelector("#app");
const title = document.querySelector("#view-title");
const navItems = document.querySelectorAll(".nav-item");
const menuButton = document.querySelector('[aria-label="打开菜单"]');
const alertButton = document.querySelector('[aria-label="通知"]');
const languageTrigger = document.querySelector("[data-language-trigger]");
const currentLanguage = document.querySelector(".current-language");
const DEFAULT_API_BASE = "https://ai-trading-masters-api.onrender.com";
const API_BASE = new URLSearchParams(location.search).get("api") || window.ATM_API_BASE || (window.localStorage ? localStorage.getItem("ATM_API_BASE") : "") || DEFAULT_API_BASE;

function directionFromApi(value) {
  if (value === "short") return "做空";
  if (value === "wait") return "观望";
  return "做多";
}

function riskFromApi(value) {
  return {
    low: "低",
    medium: "中",
    medium_high: "中高",
    high: "高",
  }[value] || value || "中";
}

function normalizeBootstrap(data) {
  if (Array.isArray(data.masters) && data.masters.length) {
    masters = data.masters.map((item) => ({
      id: item.id,
      name: item.name,
      advisorName: item.advisorName || item.advisor_name || item.name,
      displayName: item.displayName || `${item.advisorName || item.name} · ${item.name}`,
      logicProfile: item.logicProfile || item.logic_profile || item.fit,
      performance: item.performance || {},
      short: (item.advisorName || item.name || item.id).slice(0, 1),
      type: { scalping: "短线", intraday: "日内", swing: "波段", event: "事件" }[item.type] || item.type,
      fit: item.fit,
      win: Number(item.win),
      payoff: Number(item.payoff),
      drawdown: Number(item.drawdown),
      score: Number(item.score),
      color: item.risk === "aggressive" ? "red" : item.risk === "cautious" ? "violet" : "green",
      note: item.fit,
    }));
  }

  if (Array.isArray(data.markets) && data.markets.length) {
    markets = data.markets.map((item) => ({
      symbol: item.symbol,
      price: item.price,
      change: item.change,
      tag: item.tag,
      long: Number(item.long_count ?? item.long ?? 0),
      short: Number(item.short_count ?? item.short ?? 0),
      wait: Number(item.wait_count ?? item.wait ?? 0),
    }));
  }

  if (Array.isArray(data.strategies) && data.strategies.length) {
    strategies = data.strategies.map((item) => ({
      id: item.id,
      symbol: item.symbol,
      price: markets.find((market) => market.symbol === item.symbol)?.price || "",
      change: markets.find((market) => market.symbol === item.symbol)?.change || "",
      masterId: item.masterId || item.master_id,
      direction: directionFromApi(item.direction),
      timeframe: item.timeframe,
      confidence: Number(item.confidence),
      risk: riskFromApi(item.risk),
      entry: item.entry,
      takeProfit: item.takeProfit || item.take_profit,
      stopLoss: item.stopLoss || item.stop_loss,
      status: item.status,
      result: item.result,
      reason: item.reason,
      invalidation: "若价格触发失效条件，策略自动结束并进入历史记录。",
    }));
  }

  if (Array.isArray(data.history) && data.history.length) {
    history = data.history.map((item) => ({
      symbol: item.symbol,
      master: item.master,
      side: directionFromApi(item.direction),
      timeframe: item.timeframe,
      outcome: item.outcome,
      pnl: item.pnl,
      time: item.duration,
      tag: item.market_tag,
    }));
  }

  if (data.algorithmRules) {
    algorithmRules = data.algorithmRules;
  }
}

async function loadBackendData() {
  if (!API_BASE) return;
  try {
    const response = await fetch(`${API_BASE}/api/bootstrap`, { headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error(`API ${response.status}`);
    normalizeBootstrap(await response.json());
    state.apiStatus = "live";
    render();
  } catch (error) {
    state.apiStatus = "local";
    console.warn("Backend unavailable, using local fallback data.", error);
  }
}

function t(key) {
  return i18n[state.language][key] || i18n.zh[key] || key;
}

function masterName(masterOrId) {
  const id = typeof masterOrId === "string" ? masterOrId : masterOrId.id;
  const master = getMaster(id);
  return master.displayName || i18n[state.language].masters?.[id] || master.name;
}

function directionLabel(value) {
  if (value === "做空") return t("short");
  if (value === "观望") return t("wait");
  return t("long");
}

function setLanguage(language) {
  state.language = language;
  document.documentElement.lang = i18n[language].lang;
  document.documentElement.dir = i18n[language].dir;
  state.overlay = null;
  showToast(t("languageChanged"));
}

function currentLanguageLabel() {
  return {
    zh: "中",
    en: "EN",
    ar: "AR",
  }[state.language];
}

function getMaster(id) {
  return masters.find((master) => master.id === id) || masters[0];
}

function getAlgorithm(id) {
  return algorithmRules[id] || algorithmRules.pullback;
}

function badgeClass(value) {
  if (value === "做空" || value === "止损") return "badge red";
  if (value === "观望" || value === "等待确认" || value === "未触发") return "badge amber";
  return "badge";
}

function directionClass(value) {
  if (value === "做空") return "bear";
  if (value === "观望") return "wait";
  return "bull";
}

function currentMarket() {
  return markets.find((market) => market.symbol === state.selectedMarket) || markets[0];
}

function filteredStrategies() {
  if (state.homeFilter === "全部") return strategies;
  return strategies.filter((strategy) => getMaster(strategy.masterId).type === state.homeFilter);
}

function showToast(message) {
  state.toast = message;
  render();
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => {
    state.toast = "";
    render();
  }, 1800);
}

function renderOverlay() {
  if (!state.overlay) return "";

  if (state.overlay === "language") {
    const options = [
      ["zh", "简体中文", "Chinese"],
      ["en", "English", "English"],
      ["ar", "العربية", "Arabic RTL"],
    ];

    return `
      <div class="overlay" role="dialog" aria-modal="true" aria-label="Language">
        <div class="sheet language-sheet">
          <div class="card-head">
            <div>
              <p class="card-title">Language</p>
              <span class="subtle">Choose interface language</span>
            </div>
            <button class="icon-button" type="button" data-dismiss>×</button>
          </div>
          <div class="language-options">
            ${options.map(([lang, name, hint]) => `
              <button class="language-option ${state.language === lang ? "active" : ""}" type="button" data-lang="${lang}">
                <b>${name}</b>
                <span>${hint}</span>
                <i>${state.language === lang ? "✓" : ""}</i>
              </button>
            `).join("")}
          </div>
        </div>
      </div>
    `;
  }

  if (state.overlay === "alerts") {
    return `
      <div class="overlay" role="dialog" aria-modal="true" aria-label="提醒中心">
        <div class="sheet">
          <div class="card-head">
            <p class="card-title">提醒中心</p>
            <button class="icon-button" type="button" data-dismiss>×</button>
          </div>
          <div class="stack">
            <div class="alert-item"><b>BTC 入场触发</b><span>回调低吸派策略已进入 68,200-68,400 区间。</span></div>
            <div class="alert-item"><b>风险升温</b><span>BTC 5m 波动放大，短线策略建议降低仓位。</span></div>
            <div class="alert-item"><b>榜单变化</b><span>量价共振派升至短线榜第 1。</span></div>
          </div>
        </div>
      </div>
    `;
  }

  return `
    <div class="overlay" role="dialog" aria-modal="true" aria-label="快捷菜单">
      <div class="sheet">
        <div class="card-head">
          <p class="card-title">快捷菜单</p>
          <button class="icon-button" type="button" data-dismiss>×</button>
        </div>
        <div class="quick-grid">
          <button type="button" data-view-link="market">币种监控</button>
          <button type="button" data-view-link="history">策略复盘</button>
          <button type="button" data-view-link="rules">大师算法</button>
          <button type="button" data-view-link="membership">升级会员</button>
          <button type="button" data-alert>提醒设置</button>
        </div>
      </div>
    </div>
  `;
}

function renderLiveStrip() {
  return `
    <section class="live-strip" aria-label="实时情报">
      <div><span>${t("aiScan")}</span><b>${t("mastersOnline")}</b></div>
      <div><span>${t("dataLatency")}</span><b class="green">0.8s</b></div>
      <div><span>${state.apiStatus === "live" ? "API" : t("strategyQuality")}</span><b class="cyan">${state.apiStatus === "live" ? "Live" : "A-"}</b></div>
    </section>
  `;
}

function renderTrustPanel() {
  return `
    <section class="trust-panel">
      <div>
        <b>透明战绩</b>
        <span>成功、失败、未触发都会记录</span>
      </div>
      <div>
        <b>风控优先</b>
        <span>每条策略必须有止损和失效条件</span>
      </div>
    </section>
  `;
}

function renderLanguageSwitcher() {
  return `
    <div class="language-switcher" aria-label="Language switcher" hidden></div>
  `;
}

function renderMarketPulse() {
  return `
    <section class="market-pulse" aria-label="Market pulse">
      <div>
        <span>Volatility</span>
        <b class="amber">74</b>
        <i style="--value:74%"></i>
      </div>
      <div>
        <span>Momentum</span>
        <b class="green">68</b>
        <i style="--value:68%"></i>
      </div>
      <div>
        <span>Funding Heat</span>
        <b class="cyan">41</b>
        <i style="--value:41%"></i>
      </div>
    </section>
  `;
}

function renderCommandCenter() {
  const top = masters[0];
  return `
    <section class="command-center surface-glow">
      <div class="command-copy">
        <span>COMMAND CENTER</span>
        <h2>${masterName(top)} · BTC 15m</h2>
        <p>${t("heroDesc")}</p>
      </div>
      <div class="signal-score">
        <b>92</b>
        <span>Fit Score</span>
      </div>
      <div class="command-grid">
        <div><span>${t("consensus")}</span><b>${t("bullishConsensus")}</b></div>
        <div><span>${t("opportunityWindow")}</span><b>${t("minutes45")}</b></div>
        <div><span>Risk Heat</span><b class="amber">Medium+</b></div>
      </div>
    </section>
  `;
}

function renderProInsight() {
  return `
    <section class="pro-insight">
      <div class="insight-head">
        <span>AI DECISION BRIEF</span>
        <b>A-</b>
      </div>
      <p>${t("decisionBrief")}</p>
      <div class="insight-actions">
        <button type="button" data-master="pullback">${t("viewRules")}</button>
        <button type="button" data-strategy="btc-long">${t("executeStrategy")}</button>
      </div>
    </section>
  `;
}

function renderExecutionPanel(strategy) {
  const riskReward = strategy.direction === "观望" ? "等待确认" : "约 1 : 2.1";
  return `
    <section class="execution-panel">
      <div class="execution-main">
        <span>Execution Plan</span>
        <b>${riskReward}</b>
      </div>
      <div class="execution-grid">
        <div><span>Entry</span><b>${strategy.entry}</b></div>
        <div><span>TP</span><b>${strategy.takeProfit}</b></div>
        <div><span>SL</span><b>${strategy.stopLoss}</b></div>
      </div>
    </section>
  `;
}

function strategyRow(strategy) {
  const master = getMaster(strategy.masterId);
  return `
    <button class="strategy-row strategy-card ${directionClass(strategy.direction)}" type="button" data-strategy="${strategy.id}">
      <span class="avatar ${master.color === "green" ? "green-bg" : ""}">${master.short}</span>
      <span class="row-main">
        <b>${strategy.symbol} ${strategy.timeframe} ${directionLabel(strategy.direction)}</b>
        <span>${masterName(master)} · ${strategy.status} · ${strategy.entry}</span>
      </span>
      <span class="strategy-meta">
        <i>${strategy.confidence}</i>
        <em>${directionLabel(strategy.direction)}</em>
      </span>
    </button>
  `;
}

function masterRow(master, index = 0) {
  return `
    <button class="master-row intel-card" type="button" data-master="${master.id}">
      <span class="avatar master-medal ${master.color === "green" ? "green-bg" : ""}">${index || master.short}</span>
      <span class="row-main">
        <b>${master.displayName || masterName(master)}</b>
        <span>${master.fit} · 逻辑胜率 ${master.performance?.logicWinRate ?? master.win}% · 样本 ${master.performance?.completedStrategies ?? 0}/${master.performance?.totalStrategies ?? 0}</span>
        <span class="progress"><i style="width:${master.performance?.logicWinRate ?? master.win}%"></i></span>
      </span>
      <span class="score green">${master.score}分</span>
    </button>
  `;
}

function renderRuleList(title, items, tone = "") {
  return `
    <section class="card">
      <div class="card-head">
        <p class="card-title">${title}</p>
        <span class="badge ${tone}">${items.length} 条</span>
      </div>
      <div class="rule-grid">
        ${items.map((item, index) => `
          <div class="rule-step">
            <i>${index + 1}</i>
            <span>${item}</span>
          </div>
        `).join("")}
      </div>
    </section>
  `;
}

function renderHome() {
  const top = masters[0];
  const visibleStrategies = filteredStrategies();
  return `
    <div class="stack">
      ${renderLiveStrip()}
      <div class="chip-row">
        ${[
          ["全部", t("all")],
          ["短线", t("scalping")],
          ["日内", t("intraday")],
          ["波段", t("swing")],
          ["事件", t("event")],
        ].map(([filter, label]) => `<button class="chip ${state.homeFilter === filter ? "active" : ""}" type="button" data-home-filter="${filter}">${label}</button>`).join("")}
      </div>

      ${renderCommandCenter()}

      ${renderMarketPulse()}
      ${renderProInsight()}

      <section class="card">
        <div class="action-row">
          <button class="primary-action" type="button" data-view-link="market">${t("viewBtc")}</button>
          <button class="secondary-action" type="button" data-alert>${t("setAlert")}</button>
        </div>
      </section>

      <section class="card">
        <div class="card-head">
          <p class="card-title">${t("topMaster")}</p>
          <button class="chip active" type="button" data-view-link="ranking">${t("viewRanking")}</button>
        </div>
        ${masterRow(top)}
      </section>

      <section class="card">
        <div class="card-head">
          <p class="card-title">${t("strategyList")}</p>
          <span class="subtle">${visibleStrategies.length} ${t("liveTracking")}</span>
        </div>
        <div class="stack">${visibleStrategies.map(strategyRow).join("") || `<p class="empty">当前分类暂无新策略，系统仍在轻量看盘。</p>`}</div>
      </section>

      ${renderTrustPanel()}

      <section class="card">
        <div class="card-head">
          <p class="card-title">${t("riskNotice")}</p>
          <span class="badge amber">${t("mustRead")}</span>
        </div>
        <p class="copy">${t("riskCopy")}</p>
      </section>
    </div>
  `;
}

function renderMarket() {
  const market = currentMarket();
  const relatedStrategies = strategies.filter((strategy) => strategy.symbol === market.symbol || market.symbol === "BTC/USDT");
  return `
    <div class="stack">
      <div class="chip-row">
        ${markets.map((item) => `<button class="chip ${state.selectedMarket === item.symbol ? "active" : ""}" type="button" data-market="${item.symbol}">${item.symbol.replace("/USDT", "")}</button>`).join("")}
      </div>
      <section class="card flush">
        <div class="chart">
          <div class="chart-price">
            <b>${market.symbol}</b>
            <span class="${market.change.startsWith("-") ? "red" : "green"}">${market.price} ${market.change}</span>
          </div>
          <svg viewBox="0 0 390 184" preserveAspectRatio="none" aria-hidden="true">
            <polyline points="0,136 30,122 58,128 92,105 122,112 158,82 190,92 226,63 252,70 286,48 322,58 390,36" fill="none" stroke="#43e28a" stroke-width="3"/>
            <polyline points="0,158 50,143 94,148 132,128 178,134 224,112 274,98 340,84 390,76" fill="none" stroke="#f2be58" stroke-width="1.6" opacity=".78"/>
          </svg>
        </div>
        <div class="timeframes">
          ${["1m", "5m", "15m", "1h", "4h", "1d"].map((timeframe) => `<button class="timeframe ${state.selectedTimeframe === timeframe ? "active" : ""}" type="button" data-timeframe="${timeframe}">${timeframe}</button>`).join("")}
        </div>
      </section>

      <section class="card">
        <div class="card-head">
          <p class="card-title">大师观点分布</p>
          <span class="subtle">${market.tag}</span>
        </div>
        <div class="consensus">
          <div class="vote"><b class="green">${market.long}</b><span>看多</span></div>
          <div class="vote"><b class="red">${market.short}</b><span>看空</span></div>
          <div class="vote"><b class="amber">${market.wait}</b><span>观望</span></div>
        </div>
      </section>

      <section class="card">
        <div class="card-head">
          <p class="card-title">当前适配大师</p>
          <span class="subtle">按行情阶段排序</span>
        </div>
        <div class="stack">${masters.slice(0, 4).map((master, index) => masterRow(master, index + 1)).join("")}</div>
      </section>

      <section class="card">
        <div class="card-head">
          <p class="card-title">策略列表</p>
          <span class="subtle">${market.symbol} · ${state.selectedTimeframe}</span>
        </div>
        <div class="stack">${relatedStrategies.map(strategyRow).join("")}</div>
      </section>
    </div>
  `;
}

function renderStrategy() {
  const strategy = strategies.find((item) => item.id === state.selectedStrategyId) || strategies[0];
  const master = getMaster(strategy.masterId);
  return `
    <div class="stack">
      <section class="card">
        <div class="strategy-hero">
          <div>
            <div class="master-row" style="border:0;padding:0;background:transparent">
              <span class="avatar ${master.color === "green" ? "green-bg" : ""}">${master.short}</span>
              <span class="row-main">
                <b>${master.name}</b>
                <span>${strategy.symbol} · ${strategy.timeframe}周期 · ${master.fit}</span>
              </span>
            </div>
            <div class="direction ${strategy.direction === "做空" ? "red" : strategy.direction === "观望" ? "amber" : "green"}">${strategy.direction}</div>
            <span class="subtle">风险等级：${strategy.risk} · 策略状态：${strategy.status}</span>
          </div>
          <div class="confidence confidence-ring"><b>${strategy.confidence}</b></div>
        </div>
      </section>

      <section class="card">
        <div class="levels">
          <div class="level"><span>入场区间</span><b>${strategy.entry}</b></div>
          <div class="level"><span>止盈</span><b>${strategy.takeProfit}</b></div>
          <div class="level"><span>止损</span><b>${strategy.stopLoss}</b></div>
        </div>
      </section>

      ${renderExecutionPanel(strategy)}

      <section class="card">
        <div class="action-row fixed">
          <button class="primary-action" type="button" data-follow="${strategy.id}">关注该策略</button>
          <button class="secondary-action" type="button" data-alert>到价提醒</button>
        </div>
      </section>

      <section class="card">
        <div class="card-head"><p class="card-title">策略理由</p><span class="badge">AI分析</span></div>
        <p class="copy">${strategy.reason}</p>
      </section>

      <section class="card">
        <div class="card-head"><p class="card-title">失效条件</p><span class="badge amber">风控</span></div>
        <p class="copy">${strategy.invalidation}</p>
      </section>

      <section class="card">
        <div class="card-head"><p class="card-title">策略生命周期</p><span class="subtle">自动追踪</span></div>
        <div class="timeline">
          <div class="timeline-item"><span>12:10</span><b>策略发布</b><span class="green">有效</span></div>
          <div class="timeline-item"><span>12:18</span><b>入场触发</b><span>${strategy.price}</span></div>
          <div class="timeline-item"><span>等待</span><b>止盈/止损</b><span class="amber">${strategy.status}</span></div>
        </div>
      </section>
    </div>
  `;
}

function renderRanking() {
  return `
    <div class="stack">
      <div class="filters">
        ${["24小时", "7天", "30天", "短线", "日内", "波段"].map((filter) => `<button class="filter-button ${state.rankFilter === filter ? "active" : ""}" type="button" data-filter="${filter}">${filter}</button>`).join("")}
      </div>
      <section class="card">
        <div class="card-head">
          <p class="card-title">当前行情榜</p>
          <span class="subtle">趋势回踩适配</span>
        </div>
        <div class="stack">${masters.map((master, index) => `
          <div class="rank-row">
            <span class="avatar">${index + 1}</span>
            <span class="row-main">
              <b>${master.displayName || master.name}</b>
              <span>逻辑胜率 ${master.performance?.logicWinRate ?? master.win}% · 样本 ${master.performance?.completedStrategies ?? 0}/${master.performance?.totalStrategies ?? 0} · 盈亏比 ${master.payoff}</span>
              <span class="progress"><i style="width:${master.performance?.logicWinRate ?? master.win}%"></i></span>
            </span>
            <span class="score green">${master.score}</span>
          </div>
        `).join("")}</div>
      </section>
    </div>
  `;
}

function renderHistory() {
  return `
    <div class="stack">
      <section class="card">
        <div class="card-head">
          <p class="card-title">历史战绩</p>
          <span class="subtle">成功与失败都记录</span>
        </div>
        <div class="stack">
          ${history.map((item) => `
            <div class="history-row">
              <span class="avatar">${item.timeframe}</span>
              <span class="row-main">
                <b>${item.symbol} ${item.side} · ${item.outcome}</b>
                <span>${item.master} · ${item.tag} · 用时 ${item.time}</span>
              </span>
              <span class="score ${item.pnl.startsWith("-") ? "red" : item.pnl === "0.0%" ? "amber" : "green"}">${item.pnl}</span>
            </div>
          `).join("")}
        </div>
      </section>
    </div>
  `;
}

function renderPreferences() {
  return `
    <div class="stack">
      <section class="card">
        <div class="card-head"><p class="card-title">交易周期偏好</p><span class="subtle">影响首页推荐</span></div>
        <div class="preference-grid">
          ${[
            ["短线", "1m、5m、15m，更高频，也更需要纪律。"],
            ["日内", "15m、30m、1h，平衡机会和噪音。"],
            ["波段", "4h、1d，信号更少，适合低频跟踪。"],
          ].map(([name, copy]) => `<button class="pref-option ${state.cyclePreference === name ? "active" : ""}" type="button" data-pref="cycle:${name}"><b>${name}</b><span>${copy}</span></button>`).join("")}
        </div>
      </section>
      <section class="card">
        <div class="card-head"><p class="card-title">风险偏好</p><span class="subtle">影响策略强度</span></div>
        <div class="filters">
          ${["保守", "平衡", "激进"].map((risk) => `<button class="filter-button ${state.riskPreference === risk ? "active" : ""}" type="button" data-pref="risk:${risk}">${risk}</button>`).join("")}
        </div>
      </section>
      <section class="card">
        <div class="card-head"><p class="card-title">关注大师</p><button class="chip active" type="button" data-view-link="membership">升级</button></div>
        <div class="stack">${masters.slice(0, 3).map((master) => masterRow(master)).join("")}</div>
      </section>
    </div>
  `;
}

function renderMembership() {
  return `
    <div class="stack">
      <section class="card">
        <div class="card-head"><p class="card-title">会员方案</p><span class="subtle">静态原型</span></div>
        <div class="plan-grid">
          ${[
            ["免费版", "基础行情、部分大师观点、延迟策略。", "¥0"],
            ["Pro版", "实时策略、完整大师观点、历史战绩、提醒。", "¥99/月"],
            ["VIP版", "事件型大师、深度回测、多币种监控。", "¥299/月"],
          ].map(([name, copy, price]) => `<button class="plan ${state.selectedPlan === name ? "featured" : ""}" type="button" data-plan="${name}"><b>${name}</b><span>${copy}</span><div class="price">${price}</div></button>`).join("")}
        </div>
      </section>
    </div>
  `;
}

function renderRules() {
  const master = getMaster(state.selectedMasterId);
  const rules = getAlgorithm(master.id);
  return `
    <div class="stack">
      <div class="chip-row">
        ${masters.map((item) => `<button class="chip ${state.selectedMasterId === item.id ? "active" : ""}" type="button" data-master="${item.id}">${masterName(item)}</button>`).join("")}
      </div>

      <section class="signal-hero rules-hero">
        <div class="hero-copy">
          <div class="hero-kicker">MASTER ALGORITHM</div>
          <h2>${master.displayName || masterName(master)}</h2>
          <p>${master.logicProfile || master.note}。该顾问会先用规则扫描行情，只有命中自己的交易逻辑后，才调用 AI 生成买卖点、执行策略和解释。</p>
        </div>
        <div class="radar-card">
          <strong>${master.score}</strong>
          <small>综合评分 · 逻辑胜率 ${master.performance?.logicWinRate ?? master.win}%</small>
        </div>
        <div class="source-row">
          ${rules.sources.map((source) => `<span class="source-chip">${source}</span>`).join("")}
        </div>
      </section>

      <section class="card">
        <div class="card-head">
          <p class="card-title">${t("callRhythm")}</p>
          <span class="badge">扫描规则</span>
        </div>
        <div class="rule-summary">
          <div><span>${t("suitableMarket")}</span><b>${rules.regime}</b></div>
          <div><span>${t("scanFrequency")}</span><b>${rules.scan}</b></div>
        </div>
      </section>

      <section class="card">
        <div class="card-head">
          <p class="card-title">${t("coreIndicators")}</p>
          <span class="subtle">用于规则打分</span>
        </div>
        <div class="source-row">
          ${rules.indicators.map((item) => `<span class="source-chip muted">${item}</span>`).join("")}
        </div>
      </section>

      ${renderRuleList(t("entryRules"), rules.entry)}
      ${renderRuleList(t("stopRules"), rules.stop, "red")}
      ${renderRuleList(t("takeProfitRules"), rules.takeProfit)}
      ${renderRuleList(t("waitRules"), rules.wait, "amber")}

      <section class="trust-panel">
        <div>
          <b>规则先行</b>
          <span>所有价格位由规则和行情数据计算，AI 负责解释，不随口编点位。</span>
        </div>
        <div>
          <b>结果追踪</b>
          <span>策略发布后锁定快照，自动追踪触发、止盈、止损和失效。</span>
        </div>
      </section>
    </div>
  `;
}

function render() {
  const renderers = {
    home: renderHome,
    market: renderMarket,
    strategy: renderStrategy,
    ranking: renderRanking,
    history: renderHistory,
    preferences: renderPreferences,
    membership: renderMembership,
    rules: renderRules,
  };

  document.querySelector(".eyebrow").textContent = t("brand");
  currentLanguage.textContent = currentLanguageLabel();
  title.textContent = t(titles[state.view]);
  app.innerHTML = renderers[state.view]();
  app.insertAdjacentHTML("beforeend", `<p class="risk-copy">${t("riskNotice")}：${t("riskCopy")} <a href="/legal/risk.html">风险披露</a> · <a href="/legal/privacy.html">隐私政策</a> · <a href="/legal/terms.html">服务条款</a></p>`);
  app.insertAdjacentHTML("beforeend", renderOverlay());
  if (state.toast) {
    app.insertAdjacentHTML("beforeend", `<div class="toast" role="status">${state.toast}</div>`);
  }

  navItems.forEach((item) => {
    const activeTarget = state.view === "strategy" ? "market" : state.view;
    item.classList.toggle("active", item.dataset.target === activeTarget);
});

  document.querySelector('[data-target="home"] b').textContent = t("home");
  document.querySelector('[data-target="market"] b').textContent = t("market");
  document.querySelector('[data-target="ranking"] b').textContent = t("ranking");
  document.querySelector('[data-target="history"] b').textContent = t("history");
  document.querySelector('[data-target="preferences"] b').textContent = t("preferences");
}

function navigateTo(view) {
  state.view = view;
  render();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

document.addEventListener("click", (event) => {
  const languageButton = event.target.closest("[data-lang]");
  if (languageButton) {
    setLanguage(languageButton.dataset.lang);
    return;
  }

  const dismiss = event.target.closest("[data-dismiss]");
  if (dismiss) {
    state.overlay = null;
    render();
    return;
  }

  const alert = event.target.closest("[data-alert]");
  if (alert) {
    state.overlay = "alerts";
    render();
    return;
  }

  const strategyButton = event.target.closest("[data-strategy]");
  if (strategyButton) {
    state.selectedStrategyId = strategyButton.dataset.strategy;
    navigateTo("strategy");
    return;
  }

  const masterButton = event.target.closest("[data-master]");
  if (masterButton) {
    state.selectedMasterId = masterButton.dataset.master;
    navigateTo("rules");
    return;
  }

  const viewLink = event.target.closest("[data-view-link]");
  if (viewLink) {
    state.overlay = null;
    navigateTo(viewLink.dataset.viewLink);
    return;
  }

  const navButton = event.target.closest(".nav-item");
  if (navButton) {
    navigateTo(navButton.dataset.target);
    return;
  }

  const filter = event.target.closest("[data-filter]");
  if (filter) {
    state.rankFilter = filter.dataset.filter;
    render();
    return;
  }

  const homeFilter = event.target.closest("[data-home-filter]");
  if (homeFilter) {
    state.homeFilter = homeFilter.dataset.homeFilter;
    render();
    return;
  }

  const marketButton = event.target.closest("[data-market]");
  if (marketButton) {
    state.selectedMarket = marketButton.dataset.market;
    render();
    return;
  }

  const timeframeButton = event.target.closest("[data-timeframe]");
  if (timeframeButton) {
    state.selectedTimeframe = timeframeButton.dataset.timeframe;
    render();
    return;
  }

  const preferenceButton = event.target.closest("[data-pref]");
  if (preferenceButton) {
    const [type, value] = preferenceButton.dataset.pref.split(":");
    if (type === "cycle") state.cyclePreference = value;
    if (type === "risk") state.riskPreference = value;
    showToast("偏好已更新");
    return;
  }

  const planButton = event.target.closest("[data-plan]");
  if (planButton) {
    state.selectedPlan = planButton.dataset.plan;
    showToast(`已选择 ${state.selectedPlan}`);
    return;
  }

  const followButton = event.target.closest("[data-follow]");
  if (followButton) {
    showToast("已关注策略，触发关键价位会提醒");
  }
});

menuButton.addEventListener("click", () => {
  state.overlay = "menu";
  render();
});

alertButton.addEventListener("click", () => {
  state.overlay = "alerts";
  render();
});

languageTrigger.addEventListener("click", () => {
  state.overlay = "language";
  render();
});

render();
loadBackendData();

if ("serviceWorker" in navigator && location.protocol !== "file:") {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/service-worker.js").catch(() => {});
  });
}
