"""RedditFetcher — async-native fetcher using an injected asyncpraw.Reddit instance.

IMPORTANT: asyncpraw.Reddit is NEVER created here.
The instance must be created in the FastAPI lifespan context manager (Phase 7)
and passed at construction time. This keeps asyncpraw isolated from Streamlit's
conflicting event loop.

When reddit=None (no REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET configured), the
fetcher returns FetchStatus.SKIPPED without error.
"""
from __future__ import annotations

from typing import Any, Optional

from business_generator.fetchers.base import BaseFetcher, FetchResult, FetchStatus

# Fixed multi-subreddit string — covers investing, stocks, general business,
# economics, and personal finance communities. Claude's discretion per CONTEXT.md.
REDDIT_SUBREDDITS = "investing+stocks+business+economics+financialindependence"

_DEFAULT_POST_LIMIT = 25


class RedditFetcher(BaseFetcher):
    """Fetches posts from a fixed multi-subreddit using an injected asyncpraw.Reddit.

    Args:
        reddit: asyncpraw.Reddit instance from FastAPI app.state.reddit.
                MUST be created via FastAPI lifespan — never created here.
                Pass None to get FetchStatus.SKIPPED (credentials not configured).
        post_limit: Maximum number of posts to retrieve per search (default 25).
    """

    source_name = "reddit"

    def __init__(
        self,
        reddit: Optional[Any] = None,
        post_limit: int = _DEFAULT_POST_LIMIT,
    ) -> None:
        self._reddit = reddit
        self._post_limit = post_limit

    async def fetch(self, query: str) -> FetchResult:
        """Search the fixed multi-subreddit string for posts matching query.

        Returns:
            FetchResult with status SUCCESS, SKIPPED, or FAILED.
            SKIPPED when reddit is None (missing credentials).
            FAILED when asyncpraw raises an exception.
        """
        if self._reddit is None:
            return FetchResult(
                source=self.source_name,
                status=FetchStatus.SKIPPED,
                error="Reddit client not configured",
            )

        try:
            subreddit = await self._reddit.subreddit(REDDIT_SUBREDDITS)
            documents: list[str] = []
            metadatas: list[dict] = []

            async for post in subreddit.search(
                query, sort="relevance", limit=self._post_limit
            ):
                title = post.title or ""
                selftext = post.selftext or ""
                text = f"{title}\n\n{selftext}".strip()
                if not text:
                    continue

                documents.append(text)
                metadatas.append(
                    {
                        "source": "reddit",
                        "source_url": str(post.url or ""),
                        "title": title,
                        "score": int(post.score),
                        "subreddits": REDDIT_SUBREDDITS,
                    }
                )

            return FetchResult(
                source=self.source_name,
                status=FetchStatus.SUCCESS,
                documents=documents,
                metadatas=metadatas,
                items_fetched=len(documents),
            )

        except Exception as exc:
            return FetchResult(
                source=self.source_name,
                status=FetchStatus.FAILED,
                error=str(exc),
            )
