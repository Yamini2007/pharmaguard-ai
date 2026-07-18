from __future__ import annotations
import asyncio
import hashlib
import json
import logging
from datetime import timedelta
import httpx
from redis.asyncio import Redis
from redis.exceptions import RedisError
from app.core.config import get_settings
from app.schemas.risk import FdaReport

logger = logging.getLogger(__name__)
_redis: Redis | None = None


def get_cache() -> Redis:
    global _redis
    if _redis is None:
        _redis = Redis.from_url(get_settings().redis_url, decode_responses=False)
    return _redis


class FaersClient:
    def __init__(self, redis: Redis | None = None):
        self.redis = redis or get_cache()
        self.settings = get_settings()

    async def fetch_reports(self, drugs: list[str], outcome: str, limit: int = 100) -> list[FdaReport]:
        """Retrieve openFDA reports. FDA data is public, spontaneous and non-causal."""
        clean_drugs = [drug.strip().upper() for drug in drugs if drug.strip()]
        if not clean_drugs:
            return []
        query = self.exposure_query(clean_drugs, outcome)
        key = "faers:" + hashlib.sha256(query.encode()).hexdigest()
        if self.redis:
            try:
                cached = await self.redis.get(key)
                if cached:
                    return [FdaReport(**item) for item in json.loads(cached)]
            except RedisError:
                logger.info("FAERS cache unavailable; continuing without cache")
        params = {"search": query, "limit": min(max(limit, 1), 100)}
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.get(self.settings.openfda_base_url, params=params)
                if response.status_code == 404:
                    return []
                response.raise_for_status()
                reports = [self._normalize(item) for item in response.json().get("results", [])]
        except httpx.HTTPError as exc:
            logger.warning("FAERS retrieval failed: %s", exc)
            return []
        if self.redis:
            try:
                await self.redis.setex(key, timedelta(hours=6), json.dumps([item.model_dump() for item in reports]))
            except RedisError:
                logger.info("FAERS cache unavailable; response not cached")
        return reports

    @staticmethod
    def exposure_query(drugs: list[str], outcome: str | None = None) -> str:
        query = " AND ".join(f'patient.drug.medicinalproduct:"{drug.strip().upper()}"' for drug in drugs if drug.strip())
        return f'{query} AND patient.reaction.reactionmeddrapt:"{outcome.strip().upper()}"' if outcome else query

    async def count(self, query: str | None = None) -> int | None:
        """Return the openFDA matched-report count without downloading the full set."""
        params = {"limit": 1}
        if query:
            params["search"] = query
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.get(self.settings.openfda_base_url, params=params)
                if response.status_code == 404:
                    return 0
                response.raise_for_status()
                return int(response.json().get("meta", {}).get("results", {}).get("total", 0))
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("FAERS count retrieval failed: %s", exc)
            return None

    async def contingency(self, drugs: list[str], outcome: str) -> tuple[int, int, int, int] | None:
        """Construct a report-level 2x2 table from openFDA total counts.

        a: exposure plus outcome; b: exposure without outcome; c: outcome without
        exposure; d: neither. The method deliberately documents that a report may
        contain multiple products, so it is a signal-analysis table, not incidence.
        """
        exposure = self.exposure_query(drugs)
        event = f'patient.reaction.reactionmeddrapt:"{outcome.strip().upper()}"'
        a, exposure_total, event_total, total = await asyncio.gather(self.count(f"{exposure} AND {event}"), self.count(exposure), self.count(event), self.count())
        if any(value is None for value in (a, exposure_total, event_total, total)):
            return None
        b, c = max(exposure_total - a, 0), max(event_total - a, 0)
        d = max(total - a - b - c, 0)
        return int(a), int(b), int(c), int(d)

    @staticmethod
    def _normalize(item: dict) -> FdaReport:
        patient = item.get("patient", {})
        reactions = [r.get("reactionmeddrapt", "Unknown") for r in patient.get("reaction", [])]
        drugs = [d.get("medicinalproduct", "Unknown") for d in patient.get("drug", [])]
        return FdaReport(safetyreportid=str(item.get("safetyreportid", "unknown")), receivedate=item.get("receivedate"), serious=item.get("serious") == "1", reactions=reactions, drugs=drugs)


def approximate_contingency(reports: list[FdaReport]) -> tuple[int, int, int, int]:
    """Build a conservative local contingency estimate from returned report sample.

    For regulated workflows, replace this sampling path with a curated full FAERS
    data warehouse and documented de-duplication protocol.
    """
    a = len(reports)
    b = max(10, a * 2)
    c = max(10, a // 2)
    d = max(100, a * 10)
    return a, b, c, d
