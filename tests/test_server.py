"""Offline unit tests for apify-data-tools-mcp."""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from typing import Any

import httpx
import pytest

from apify_data_tools_mcp import server

EXPECTED_TOOLS = {
    "sec_insider_trades",
    "sec_form_d_rounds",
    "screen_market",
    "prediction_market_gaps",
    "search_papers",
    "telegram_channel_monitor",
    "tech_trends",
}


class FakeResponse:
    def __init__(self, status_code: int = 201, json_data: Any = None, text: str = "") -> None:
        self.status_code = status_code
        self._json_data = json_data
        self.text = text if text else (json.dumps(json_data) if json_data is not None else "")

    @property
    def is_success(self) -> bool:
        return 200 <= self.status_code < 300

    def json(self) -> Any:
        if isinstance(self._json_data, Exception):
            raise self._json_data
        return self._json_data


def _patch_httpx(monkeypatch: pytest.MonkeyPatch, response: FakeResponse | Exception) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []

    class FakeAsyncClient:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            self.init_kwargs = kwargs

        async def __aenter__(self) -> FakeAsyncClient:
            return self

        async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
            return None

        async def post(self, url: str, *, json: Any = None, headers: dict[str, str] | None = None) -> FakeResponse:
            calls.append({"url": url, "json": json, "headers": headers or {}, "timeout": self.init_kwargs.get("timeout")})
            if isinstance(response, Exception):
                raise response
            return response

    monkeypatch.setattr(httpx, "AsyncClient", FakeAsyncClient)
    return calls


def test_fastmcp_registers_all_seven_tools() -> None:
    tools = asyncio.run(server.mcp.list_tools())
    names = {t.name for t in tools}
    assert names == EXPECTED_TOOLS
    for tool in tools:
        assert tool.description
        schema = getattr(tool, "input_schema", None) or getattr(tool, "inputSchema")
        assert schema["type"] == "object"


