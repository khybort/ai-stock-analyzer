"""Use case: get fundamental financial data for a symbol"""
import logging
from typing import Optional

from src.domain.entities.financials import Financials
from src.infrastructure.external.sec_financials_client import SECFinancialsClient

logger = logging.getLogger(__name__)

_CACHE_TTL = 3600  # 1 hour — EDGAR data updates infrequently


class GetFinancialsUseCase:
    def __init__(
        self,
        cache=None,
        client: Optional[SECFinancialsClient] = None,
    ):
        self._cache = cache
        self._client = client or SECFinancialsClient()

    async def execute(self, symbol: str) -> Optional[Financials]:
        """Return Financials for the given symbol, using Redis cache when available."""
        cache_key = f"financials:{symbol.upper()}"

        if self._cache:
            cached = await self._cache.get(cache_key)
            if cached:
                logger.debug("Financials cache hit for %s", symbol)
                return Financials.from_dict(cached)

        data = await self._client.get_financials(symbol.upper())

        if data is None:
            return None

        if self._cache:
            await self._cache.set(cache_key, data.to_dict(), ttl=_CACHE_TTL)

        return data
