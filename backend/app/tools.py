"""Search grounding utilities (Tavily primary with DuckDuckGo fallback) and URL sanitizer."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Iterable

from duckduckgo_search import DDGS
from tavily import TavilyClient

from app.schemas import MarketScanReport

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SearchResultItem:
    """Normalized search snippet returned by Tavily or DuckDuckGo."""

    source_id: str
    title: str
    url: str
    platform: str
    snippet: str


def infer_platform(url: str) -> str:
    """Infer platform label from a URL."""
    lower = url.lower()
    if "github.com" in lower:
        return "GitHub"
    if "devpost.com" in lower:
        return "Devpost"
    if "producthunt.com" in lower:
        return "ProductHunt"
    return "Commercial"


def _run_tavily_query(api_key: str, query: str, max_results: int = 5) -> list[dict]:
    client = TavilyClient(api_key=api_key)
    response = client.search(query=query, search_depth="basic", max_results=max_results)
    return response.get("results", [])


def _run_ddg_query(query: str, max_results: int = 5) -> list[dict]:
    results: list[dict] = []
    with DDGS() as ddgs:
        for item in ddgs.text(query, max_results=max_results):
            results.append(
                {
                    "title": item.get("title", "Untitled"),
                    "url": item.get("href", ""),
                    "content": item.get("body", ""),
                }
            )
    return results


async def search_prior_art(
    queries: list[str],
    tavily_api_key: str = "",
    max_per_query: int = 4,
) -> tuple[list[SearchResultItem], str]:
    """Execute targeted prior-art searches using Tavily with automatic DDG fallback.

    Returns (deduplicated_results, provider_used).
    """
    expanded_queries: list[str] = []
    for idx, raw_q in enumerate(queries[:3]):
        q = raw_q.strip()
        if not q:
            continue
        if idx == 0 and "site:" not in q:
            expanded_queries.append(f"{q} site:github.com")
        elif idx == 1 and "site:" not in q:
            expanded_queries.append(f"{q} site:devpost.com")
        else:
            expanded_queries.append(q)

    raw_items: list[dict] = []
    provider = "duckduckgo"

    if tavily_api_key.strip():
        try:
            tasks = [
                asyncio.to_thread(_run_tavily_query, tavily_api_key.strip(), q, max_per_query)
                for q in expanded_queries
            ]
            nested = await asyncio.gather(*tasks, return_exceptions=False)
            for batch in nested:
                raw_items.extend(batch)
            provider = "tavily"
        except Exception as exc:
            logger.warning("Tavily search failed (%s); failing over to DuckDuckGo.", exc)
            raw_items = []

    if not raw_items:
        provider = "duckduckgo"
        for q in expanded_queries:
            try:
                batch = await asyncio.to_thread(_run_ddg_query, q, max_per_query)
                raw_items.extend(batch)
            except Exception as exc:
                logger.warning("DuckDuckGo search error for query '%s': %s", q, exc)

    seen_urls: set[str] = set()
    normalized: list[SearchResultItem] = []
    for item in raw_items:
        url = (item.get("url") or "").strip()
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        snippet = (item.get("content") or "").replace("\n", " ").strip()[:400]
        title = (item.get("title") or "Untitled Project").strip()[:140]
        normalized.append(
            SearchResultItem(
                source_id=f"SOURCE_{len(normalized) + 1}",
                title=title,
                url=url,
                platform=infer_platform(url),
                snippet=snippet,
            )
        )
        if len(normalized) >= 12:
            break

    return normalized, provider


def sanitize_market_report_urls(
    report: MarketScanReport,
    allowed_urls: Iterable[str],
) -> MarketScanReport:
    """Strip any ExistingProject whose URL was not actually returned by search tools."""
    allowed_set = {u.strip().rstrip("/") for u in allowed_urls if u}
    verified = [
        proj
        for proj in report.existing_projects
        if proj.url.strip().rstrip("/") in allowed_set
    ]
    return report.model_copy(update={"existing_projects": verified})


def format_sources_for_prompt(items: list[SearchResultItem]) -> str:
    """Format verified search snippets cleanly for the Market Scanner LLM prompt."""
    if not items:
        return "NO_LIVE_RESULTS_RETURNED: Evaluate novelty carefully based on domain knowledge and return an empty existing_projects list."

    lines: list[str] = []
    for item in items:
        lines.append(
            f"[{item.source_id}] ({item.platform}) {item.title}\n"
            f"URL: {item.url}\n"
            f"Snippet: {item.snippet}"
        )
    return "\n\n".join(lines)
