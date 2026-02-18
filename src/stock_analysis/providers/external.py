"""External providers built only with Python stdlib + free web endpoints.

Sources:
- SEC ticker universe JSON (free)
- Yahoo Finance Chart API (free historical daily bars)
- Yahoo Finance RSS headlines (free ticker news)
"""

from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any
from urllib.parse import quote
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

from stock_analysis.domain.models import NewsItem, PriceBar, TickerProfile
from stock_analysis.providers.base import MarketDataProvider, NewsProvider


def _http_get_json(url: str, user_agent: str, timeout: int = 20) -> Any:
    req = Request(url, headers={"User-Agent": user_agent, "Accept": "application/json"})
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _http_get_text(url: str, user_agent: str, timeout: int = 20) -> str:
    req = Request(url, headers={"User-Agent": user_agent})
    with urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


class YahooFinanceMarketDataProvider(MarketDataProvider):
    SEC_TICKERS_URL = "https://www.sec.gov/files/company_tickers_exchange.json"

    def __init__(self, max_tickers_to_scan: int = 200, sec_user_agent: str = "stock-analysis-bot/1.0") -> None:
        self.max_tickers_to_scan = max_tickers_to_scan
        self.sec_user_agent = sec_user_agent

    def list_tickers(self) -> list[TickerProfile]:
        try:
            payload = _http_get_json(self.SEC_TICKERS_URL, user_agent=self.sec_user_agent)
        except Exception:
            return []
        rows = payload.get("data", [])
        profiles: list[TickerProfile] = []

        for row in rows:
            if len(profiles) >= self.max_tickers_to_scan:
                break
            if not isinstance(row, list) or len(row) < 4:
                continue

            ticker = str(row[2]).upper().strip()
            exchange = str(row[3]).upper().strip()
            if not ticker or exchange not in {"NASDAQ", "NYSE", "AMEX"}:
                continue

            market_cap = self._fetch_market_cap(ticker)
            if market_cap is None:
                continue
            profiles.append(TickerProfile(ticker=ticker, market_cap=market_cap, exchange=exchange))

        return profiles

    def _fetch_market_cap(self, ticker: str) -> float | None:
        symbol = quote(ticker)
        url = f"https://query1.finance.yahoo.com/v7/finance/quote?symbols={symbol}"
        try:
            data = _http_get_json(url, user_agent=self.sec_user_agent)
            results = data.get("quoteResponse", {}).get("result", [])
            if not results:
                return None
            cap = results[0].get("marketCap")
            if cap is None:
                return None
            return float(cap)
        except Exception:
            return None

    def get_price_history(self, ticker: str, start: date, end: date) -> list[PriceBar]:
        period1 = int(datetime.combine(start, datetime.min.time()).timestamp())
        period2 = int(datetime.combine(end, datetime.min.time()).timestamp()) + 24 * 3600
        symbol = quote(ticker)
        url = (
            f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?"
            f"period1={period1}&period2={period2}&interval=1d&events=history&includeAdjustedClose=true"
        )
        try:
            payload = _http_get_json(url, user_agent=self.sec_user_agent)
            result = payload.get("chart", {}).get("result", [])
            if not result:
                return []
            chart = result[0]
            timestamps = chart.get("timestamp", [])
            quote = chart.get("indicators", {}).get("quote", [{}])[0]
            opens = quote.get("open", [])
            highs = quote.get("high", [])
            lows = quote.get("low", [])
            closes = quote.get("close", [])
            volumes = quote.get("volume", [])

            bars: list[PriceBar] = []
            for i, ts in enumerate(timestamps):
                try:
                    o, h, l, c, v = opens[i], highs[i], lows[i], closes[i], volumes[i]
                    if None in {o, h, l, c, v}:
                        continue
                    bars.append(
                        PriceBar(
                            day=datetime.utcfromtimestamp(ts).date(),
                            open=float(o),
                            high=float(h),
                            low=float(l),
                            close=float(c),
                            volume=float(v),
                        )
                    )
                except Exception:
                    continue
            return bars
        except Exception:
            return []


class YahooFinanceNewsProvider(NewsProvider):
    """Ticker news via Yahoo RSS endpoint."""

    RSS_TEMPLATE = "https://feeds.finance.yahoo.com/rss/2.0/headline?s={symbol}&region=US&lang=en-US"

    def __init__(self, user_agent: str = "stock-analysis-bot/1.0") -> None:
        self.user_agent = user_agent

    def get_news(self, ticker: str, start: date, end: date) -> list[NewsItem]:
        symbol = quote(ticker)
        url = self.RSS_TEMPLATE.format(symbol=symbol)
        try:
            xml_text = _http_get_text(url, user_agent=self.user_agent)
        except Exception:
            return []

        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError:
            return []

        items: list[NewsItem] = []
        for item in root.findall("./channel/item"):
            title = (item.findtext("title") or "").strip()
            summary = (item.findtext("description") or "").strip()
            pub_date_raw = (item.findtext("pubDate") or "").strip()
            source = (item.findtext("source") or "").strip()
            published_on = _parse_rfc822_date(pub_date_raw)

            if not title or published_on is None:
                continue
            if start <= published_on <= end:
                items.append(NewsItem(ticker=ticker, published_on=published_on, headline=title, summary=summary, source=source))

        return items


def _parse_rfc822_date(value: str) -> date | None:
    if not value:
        return None
    # Example: Tue, 18 Feb 2025 14:30:00 GMT
    for fmt in ["%a, %d %b %Y %H:%M:%S %Z", "%d %b %Y %H:%M:%S %Z"]:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None
