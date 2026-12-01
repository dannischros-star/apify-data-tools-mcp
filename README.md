# apify-data-tools-mcp

[![dannischros-star/apify-data-tools-mcp MCP server](https://glama.ai/mcp/servers/dannischros-star/apify-data-tools-mcp/badges/score.svg)](https://glama.ai/mcp/servers/dannischros-star/apify-data-tools-mcp)

> Listed on the [Official MCP Registry](https://registry.modelcontextprotocol.io) as `io.github.dannischros-star/apify-data-tools-mcp` and on [Glama](https://glama.ai/mcp/servers/dannischros-star/apify-data-tools-mcp).

Lightweight open-source Python MCP stdio server wrapping six pay-per-result public-API data Actors on [Apify](https://apify.com/topaz_anemone):

- **SEC EDGAR** Form 4 insider buys/sells (with dollar values & Rule 10b5-1 flags) and Form D startup funding rounds
- **TradingView** stock, crypto & forex screener (16 markets, 15 presets, `1m`–`1M` timeframes, RSI/MACD/SMA/ADX)
- **Prediction Markets** live odds across Polymarket, Kalshi & Manifold plus a conservative fee-aware arbitrage scanner
- **Academic Papers** deduplicated search across OpenAlex, arXiv, PubMed, Crossref & Europe PMC with APA/BibTeX & open PDFs
- **Telegram Monitor** public channel scraper & incremental keyword monitor (no phone number or login)
- **AI & Dev Trend Radar** balanced breakout signals from Hacker News, GitHub, Hugging Face Daily Papers, Dev.to & Lobsters

All six underlying v1.1 Actors are open source in [`dannischros-star/apify-mcp-actors`](https://github.com/dannischros-star/apify-mcp-actors) (along with importable n8n workflow templates), run at 256 MB with limited permissions, and use only public APIs.

---

## Quickstart

### Option 1: Local stdio via `uvx` (Claude Desktop, Cursor, Windsurf, Cline)

Get a free Apify API token at [console.apify.com/settings/integrations](https://console.apify.com/settings/integrations) (Apify includes $5/month of free usage), then add to your MCP client config:

```json
{
  "mcpServers": {
    "apify-data-tools": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/dannischros-star/apify-data-tools-mcp",
        "apify-data-tools-mcp"
      ],
      "env": {
        "APIFY_TOKEN": "apify_api_your_token_here"
      }
    }
  }
}
```

**Claude Code:**

```bash
claude mcp add apify-data-tools \
  -e APIFY_TOKEN="apify_api_your_token_here" \
  -- uvx --from git+https://github.com/dannischros-star/apify-data-tools-mcp apify-data-tools-mcp
```

**Docker:**

```bash
docker build -t apify-data-tools-mcp .
docker run -i --rm -e APIFY_TOKEN="apify_api_your_token_here" apify-data-tools-mcp
```

### Option 2: Hosted Remote MCP (Zero Local Install)

Prefer not to run anything locally? Every Actor is also served over Apify's hosted Streamable HTTP MCP endpoint with OAuth login (or `Authorization: Bearer <APIFY_TOKEN>`):

```json
{
  "mcpServers": {
    "apify-data-tools-remote": {
      "url": "https://mcp.apify.com/?tools=topaz_anemone/sec-edgar-filings-mcp,topaz_anemone/prediction-markets-mcp,topaz_anemone/tradingview-screener-mcp,topaz_anemone/academic-research-mcp-pro,topaz_anemone/telegram-channel-monitor-pro,topaz_anemone/tech-launch-intel-mcp"
    }
  }
}
```

---

## Tools Reference

| MCP Tool | Underlying Apify Actor (v1.1) | Purpose & Key Parameters |
|---|---|---|
| `sec_insider_trades` | [`topaz_anemone/sec-edgar-filings-mcp`](https://apify.com/topaz_anemone/sec-edgar-filings-mcp) | Form 4 insider buys/sells (`mode="insider_trades"`). Empty `ticker_or_cik` scans market-wide; filter by `transaction_codes` (`P`, `S`, ...), `min_transaction_value_usd`, `lookback_days`, `max_results`. |
| `sec_form_d_rounds` | [`topaz_anemone/sec-edgar-filings-mcp`](https://apify.com/topaz_anemone/sec-edgar-filings-mcp) | Form D startup funding rounds (`mode="form_d_funding"`). Excludes pooled funds & real-estate syndications by default; filter by `query`, `min_offering_usd`, `industry_groups`, `lookback_days`. |
| `screen_market` | [`topaz_anemone/tradingview-screener-mcp`](https://apify.com/topaz_anemone/tradingview-screener-mcp) | Screen 16 stock/crypto/forex markets with 15 presets (`top_gainers`, `unusual_volume`, `oversold_rsi`, `golden_cross_trend`, ...), `timeframe` (`1m`–`1M`), RSI/P/E/market-cap filters, or direct `symbols` lookup. |
| `prediction_market_gaps` | [`topaz_anemone/prediction-markets-mcp`](https://apify.com/topaz_anemone/prediction-markets-mcp) | Live Polymarket, Kalshi & Manifold odds. Defaults to `output_mode="discrepancies"` (fee-aware cross-platform arbitrage & probability gaps); switch to `"quotes"` for individual markets. |
| `search_papers` | [`topaz_anemone/academic-research-mcp-pro`](https://apify.com/topaz_anemone/academic-research-mcp-pro) | Parallel deduplicated search across OpenAlex, arXiv, PubMed, Crossref & Europe PMC (or exact `doi` lookup) with citation counts, open-access PDFs, APA & BibTeX. |
| `telegram_channel_monitor` | [`topaz_anemone/telegram-channel-monitor-pro`](https://apify.com/topaz_anemone/telegram-channel-monitor-pro) | Public Telegram channels without login (`channels=["durov", "@telegram"]`). Whole-word `include_keywords` / `exclude_keywords` / `regex_pattern` filtering before charging; optional `incremental_mode` cursors. |
| `tech_trends` | [`topaz_anemone/tech-launch-intel-mcp`](https://apify.com/topaz_anemone/tech-launch-intel-mcp) | Balanced feed over Hacker News, GitHub, Hugging Face Daily Papers, Dev.to & Lobsters with per-source normalized scoring, velocity sorting (`sort_by="velocity"`), and cross-source link merging. |

---

## Pricing Transparency

This wrapper itself is **free and MIT-licensed**. Each tool call runs the corresponding Actor on your own Apify account via `POST https://api.apify.com/v2/acts/topaz_anemone~<actor>/run-sync-get-dataset-items` using Apify's pay-per-event pricing (no subscriptions; filtered-out items are not charged):

| Actor | Primary Event | Price per 1,000 Records | Start Event |
|---|---|---|---|
| `sec-edgar-filings-mcp` | `sec-record` | $4.99 ($0.00499 / record) | $0.00005 |
| `tradingview-screener-mcp` | `screened-symbol` | $4.99 ($0.00499 / symbol) | $0.00005 |
| `academic-research-mcp-pro` | `research-paper` | $4.99 ($0.00499 / paper) | — |
| `prediction-markets-mcp` | `market-quote` | $1.99 ($0.00199 / row) | — |
| `tech-launch-intel-mcp` | `tech-signal` | $1.99 ($0.00199 / signal) | — |
| `telegram-channel-monitor-pro` | `channel-message` | $0.99 ($0.00099 / post) | $0.00005 |

Apify's free tier includes **$5/month** of platform credits — enough for hundreds to thousands of agent queries per month.

---

## Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `APIFY_TOKEN` | Yes | — | Your Apify API token (sent as `Authorization: Bearer <token>`). |
| `APIFY_TIMEOUT_SEC` | No | `120` | Synchronous HTTP timeout in seconds (clamped to `5`–`300`). |

---

## Development & Testing

```bash
python -m venv .venv
# Activate your venv, then:
pip install -e . pytest
pytest -v
```

Related repository: [`dannischros-star/apify-mcp-actors`](https://github.com/dannischros-star/apify-mcp-actors) (source code for all six Actors + n8n templates).

## License

MIT — see [LICENSE](LICENSE).
