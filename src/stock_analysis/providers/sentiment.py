"""Sentiment provider implementations.

KeywordSentimentProvider is intentionally simple and transparent. You can later
swap in an LLM provider that follows the same SentimentProvider interface.
"""

from __future__ import annotations

from stock_analysis.domain.models import NewsItem, SentimentReport
from stock_analysis.providers.base import SentimentProvider


class KeywordSentimentProvider(SentimentProvider):
    """Rule-based sentiment analyzer with hard negative-event detection.

    The scoring is intentionally interpretable:
    - positive words add score
    - negative words subtract score
    - severe terms trigger hard negative flag
    """

    def __init__(
        self,
        positive_words: set[str] | None = None,
        negative_words: set[str] | None = None,
        hard_negative_keywords: set[str] | None = None,
    ) -> None:
        self.positive_words = positive_words or {
            "beats",
            "growth",
            "partnership",
            "approval",
            "profit",
            "contract",
            "rebound",
            "upgrade",
        }
        self.negative_words = negative_words or {
            "miss",
            "loss",
            "downgrade",
            "delay",
            "lawsuit",
            "decline",
            "dilution",
            "warning",
        }
        self.hard_negative_keywords = hard_negative_keywords or {
            "bankruptcy",
            "fraud",
            "sec subpoena",
            "delisting",
            "restatement",
            "insolvency",
        }

    def analyze(self, ticker: str, news: list[NewsItem]) -> SentimentReport:
        if not news:
            return SentimentReport(
                ticker=ticker,
                average_score=0.0,
                has_hard_negative_flag=False,
                matched_keywords=[],
                article_count=0,
            )

        total = 0.0
        matched_keywords: list[str] = []
        has_hard_negative = False

        for item in news:
            text = f"{item.headline} {item.summary}".lower()
            # Use whitespace tokenization for simplicity and transparency.
            tokens = set(text.split())

            local_score = 0.0
            local_score += 0.25 * len(tokens.intersection(self.positive_words))
            local_score -= 0.25 * len(tokens.intersection(self.negative_words))
            total += local_score

            for keyword in self.hard_negative_keywords:
                if keyword in text:
                    has_hard_negative = True
                    matched_keywords.append(keyword)

        average_score = total / len(news)

        return SentimentReport(
            ticker=ticker,
            average_score=average_score,
            has_hard_negative_flag=has_hard_negative,
            matched_keywords=sorted(set(matched_keywords)),
            article_count=len(news),
        )
