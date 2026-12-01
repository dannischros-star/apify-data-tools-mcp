"""FastMCP stdio server wrapping six public-API pay-per-result Apify data Actors."""

from __future__ import annotations

import json
import os
from typing import Any, Literal

import httpx

try:
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:  # pragma: no cover - mcp 1.x fallback
    from mcp.server.fastmcp import FastMCP

APIFY_API_BASE = "https://api.apify.com/v2"
APIFY_ACTOR_OWNER = "topaz_anemone"
DEFAULT_TIMEOUT_SEC = 120.0

MarketName = Literal[
    "america", "crypto", "forex", "china", "hongkong", "japan", "uk", "germany",
    "india", "canada", "australia", "korea", "taiwan", "brazil", "france", "singapore",
]
ScreenPreset = Literal[
    "top_gainers", "top_losers", "unusual_volume", "oversold_rsi", "overbought_rsi",
    "new_52w_high", "new_52w_low", "golden_cross_trend", "macd_bullish",
    "strong_buy_momentum", "value_large_cap", "high_dividend", "earnings_this_week",
    "premarket_gainers", "custom",
]
ScreenTimeframe = Literal["1D", "4h", "1h", "15m", "5m", "1m", "1W", "1M"]
ScreenSortBy = Literal[
    "change", "volume", "relative_volume_10d_calc", "market_cap_basic", "RSI",
    "Recommend.All", "price_earnings_ttm", "dividend_yield_recent",
    "Perf.1M", "Perf.YTD", "Volatility.D",
]
PredictionPlatform = Literal["polymarket", "kalshi", "manifold"]
PaperSource = Literal["openalex", "arxiv", "pubmed", "crossref", "europepmc"]
TrendSource = Literal["hackernews", "github", "huggingface_papers", "devto", "lobsters"]

mcp = FastMCP("apify-data-tools")


