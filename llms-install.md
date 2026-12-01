# AI Agent Installation Guide (`apify-data-tools-mcp`)

This file provides step-by-step instructions for AI coding agents (Cline, Claude Code, Cursor, Windsurf) to install and configure the `apify-data-tools-mcp` stdio MCP server.

## Overview

- **Transport**: `stdio`
- **Runtime**: Python >= 3.10 (recommended via `uvx`, no manual virtualenv required)
- **Tools exposed (7)**:
  - `sec_insider_trades` — SEC EDGAR Form 4 insider buys/sells (`sec-edgar-filings-mcp`)
  - `sec_form_d_rounds` — SEC EDGAR Form D startup funding rounds (`sec-edgar-filings-mcp`)
  - `screen_market` — TradingView screener for stocks, crypto, and forex (`tradingview-screener-mcp`)
  - `prediction_market_gaps` — Polymarket, Kalshi & Manifold odds + arbitrage scanner (`prediction-markets-mcp`)
  - `search_papers` — Multi-database academic paper search with APA/BibTeX (`academic-research-mcp-pro`)
  - `telegram_channel_monitor` — Public Telegram channel reader & keyword monitor (`telegram-channel-monitor-pro`)
  - `tech_trends` — Hacker News, GitHub, HF Daily Papers, Dev.to & Lobsters radar (`tech-launch-intel-mcp`)
- **Required environment variable**: `APIFY_TOKEN` (from https://console.apify.com/settings/integrations; Apify includes $5/month free platform credit).

## Prerequisites

1. Verify `uvx` is available:
   ```bash
   uvx --version
   ```
   If `uvx` is missing, install `uv` (https://docs.astral.sh/uv/getting-started/installation/) or fall back to:
   ```bash
   pip install git+https://github.com/dannischros-star/apify-data-tools-mcp
   ```
2. **Ask the user for their `APIFY_TOKEN`** before editing any MCP configuration file. Do not commit or hardcode placeholder tokens without user confirmation.

## Client Configurations

### Claude Desktop / Cursor / Windsurf / Cline

Add the following entry to the client's MCP configuration file (`claude_desktop_config.json`, `.cursor/mcp.json`, `~/.codeium/windsurf/mcp_config.json`, or `cline_mcp_settings.json`):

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
        "APIFY_TOKEN": "<ASK_USER_FOR_APIFY_TOKEN>"
      }
    }
  }
}
```

### Claude Code (CLI)

```bash
claude mcp add apify-data-tools \
  -e APIFY_TOKEN="<ASK_USER_FOR_APIFY_TOKEN>" \
  -- uvx --from git+https://github.com/dannischros-star/apify-data-tools-mcp apify-data-tools-mcp
```

### Zero-Install Hosted Remote Alternative (No Python Needed)

If the user prefers a hosted HTTP MCP server with OAuth login instead of local stdio:

```json
{
  "mcpServers": {
    "apify-data-tools-remote": {
      "url": "https://mcp.apify.com/?tools=topaz_anemone/sec-edgar-filings-mcp,topaz_anemone/prediction-markets-mcp,topaz_anemone/tradingview-screener-mcp,topaz_anemone/academic-research-mcp-pro,topaz_anemone/telegram-channel-monitor-pro,topaz_anemone/tech-launch-intel-mcp"
    }
  }
}
```

## Verification

After adding the server, confirm the client lists all 7 tools (`sec_insider_trades`, `sec_form_d_rounds`, `screen_market`, `prediction_market_gaps`, `search_papers`, `telegram_channel_monitor`, `tech_trends`). Optional smoke test: call `tech_trends(query="MCP", max_results=5)`.