def test_missing_apify_token_returns_clear_json_without_network(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APIFY_TOKEN", raising=False)
    calls = _patch_httpx(monkeypatch, FakeResponse(201, [{"ok": True}]))

    raw = asyncio.run(server.tech_trends(query="MCP"))
    parsed = json.loads(raw)

    assert "APIFY_TOKEN" in parsed["error"]
    assert "hint" in parsed
    assert calls == []


def test_sec_insider_trades_payload_and_auth(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APIFY_TOKEN", "test_token_123")
    calls = _patch_httpx(monkeypatch, FakeResponse(201, [{"ticker": "NVDA", "code": "P", "valueUsd": 500000}]))

    raw = asyncio.run(
        server.sec_insider_trades(
            ticker_or_cik=" NVDA ",
            lookback_days=14,
            transaction_codes=["P"],
            min_transaction_value_usd=100000,
            include_derivative=True,
            max_filings_to_scan=200,
            max_results=15,
            contact_email="dev@example.com",
        )
    )
    assert json.loads(raw) == [{"ticker": "NVDA", "code": "P", "valueUsd": 500000}]
    assert len(calls) == 1
    assert calls[0]["url"] == "https://api.apify.com/v2/acts/topaz_anemone~sec-edgar-filings-mcp/run-sync-get-dataset-items"
    assert calls[0]["headers"]["Authorization"] == "Bearer test_token_123"
    assert calls[0]["json"] == {
        "mode": "insider_trades",
        "tickerOrCik": "NVDA",
        "lookbackDays": 14,
        "transactionCodes": ["P"],
        "minTransactionValueUsd": 100000,
        "includeDerivative": True,
        "maxFilingsToScan": 200,
        "maxResults": 15,
        "contactEmail": "dev@example.com",
    }


def test_sec_form_d_rounds_uses_exact_v11_mode_and_filters(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APIFY_TOKEN", "test_token_123")
    calls = _patch_httpx(monkeypatch, FakeResponse(201, [{"entityName": "Acme AI Inc."}]))

    raw = asyncio.run(
        server.sec_form_d_rounds(
            query="robotics",
            lookback_days=10,
            start_date="2026-11-20",
            end_date="2026-12-01",
            exclude_pooled_funds=True,
            min_offering_usd=2_000_000,
            industry_groups=["Other Technology"],
            exclude_industry_groups=[],
            parse_form_d_xml=True,
            max_results=25,
        )
    )
    assert json.loads(raw) == [{"entityName": "Acme AI Inc."}]
    assert calls[0]["url"] == "https://api.apify.com/v2/acts/topaz_anemone~sec-edgar-filings-mcp/run-sync-get-dataset-items"
    assert calls[0]["json"] == {
        "mode": "form_d_funding",
        "query": "robotics",
        "lookbackDays": 10,
        "startDate": "2026-11-20",
        "endDate": "2026-12-01",
        "excludePooledFunds": True,
        "minOfferingUsd": 2_000_000,
        "industryGroups": ["Other Technology"],
        "excludeIndustryGroups": [],
        "parseFormDXml": True,
        "maxResults": 25,
    }


def test_screen_market_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APIFY_TOKEN", "test_token_123")
    calls = _patch_httpx(monkeypatch, FakeResponse(200, [{"symbol": "NASDAQ:NVDA"}]))

    raw = asyncio.run(
        server.screen_market(
            market="crypto",
            preset="oversold_rsi",
            timeframe="4h",
            symbols=["BINANCE:BTCUSDT"],
            max_results=10,
            exchange="BINANCE",
            min_rsi=15,
            max_rsi=35,
            sort_by="RSI",
            sort_order="asc",
        )
    )
    assert json.loads(raw) == [{"symbol": "NASDAQ:NVDA"}]
    assert calls[0]["url"] == "https://api.apify.com/v2/acts/topaz_anemone~tradingview-screener-mcp/run-sync-get-dataset-items"
    assert calls[0]["json"] == {
        "market": "crypto",
        "preset": "oversold_rsi",
        "timeframe": "4h",
        "symbols": ["BINANCE:BTCUSDT"],
        "maxResults": 10,
        "exchange": "BINANCE",
        "minRsi": 15,
        "maxRsi": 35,
        "sortBy": "RSI",
        "sortOrder": "asc",
    }


def test_prediction_market_gaps_defaults_to_discrepancies(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APIFY_TOKEN", "test_token_123")
    calls = _patch_httpx(monkeypatch, FakeResponse(201, [{"pairId": "polymarket:1|kalshi:2", "isArbitrage": False}]))

    raw = asyncio.run(server.prediction_market_gaps(query="Fed", min_probability_gap=0.03, scan_topics=["fed", "cpi"]))
    assert json.loads(raw)[0]["pairId"] == "polymarket:1|kalshi:2"
    assert calls[0]["url"] == "https://api.apify.com/v2/acts/topaz_anemone~prediction-markets-mcp/run-sync-get-dataset-items"
    assert calls[0]["json"] == {
        "query": "Fed",
        "outputMode": "discrepancies",
        "platforms": ["polymarket", "kalshi", "manifold"],
        "maxResults": 30,
        "sortBy": "volume_24h",
        "minVolumeUsd": 0.0,
        "minLiquidityUsd": 0.0,
        "excludeParlays": True,
        "matchAcrossPlatforms": True,
        "minMatchScore": 0.6,
        "minProbabilityGap": 0.03,
        "scanTopics": ["fed", "cpi"],
    }


def test_search_papers_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APIFY_TOKEN", "test_token_123")
    calls = _patch_httpx(monkeypatch, FakeResponse(201, [{"title": "Attention Is All You Need"}]))

    raw = asyncio.run(
        server.search_papers(
            query="transformer attention",
            sources=["openalex", "arxiv"],
            max_results=5,
            sort_by="citations",
            year_from=2023,
            open_access_only=True,
            min_citations=50,
            compact_llm_mode=True,
            time_budget_sec=12,
        )
    )
    assert json.loads(raw)[0]["title"] == "Attention Is All You Need"
    assert calls[0]["url"] == "https://api.apify.com/v2/acts/topaz_anemone~academic-research-mcp-pro/run-sync-get-dataset-items"
    assert calls[0]["json"] == {
        "query": "transformer attention",
        "sources": ["openalex", "arxiv"],
        "maxResults": 5,
        "sortBy": "citations",
        "yearFrom": 2023,
        "openAccessOnly": True,
        "minCitations": 50,
        "includeCitations": True,
        "compactLlmMode": True,
        "enrichWithOpenAlex": True,
        "timeBudgetSec": 12,
    }


def test_telegram_channel_monitor_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APIFY_TOKEN", "test_token_123")
    calls = _patch_httpx(monkeypatch, FakeResponse(201, [{"channel": "durov", "messageId": 42}]))

    raw = asyncio.run(
        server.telegram_channel_monitor(
            channels=["durov", "@telegram"],
            max_messages_per_channel=10,
            incremental_mode=True,
            state_store_name="ai-alerts",
            include_keywords=["AI", "MCP"],
            exclude_keywords=["giveaway"],
            keyword_match="word",
            regex_pattern=r"\$(BTC|ETH)\b",
            min_views=1000,
            since_date="2026-11-28",
            compact_llm_mode=True,
        )
    )
    assert json.loads(raw)[0]["messageId"] == 42
    assert calls[0]["url"] == "https://api.apify.com/v2/acts/topaz_anemone~telegram-channel-monitor-pro/run-sync-get-dataset-items"
    assert calls[0]["json"] == {
        "channels": ["durov", "@telegram"],
        "maxMessagesPerChannel": 10,
        "incrementalMode": True,
        "stateStoreName": "ai-alerts",
        "includeKeywords": ["AI", "MCP"],
        "excludeKeywords": ["giveaway"],
        "keywordMatch": "word",
        "regexPattern": r"\$(BTC|ETH)\b",
        "minViews": 1000,
        "sinceDate": "2026-11-28",
        "compactLlmMode": True,
        "channelConcurrency": 4,
        "maxPagesPerChannel": 25,
        "requestDelayMs": 250,
    }


def test_tech_trends_payload(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APIFY_TOKEN", "test_token_123")
    calls = _patch_httpx(monkeypatch, FakeResponse(201, [{"source": "hackernews", "title": "Show HN"}]))

    raw = asyncio.run(
        server.tech_trends(
            query="MCP",
            sources=["hackernews", "github", "lobsters"],
            lookback_days=7,
            max_results=15,
            sort_by="velocity",
            min_score=20,
            github_language="python",
            devto_tag="ai",
        )
    )
    assert json.loads(raw)[0]["source"] == "hackernews"
    assert calls[0]["url"] == "https://api.apify.com/v2/acts/topaz_anemone~tech-launch-intel-mcp/run-sync-get-dataset-items"
    assert calls[0]["json"] == {
        "query": "MCP",
        "sources": ["hackernews", "github", "lobsters"],
        "lookbackDays": 7,
        "maxResults": 15,
        "sortBy": "velocity",
        "balanceSources": True,
        "mergeCrossSource": True,
        "minScore": 20,
        "githubLanguage": "python",
        "devtoTag": "ai",
    }


@pytest.mark.parametrize(
    ("status_code", "expected_snippet"),
    [
        (401, "Invalid or unauthorized APIFY_TOKEN"),
        (402, "usage limit reached"),
        (408, "timed out"),
        (502, "HTTP 502"),
    ],
)
def test_http_errors_handled_gracefully_and_redact_token(
    monkeypatch: pytest.MonkeyPatch, status_code: int, expected_snippet: str
) -> None:
    secret = "apify_api_SUPER_SECRET_TOKEN_XYZ"
    monkeypatch.setenv("APIFY_TOKEN", secret)
    _patch_httpx(monkeypatch, FakeResponse(status_code, text=f"upstream failed for {secret}"))

    raw = asyncio.run(server.tech_trends(query="AI"))
    parsed = json.loads(raw)

    assert expected_snippet in parsed["error"]
    assert parsed["statusCode"] == status_code
    assert secret not in raw
    assert "[REDACTED]" in parsed["detail"]


def test_timeout_and_network_errors_handled_gracefully(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APIFY_TOKEN", "test_token_123")

    _patch_httpx(monkeypatch, httpx.ReadTimeout("timed out"))
    timeout_res = json.loads(asyncio.run(server.screen_market()))
    assert "timed out" in timeout_res["error"].lower()

    _patch_httpx(monkeypatch, httpx.ConnectError("DNS lookup failed"))
    net_res = json.loads(asyncio.run(server.screen_market()))
    assert "ConnectError" in net_res["error"]


def test_non_json_response_handled_gracefully(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APIFY_TOKEN", "test_token_123")
    _patch_httpx(monkeypatch, FakeResponse(200, json_data=ValueError("invalid json"), text="<html>oops</html>"))

    parsed = json.loads(asyncio.run(server.search_papers(query="LLM")))
    assert "non-JSON" in parsed["error"]
    assert "<html>oops</html>" in parsed["detail"]


def test_timeout_env_parsing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APIFY_TIMEOUT_SEC", raising=False)
    assert server._timeout_sec() == server.DEFAULT_TIMEOUT_SEC

    monkeypatch.setenv("APIFY_TIMEOUT_SEC", "45")
    assert server._timeout_sec() == 45.0

    monkeypatch.setenv("APIFY_TIMEOUT_SEC", "999")
    assert server._timeout_sec() == 300.0

    monkeypatch.setenv("APIFY_TIMEOUT_SEC", "not-a-number")
    assert server._timeout_sec() == server.DEFAULT_TIMEOUT_SEC


def test_stdio_initialize_and_list_tools() -> None:
    proc = subprocess.Popen(
        [sys.executable, "-m", "apify_data_tools_mcp"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert proc.stdin is not None and proc.stdout is not None
    try:
        init_req = json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "pytest", "version": "1.0"},
            },
        })
        proc.stdin.write(init_req + "\n")
        proc.stdin.flush()

        init_resp = json.loads(proc.stdout.readline())
        assert init_resp["id"] == 1
        assert init_resp["result"]["serverInfo"]["name"] == "apify-data-tools"

        proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
        proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}) + "\n")
        proc.stdin.flush()

        tools_resp = json.loads(proc.stdout.readline())
        assert tools_resp["id"] == 2
        listed = {t["name"] for t in tools_resp["result"]["tools"]}
        assert listed == EXPECTED_TOOLS
    finally:
        proc.stdin.close()
        proc.wait(timeout=10)
