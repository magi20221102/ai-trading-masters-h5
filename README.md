# AI虚拟交易大师 H5

一个可静态部署的移动端 H5，用于展示 AI 虚拟交易大师、策略信号、算法规则、历史战绩和多语言体验。

## 本地运行

```bash
npm run dev
```

访问 `http://localhost:4173`。

## 后端运行

```bash
ATM_HOST=127.0.0.1 ATM_PORT=8787 ATM_DB_PATH=backend.sqlite3 python3 -m backend.app
```

前端连接后端：

```text
http://localhost:4173?api=http://127.0.0.1:8787
```

或部署后在页面 URL 增加 `?api=https://your-api.example.com`。

后台管理：

```text
http://localhost:4173/admin.html?api=http://127.0.0.1:8787
```

后台包含总览、策略管理、行情配置、大师管理和历史战绩。

## 验证与构建

```bash
npm run test
npm run test:backend
npm run check:backend
npm run build
npm run check:dist
```

完整发布检查：

```bash
npm run release
```

构建产物位于 `dist/`，可部署到 Vercel、Netlify、Cloudflare Pages、Nginx 或任意静态托管服务。

## 上线前必须替换

- `robots.txt` 和 `sitemap.xml` 里的 `https://example.com`
- 真实公司名、隐私政策、用户协议和风险披露页面
- 若接入真实行情/API，需要补充后端签名、限流、日志、错误监控和合规审核

## 风险声明

本产品定位为行情分析与策略研究工具，不构成投资建议，不承诺收益，不托管资金，不自动下单。
