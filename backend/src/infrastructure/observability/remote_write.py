"""Push backend + worker metrics to Grafana Cloud via Prometheus remote_write.

This is the production analogue of the local Prometheus → Grafana stack. It
pulls the in-process Prometheus registry plus the worker's exported text,
encodes them into the remote_write wire format (protobuf + snappy), and
POSTs to Grafana Cloud Hosted Prometheus with HTTP Basic auth.

Activation: set all three settings:
    GRAFANA_CLOUD_REMOTE_WRITE_URL
    GRAFANA_CLOUD_USERNAME
    GRAFANA_CLOUD_API_KEY
plus install the optional `prometheus-remote-write` package. Without any of
those, `push_to_grafana_cloud()` is a logged no-op so the rest of the
system runs unchanged. This keeps the door open without forcing a heavy
dependency on every install.

See `MONITORING_GUIDE.md` → "Production LLM metrics" for the end-to-end
setup walkthrough.
"""
from __future__ import annotations

import asyncio
import logging
import time
from typing import List, Optional, Tuple

import httpx

from src.config import settings
from src.infrastructure.observability.llm_metrics import (  # noqa: F401 - keep
    LLM_CALL_DURATION,
    LLM_CALLS_TOTAL,
    LLM_COST_USD_TOTAL,
    LLM_TOKENS_TOTAL,
)

logger = logging.getLogger(__name__)

# (metric_name, labels_dict, value, timestamp_ms)
Sample = Tuple[str, dict, float, int]


def _enabled() -> bool:
    return bool(
        settings.GRAFANA_CLOUD_REMOTE_WRITE_URL
        and settings.GRAFANA_CLOUD_USERNAME
        and settings.GRAFANA_CLOUD_API_KEY
    )


async def _own_metrics_text() -> str:
    """Return this process's metrics in Prometheus text format."""
    from prometheus_client import generate_latest

    return generate_latest().decode("utf-8", errors="replace")


async def _worker_metrics_text() -> Optional[str]:
    """Return worker metrics if reachable; else None."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(settings.WORKER_METRICS_URL)
            if resp.status_code == 200:
                return resp.text
            logger.warning(
                "Worker metrics HTTP %s from %s",
                resp.status_code,
                settings.WORKER_METRICS_URL,
            )
    except Exception as e:
        logger.warning("Worker metrics fetch failed: %s", e)
    return None


def _parse_samples(text: str, ts_ms: int) -> List[Sample]:
    """Parse Prometheus text exposition into Sample tuples.

    Uses prometheus_client.parser so we don't reinvent the format. The same
    parser handles counters, gauges, histograms (the _bucket / _sum / _count
    children are emitted as standalone samples — Grafana Cloud accepts that).
    """
    from prometheus_client.parser import text_string_to_metric_families

    samples: List[Sample] = []
    for family in text_string_to_metric_families(text):
        for sample in family.samples:
            samples.append((sample.name, dict(sample.labels), float(sample.value), ts_ms))
    return samples


def _samples_to_metric_items(samples: List[Sample]):
    """Convert (name, labels, value, ts_ms) tuples to MetricItem dicts.

    The MetricItem schema is:
        {"metric": {"__name__": name, **labels},
         "values": [value],
         "timestamps": [ts_ms]}
    Grafana Cloud rejects empty label values; skip those.
    """
    from prometheus_remote_writer import MetricItem

    items = []
    for name, labels, value, ts_ms in samples:
        metric: dict = {"__name__": name}
        for k, v in labels.items():
            if v:
                metric[k] = v
        items.append(MetricItem(metric=metric, values=[value], timestamps=[ts_ms]))
    return items


async def push_to_grafana_cloud() -> None:
    """Push current backend + worker metrics to Grafana Cloud.

    Safe to call when the feature is disabled — it short-circuits with a
    DEBUG log. Errors are logged at WARNING; the task never raises so the
    Celery beat loop keeps running.
    """
    if not _enabled():
        logger.debug(
            "Grafana Cloud remote_write disabled — set GRAFANA_CLOUD_* settings to enable."
        )
        return

    try:
        # prometheus-remote-writer is an optional dep; required only when the
        # GRAFANA_CLOUD_* settings are set. Snappy + protobuf via python-snappy.
        from prometheus_remote_writer import RemoteWriter
    except ImportError:
        logger.warning(
            "Grafana Cloud remote_write configured but the optional "
            "`prometheus-remote-writer` package is not installed. "
            "Add it to requirements.txt to enable the push."
        )
        return

    ts_ms = int(time.time() * 1000)
    samples: List[Sample] = []

    own = await _own_metrics_text()
    samples.extend(_parse_samples(own, ts_ms))

    worker = await _worker_metrics_text()
    if worker:
        samples.extend(_parse_samples(worker, ts_ms))

    if not samples:
        logger.info("Grafana Cloud push: nothing to send")
        return

    writer = RemoteWriter(
        url=settings.GRAFANA_CLOUD_REMOTE_WRITE_URL,
        auth={
            "username": settings.GRAFANA_CLOUD_USERNAME,
            "password": settings.GRAFANA_CLOUD_API_KEY,
        },
        # Default timeout/retry behavior is fine. The auto_convert flag is
        # OFF because we already emit timestamps in milliseconds.
        auto_convert_seconds_to_ms=False,
    )
    try:
        result = await asyncio.to_thread(writer.send, _samples_to_metric_items(samples))
        logger.info(
            "Grafana Cloud push: sent %d series (failures=%s)",
            len(samples),
            getattr(result, "failures", "?"),
        )
    except Exception as e:
        logger.warning("Grafana Cloud push failed: %s", e)
    finally:
        try:
            writer.close()
        except Exception:
            pass