def _json_dumps(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def _actor_url(actor: str) -> str:
    return f"{APIFY_API_BASE}/acts/{APIFY_ACTOR_OWNER}~{actor}/run-sync-get-dataset-items"


def _timeout_sec() -> float:
    raw = os.environ.get("APIFY_TIMEOUT_SEC", "").strip()
    try:
        return max(5.0, min(300.0, float(raw))) if raw else DEFAULT_TIMEOUT_SEC
    except ValueError:
        return DEFAULT_TIMEOUT_SEC


def _drop_none(payload: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in payload.items() if v is not None}


async def run_actor(actor: str, payload: dict[str, Any]) -> str:
    """Execute a topaz_anemone Apify Actor synchronously and return dataset items as JSON."""
    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        return _json_dumps({
            "error": "APIFY_TOKEN environment variable is not set.",
            "hint": "Get an Apify token at https://console.apify.com/settings/integrations and set APIFY_TOKEN.",
        })

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json", "Accept": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(_timeout_sec(), connect=15.0)) as client:
            resp = await client.post(_actor_url(actor), json=payload, headers=headers)
    except httpx.TimeoutException:
        return _json_dumps({
            "error": "Apify Actor run timed out before returning dataset items.",
            "actor": f"{APIFY_ACTOR_OWNER}/{actor}",
            "hint": "Reduce max_results / lookback_days or raise APIFY_TIMEOUT_SEC (up to 300).",
        })
    except httpx.HTTPError as exc:
        return _json_dumps({
            "error": f"Network error calling Apify API: {type(exc).__name__}",
            "actor": f"{APIFY_ACTOR_OWNER}/{actor}",
            "detail": str(exc).replace(token, "[REDACTED]")[:400],
        })

    if not resp.is_success:
        status_messages = {
            401: "Invalid or unauthorized APIFY_TOKEN.",
            403: "Invalid or unauthorized APIFY_TOKEN.",
            402: "Apify usage limit reached or insufficient account balance.",
            408: "Apify synchronous run timed out (HTTP 408).",
        }
        return _json_dumps({
            "error": status_messages.get(resp.status_code, f"Apify API returned HTTP {resp.status_code}."),
            "statusCode": resp.status_code,
            "actor": f"{APIFY_ACTOR_OWNER}/{actor}",
            "detail": (resp.text or "").replace(token, "[REDACTED]").strip()[:500],
        })

    try:
        return _json_dumps(resp.json())
    except ValueError:
        return _json_dumps({
            "error": "Apify API returned a non-JSON response.",
            "actor": f"{APIFY_ACTOR_OWNER}/{actor}",
            "detail": (resp.text or "")[:400],
        })


@mcp.tool()
async def sec_insider_trades(
    ticker_or_cik: str = "",
    lookback_days: int = 7,
    start_date: str | None = None,
    end_date: str | None = None,
    transaction_codes: list[str] | None = None,
    min_transaction_value_usd: float = 0.0,
    include_derivative: bool = False,
    max_filings_to_scan: int = 150,
    max_results: int = 20,
    contact_email: str | None = None,
) -> str:
    """Fetch SEC EDGAR Form 4 insider buys/sells with dollar values and Rule 10b5-1 flags.

    Leave ticker_or_cik empty for a market-wide scan, or pass a ticker/CIK (e.g. 'NVDA', '0000320193').
    Codes: P=open-market buy, S=sale, A=grant, M=option exercise, F=tax withholding, G=gift.
    """
    return await run_actor("sec-edgar-filings-mcp", _drop_none({
        "mode": "insider_trades", "tickerOrCik": ticker_or_cik.strip(), "lookbackDays": lookback_days,
        "startDate": start_date, "endDate": end_date,
        "transactionCodes": transaction_codes if transaction_codes is not None else ["P", "S"],
        "minTransactionValueUsd": min_transaction_value_usd, "includeDerivative": include_derivative,
        "maxFilingsToScan": max_filings_to_scan, "maxResults": max_results, "contactEmail": contact_email,
    }))


@mcp.tool()
async def sec_form_d_rounds(
    query: str = "",
    lookback_days: int = 30,
    start_date: str | None = None,
    end_date: str | None = None,
    exclude_pooled_funds: bool = True,
    min_offering_usd: float = 0.0,
    industry_groups: list[str] | None = None,
    exclude_industry_groups: list[str] | None = None,
    parse_form_d_xml: bool = True,
    max_results: int = 10,
    contact_email: str | None = None,
) -> str:
    """Fetch SEC EDGAR Form D startup funding rounds with offering amounts, industry and executives.

    Leave query empty for all recent operating-company rounds (pooled funds and real-estate vehicles are
    excluded by default), or filter by keyword such as 'AI', 'robotics', or 'GLP-1'.
    """
    return await run_actor("sec-edgar-filings-mcp", _drop_none({
        "mode": "form_d_funding", "query": query.strip(), "lookbackDays": lookback_days,
        "startDate": start_date, "endDate": end_date, "excludePooledFunds": exclude_pooled_funds,
        "minOfferingUsd": min_offering_usd, "industryGroups": industry_groups,
        "excludeIndustryGroups": exclude_industry_groups, "parseFormDXml": parse_form_d_xml,
        "maxResults": max_results, "contactEmail": contact_email,
    }))


@mcp.tool()
async def screen_market(
    market: MarketName = "america",
    preset: ScreenPreset = "top_gainers",
    timeframe: ScreenTimeframe = "1D",
    symbols: list[str] | None = None,
    max_results: int = 15,
    exchange: str | None = None,
    sector: str | None = None,
    min_market_cap_usd: float | None = None,
    min_volume: float | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    min_rsi: float | None = None,
    max_rsi: float | None = None,
    max_pe_ratio: float | None = None,
    sort_by: ScreenSortBy | None = None,
    sort_order: Literal["desc", "asc"] = "desc",
) -> str:
    """Screen 16 stock, crypto & forex markets via TradingView with 15 presets and technicals.

    Pass symbols (e.g. ['AAPL', 'NVDA'] or ['BINANCE:BTCUSDT']) to look up specific instruments directly.
    """
    return await run_actor("tradingview-screener-mcp", _drop_none({
        "market": market, "preset": preset, "timeframe": timeframe, "symbols": symbols,
        "maxResults": max_results, "exchange": exchange, "sector": sector,
        "minMarketCapUsd": min_market_cap_usd, "minVolume": min_volume,
        "minPrice": min_price, "maxPrice": max_price, "minRsi": min_rsi, "maxRsi": max_rsi,
        "maxPeRatio": max_pe_ratio, "sortBy": sort_by, "sortOrder": sort_order,
    }))


@mcp.tool()
async def prediction_market_gaps(
    query: str = "",
    output_mode: Literal["discrepancies", "quotes"] = "discrepancies",
    platforms: list[PredictionPlatform] | None = None,
    max_results: int = 30,
    sort_by: Literal["volume_24h", "volume_total", "liquidity", "closing_soon"] = "volume_24h",
    min_volume_usd: float = 0.0,
    min_liquidity_usd: float = 0.0,
    exclude_parlays: bool = True,
    match_across_platforms: bool = True,
    min_match_score: float = 0.6,
    min_probability_gap: float = 0.02,
    scan_topics: list[str] | None = None,
) -> str:
    """Compare live Polymarket, Kalshi & Manifold odds and scan for cross-platform arbitrage gaps.

    Defaults to output_mode='discrepancies' (matched event pairs ranked by fee-aware arbitrage edge).
    Switch to output_mode='quotes' for individual normalized markets.
    """
    return await run_actor("prediction-markets-mcp", _drop_none({
        "query": query.strip(), "outputMode": output_mode,
        "platforms": platforms if platforms is not None else ["polymarket", "kalshi", "manifold"],
        "maxResults": max_results, "sortBy": sort_by, "minVolumeUsd": min_volume_usd,
        "minLiquidityUsd": min_liquidity_usd, "excludeParlays": exclude_parlays,
        "matchAcrossPlatforms": match_across_platforms, "minMatchScore": min_match_score,
        "minProbabilityGap": min_probability_gap, "scanTopics": scan_topics,
    }))


@mcp.tool()
async def search_papers(
    query: str = "",
    doi: str | None = None,
    sources: list[PaperSource] | None = None,
    max_results: int = 20,
    sort_by: Literal["relevance", "citations", "newest"] = "relevance",
    year_from: int | None = None,
    year_to: int | None = None,
    open_access_only: bool = False,
    min_citations: int = 0,
    include_citations: bool = True,
    compact_llm_mode: bool = False,
    enrich_with_openalex: bool = True,
    time_budget_sec: int = 6,
    contact_email: str | None = None,
) -> str:
    """Search scholarly papers across OpenAlex, arXiv, PubMed, Crossref & Europe PMC in one call.

    Returns deduplicated papers with citation counts, open-access PDFs, and APA/BibTeX citations.
    """
    return await run_actor("academic-research-mcp-pro", _drop_none({
        "query": query.strip(), "doi": doi,
        "sources": sources if sources is not None else ["openalex", "arxiv", "pubmed", "crossref"],
        "maxResults": max_results, "sortBy": sort_by, "yearFrom": year_from, "yearTo": year_to,
        "openAccessOnly": open_access_only, "minCitations": min_citations,
        "includeCitations": include_citations, "compactLlmMode": compact_llm_mode,
        "enrichWithOpenAlex": enrich_with_openalex, "timeBudgetSec": time_budget_sec,
        "contactEmail": contact_email,
    }))


@mcp.tool()
async def telegram_channel_monitor(
    channels: list[str],
    max_messages_per_channel: int = 20,
    incremental_mode: bool = False,
    state_store_name: str = "telegram-monitor-state",
    include_keywords: list[str] | None = None,
    exclude_keywords: list[str] | None = None,
    keyword_match: Literal["word", "substring"] = "word",
    regex_pattern: str | None = None,
    min_views: int = 0,
    since_date: str | None = None,
    since_message_id: int | None = None,
    compact_llm_mode: bool = False,
    channel_concurrency: int = 4,
    max_pages_per_channel: int = 25,
    request_delay_ms: int = 250,
) -> str:
    """Read and keyword-monitor public Telegram channels without a phone number or login.

    Keyword/regex filters run before charging; set incremental_mode=True to persist cursors per channel.
    """
    return await run_actor("telegram-channel-monitor-pro", _drop_none({
        "channels": channels, "maxMessagesPerChannel": max_messages_per_channel,
        "incrementalMode": incremental_mode, "stateStoreName": state_store_name,
        "includeKeywords": include_keywords if include_keywords is not None else [],
        "excludeKeywords": exclude_keywords if exclude_keywords is not None else [],
        "keywordMatch": keyword_match, "regexPattern": regex_pattern, "minViews": min_views,
        "sinceDate": since_date, "sinceMessageId": since_message_id, "compactLlmMode": compact_llm_mode,
        "channelConcurrency": channel_concurrency, "maxPagesPerChannel": max_pages_per_channel,
        "requestDelayMs": request_delay_ms,
    }))


@mcp.tool()
async def tech_trends(
    query: str = "",
    sources: list[TrendSource] | None = None,
    lookback_days: int = 14,
    max_results: int = 30,
    sort_by: Literal["score", "velocity", "newest", "comments"] = "score",
    balance_sources: bool = True,
    merge_cross_source: bool = True,
    min_score: int = 0,
    github_language: str | None = None,
    devto_tag: str | None = None,
) -> str:
    """Track breakout AI & dev signals across Hacker News, GitHub, HF Daily Papers, Dev.to & Lobsters.

    Scores are normalized per source by default; leave query empty for overall trending signals.
    """
    return await run_actor("tech-launch-intel-mcp", _drop_none({
        "query": query.strip(),
        "sources": sources if sources is not None else ["hackernews", "github", "huggingface_papers", "devto", "lobsters"],
        "lookbackDays": lookback_days, "maxResults": max_results, "sortBy": sort_by,
        "balanceSources": balance_sources, "mergeCrossSource": merge_cross_source,
        "minScore": min_score, "githubLanguage": github_language, "devtoTag": devto_tag,
    }))


def main() -> None:
    """Run the MCP server over stdio."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
